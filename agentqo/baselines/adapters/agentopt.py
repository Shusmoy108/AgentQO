"""agentopt-research (CC-Gittins and the Pareto baselines it ships) on one replay table.

Runs in third_party/.venvs/agentopt. The table is exported in their complete-matrix format
(agentqo.baselines.tables.export_matrices) and read by their own loaders; each method is called through their own
runner function with the runner's defaults. Nothing of theirs is changed; for CC-Gittins the runner's
load_benchmark is pointed at our matrices.

    python -m agentqo.baselines.adapters.agentopt DATA_DIR METHOD SEED [SEED ...] --out raw.csv
Budgets: 1, 5, 10, 30% of plans x problems (E = floor(frac P Q)). Anytime methods run once to their own stop; the
answer at budget E is their last recommendation within E evaluations, and the stop itself is the row "natural".
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "third_party" / "agentopt"))
from agentqo.baselines import evallog  # noqa: E402  (logging only, when AGENTQO_EVAL_LOG is set: fairness log 200)

BUDGETS = (0.01, 0.05, 0.10, 0.30)
PARETO = {"ege_sh": "ege_sh", "ege_sr": "ege_sr", "ape_k": "ape_k", "qnehvi": "qnehvi"}
COST_AWARE = ("cost_aware_qnehvi", "copsi", "cohv_ucb")
RANDOM = ("random_configurations", "random_questions")
METHODS = (["cc_gittins", "cc_gittins_3d"] + list(PARETO) + [m + "_3d" for m in PARETO] + list(COST_AWARE)
           + list(RANDOM) + [m + "_3d" for m in RANDOM])


def _cells(P, Q, f):
    return int(math.floor(f * P * Q))


def _last_within(points, E, key):
    ok = [p for p in points if p[key] <= E]
    return ok[-1] if ok else None


def _secondary_trace(P, Q, emit):
    """SECONDARY rows only (fairness log 82, 85): read cc_gittins_3d's own recommendation at each point it records, and
    emit the row of a budget as soon as the run passes it, so a run stopped by the CPU cap keeps the budgets it completed.
    Two pass-through wrappers, installed for this process only; no file of theirs is edited:
    - raw_pareto_indices (their recommendation rule, called once per recorded point): returns its own result unchanged and
      keeps a reference to it;
    - simulate_three_objective_gittins as called by their run_one: same arguments, except that their progress_callback is
      chained: theirs runs first, unchanged, then this reader.
    The budget answer is their own rule as the adapter applies it (_last_within): the last point with evaluations <= E.
    No change to control flow, randomness or timing logic (checked byte for byte: fairness log 85)."""
    import experiments.combined_objective.offline_three_objective_gittins as G
    from experiments.combined_objective import run_three_objective_gittins as R3
    rpi, sim = G.raw_pareto_indices, R3.simulate_three_objective_gittins
    st = {"sel": None, "prev": None, "todo": [(f, _cells(P, Q, f)) for f in BUDGETS]}

    def read_rpi(*a, **kw):
        out = rpi(*a, **kw)
        st["sel"] = out
        return out

    def read_sim(*a, **kw):
        theirs = kw.get("progress_callback")

        def chained(event):
            if theirs is not None:
                theirs(event)
            n = event["total_evaluations"]
            while st["todo"] and n > st["todo"][0][1]:
                f = st["todo"].pop(0)[0]
                emit(*((f, *st["prev"], "budget") if st["prev"] else (f, 0, 0.0, [], "nothing_within_budget")))
            st["prev"] = (n, event["total_cost"], [int(i) for i in st["sel"]])
        kw["progress_callback"] = chained
        return sim(*a, **kw)
    G.raw_pareto_indices, R3.simulate_three_objective_gittins = read_rpi, read_sim


def run(data: Path, method: str, seed: int, emit=None):
    """Yield (budget, evaluations, usd, arm indices, stop) for one seed."""
    from experiments.combined_objective.offline_radial_gittins import load_scope
    models, questions, table = load_scope(str(data))
    P, Q = len(models), len(questions)
    tmp = Path(tempfile.mkdtemp(prefix="agentopt_"))
    # DEP2 logging (fairness log 200): only when AGENTQO_EVAL_LOG is set, their lookup table is handed over as the same
    # dict whose rows record each read (file:line of the read); their code and every value they read are unchanged.
    plans = json.loads((data / "metadata.json").read_text())["plans"]
    RUN = [f"s{seed}"]

    def rec(t, qs):
        return evallog.recording_table(t, qs, plans.__getitem__, RUN) if evallog.enabled() else t

    def rec_loader(mod):
        if evallog.enabled():
            orig = mod.load_three_objective_benchmark

            def load(b):
                m3, q3, t3, h3 = orig(b)
                return m3, q3, rec(t3, q3), h3
            mod.load_three_objective_benchmark = load
    if method in ("cc_gittins", "cc_gittins_3d"):
        if method == "cc_gittins":
            from experiments.combined_objective import run_two_direction_ablation as R
            lt = rec(table, questions)
            R.load_benchmark = lambda _b: (models, questions, lt, {})
            pts = R.run_one(data.name, "exact_axes", seed=seed, outdir=tmp, observation_budget_fraction=1.0)["run"]["points"]
            key, usd, stop = "evaluations", "cost_usd", "gittins"
        else:
            from experiments.combined_objective import run_three_objective_gittins as R3
            # Their output path is outdir / f"seed_{seed}" / benchmark / "result.json": an absolute benchmark path drops
            # outdir, so every seed wrote matrices/<setting>/result.json and seed 1 refused to reuse it. A path relative to
            # the job's working directory (run_baselines.py: third_party/.work) keeps the output in tmp (fairness log 58).
            rel = os.path.relpath(data)
            assert not rel.startswith(".."), rel
            if emit is not None:
                _secondary_trace(P, Q, emit)
            rec_loader(R3)
            pts = R3.run_one(rel, seed=seed, outdir=tmp, observation_budget_fraction=1.0)["run"]["points"]
            key, usd, stop = "total_evaluations", "cumulative_search_cost_usd", "gittins"
        for f in BUDGETS:
            p = _last_within(pts, _cells(P, Q, f), key)
            yield (f, p[key], p[usd], p["selected_arm_indices"], "budget") if p else (f, 0, 0.0, [], "nothing_within_budget")
        yield "natural", pts[-1][key], pts[-1][usd], pts[-1]["selected_arm_indices"], stop
    elif method in RANDOM or method in [m + "_3d" for m in RANDOM]:
        if method.endswith("_3d"):
            from experiments.combined_objective.offline_three_objective_random_search import simulate_three_objective_random_search
            from experiments.combined_objective.three_objective_metrics import load_three_objective_benchmark
            m3, q3, t3, _ = load_three_objective_benchmark(str(data))
            t3 = rec(t3, q3)
            pts = simulate_three_objective_random_search(m3, q3, t3, version=method[:-3], seed=seed)["points"]
            for f in BUDGETS:
                p = _last_within(pts, _cells(P, Q, f), "total_evaluations")
                yield (f, p["total_evaluations"], p["cumulative_search_cost_usd"], p["selected_arm_indices"], "budget") if p \
                    else (f, 0, 0.0, [], "nothing_within_budget")
        else:
            from experiments.combined_objective.offline_multiobjective_random_search import simulate_multiobjective_random_search
            lt = rec(table, questions)
            for f in BUDGETS:                           # their budget counts whole configurations (or whole questions)
                RUN[0] = f"s{seed}_b{f}"                # one run per budget (DEP2 log)
                E = _cells(P, Q, f)                     # and rounds up: pass the most whole units that fit in E
                k = E // Q if method == "random_configurations" else E // P
                if k == 0:
                    yield f, 0, 0.0, [], "nothing_within_budget"
                    continue
                r = simulate_multiobjective_random_search(models, questions, lt, version=method, seed=seed,
                                                          # (k - 0.5) / n: their ceil(fraction * n) is exactly k (k / n can
                                                          # round to k + 1 in floating point, e.g. 7 / 729 * 729)
                                                          budget_fraction=(k - 0.5) / (P if method == "random_configurations" else Q))
                assert r.total_evaluations <= E, (r.total_evaluations, E)
                yield f, r.total_evaluations, r.total_search_cost_usd, list(r.selected_arm_indices), "budget"
    elif method in COST_AWARE:
        from experiments.combined_objective.run_cost_aware_pareto import replay
        for f in BUDGETS:                               # their budget is a USD fraction; ours caps evaluations as well
            r = replay(models, questions, table, method=method, seed=seed, budget_fraction=f)
            p = _last_within(r["checkpoints"], _cells(P, Q, f), "evaluations")
            yield (f, p["evaluations"], p["cost_usd"], p["selected_arm_indices"], r["stop_reason"]) if p \
                else (f, 0, 0.0, [], "nothing_within_budget")
    elif method in PARETO:
        from experiments.combined_objective.offline_pareto_baselines import simulate_pareto_baseline
        for f in BUDGETS:                               # defaults of offline_pareto_baselines.main
            r = simulate_pareto_baseline(models, questions, table, method=PARETO[method], seed=seed, batch_size=4,
                                         observation_budget_fraction=f, ape_k=3, qnehvi_mc_samples=64, qnehvi_refit_every=8)
            assert r.total_evaluations <= _cells(P, Q, f)
            yield f, r.total_evaluations, r.total_search_cost_usd, list(r.selected_arm_indices), r.stop_reason
    elif method in [m + "_3d" for m in PARETO]:
        from experiments.combined_objective import run_three_objective_pareto_baselines as R3
        rec_loader(R3)
        for f in BUDGETS:                               # defaults of run_three_objective_pareto_baselines.main
            RUN[0] = f"s{seed}_b{f}"                    # one run per budget
            pts = R3.run_one(data, method=PARETO[method[:-3]], seed=seed, outdir=tmp / str(f), observation_budget_fraction=f)["run"]["points"]
            p = pts[-1]
            assert p["total_evaluations"] <= _cells(P, Q, f)
            yield f, p["total_evaluations"], p["cumulative_search_cost_usd"], p["selected_arm_indices"], "budget"
    else:
        raise ValueError(method)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("method", choices=METHODS)
    ap.add_argument("seeds", type=int, nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    meta = json.loads((a.data / "metadata.json").read_text())
    from experiments.combined_objective.offline_radial_gittins import load_scope
    models = load_scope(str(a.data))[0]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    head = ["method", "setting", "seed", "budget", "eps", "evaluations", "usd_spent", "plans", "stop"]

    def row(seed, b, n, usd, arms, stop):
        return ["agentopt:" + a.method, meta["setting"], seed, b, "", int(n), repr(float(usd)),
                ";".join(meta["plans"][models[i]] for i in arms), stop]
    # SECONDARY trace (fairness log 82, 85): cc_gittins_3d only, only when the runner names a trace file; else no change.
    trace = os.environ.get("AGENTQO_SECONDARY_TRACE") if a.method == "cc_gittins_3d" else None
    tf = open(trace, "w", newline="") if trace else None
    tw = csv.writer(tf) if tf else None
    if tw:
        assert len(a.seeds) == 1, "the SECONDARY trace wraps per process: one seed per job"
        tw.writerow(head)
        tf.flush()
    with a.out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        for seed in a.seeds:
            def emit(b, n, usd, arms, stop, seed=seed):
                tw.writerow(row(seed, b, n, usd, arms, stop))
                tf.flush()
            for b, n, usd, arms, stop in run(a.data, a.method, seed, emit if tw else None):
                w.writerow(row(seed, b, n, usd, arms, stop))
                fh.flush()
    evallog.write()


if __name__ == "__main__":
    main()

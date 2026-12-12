"""EXPLORATORY (fairness log 72): replay one baseline job and record which (plan, problem) cells it measured up to its
10%-budget answer. Pass-through wrappers at the observation step only; method and adapter code untouched; no model calls.
Run with the family's own venv, cwd third_party/.work and PYTHONPATH=<repo>, as run_baselines.py runs the job:
    <venv>/bin/python scripts/split_confirmation/baseline_record.py <family> <method> <matrices/setting> <seed> [--eps e] --out f.json
Writes {method, setting, seed, eps, budget, evaluations, plans (the 10% set, plan names), stop, cells [[plan, task_id], ...]}.
Self-checks (any failure raises, nothing is written): recorded cells are distinct and their count equals the 10% row's
evaluations; for CC-Gittins the full recorded sequence equals the method's own observed_cells.
"""
import argparse
import json
import sys
from pathlib import Path

F = 0.1


def agentopt(data, method, seed):
    import agentqo.baselines.adapters.agentopt as A
    from experiments.combined_objective.offline_radial_gittins import load_scope
    models, questions, _ = load_scope(str(data))
    got = {}
    if method == "cc_gittins":
        from experiments.combined_objective import run_two_direction_ablation as R
        orig = R.compact_lcb_run

        def wrap(result):                        # pass-through: keep the raw result (trace + observed_cells)
            got["r"] = result
            return orig(result)
        R.compact_lcb_run = wrap
    else:
        from experiments.combined_objective import run_three_objective_gittins as R3
        orig = R3.simulate_three_objective_gittins

        def wrap(*a, **k):
            got["r"] = out = orig(*a, **k)
            return out
        R3.simulate_three_objective_gittins = wrap
    rows = list(A.run(data, method, seed))
    r = got["r"]
    if method == "cc_gittins":
        trace = r.trace if hasattr(r, "trace") else r["trace"]
        own = r.observed_cells if hasattr(r, "observed_cells") else r["observed_cells"]
        seq = [(int(e.get("arm_index", e.get("selected_arm"))), q) for e in trace if e.get("question_ids")
               for q in e["question_ids"]]
        assert sorted(map(tuple, own)) == sorted(seq), "trace cells != the method's observed_cells"
    else:
        seq = [(int(a), q) for a, q in r["observed_cells"]]
    assert len(set(seq)) == len(seq), "duplicate cells"
    f, n, usd, arms, stop = next(x for x in rows if x[0] == F)
    assert list(questions) == list(range(len(questions)))        # question ids are the matrix column indices
    cells = [(models[a], int(q)) for a, q in seq[:int(n)]]
    return n, [models[i] for i in arms], stop, cells


def malbo(data, seed):
    import agentqo.baselines.adapters.malbo as M
    inst = {}

    class Rec(M.ReplayEvaluator):                # pass-through: keep the instance (its own `evaluated` list)
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            inst["ev"] = self
    M.ReplayEvaluator = Rec
    f, n, usd, rows, stop = next(x for x in M.run(data, seed) if x[0] == F)
    ev = inst["ev"]
    seen = list(dict.fromkeys(ev.evaluated))[: n // ev.Q] if n else []
    assert len(seen) * ev.Q == n
    return n, rows, stop, [(r, q) for r in seen for q in range(ev.Q)]           # each evaluation = the full eval mean


def llmselector(data, seed):
    import agentqo.baselines.adapters.llmselector as L
    inst = {}

    class Rec(L.ReplaySystem):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            inst["s"] = self
    L.ReplaySystem = Rec
    f, n, usd, r, stop = next(x for x in L.run(data, seed) if x[0] == F)
    order = sorted(inst["s"].seen, key=inst["s"].seen.get)[:n]
    return n, [r], stop, order


def scope(data, method, seed, eps):
    import agentqo.baselines.adapters.scope as S
    inst = {}

    class Rec(S.ReplayBenchmark):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            inst["b"] = self
    orig_build = S.build

    def build(*a, **k):
        inst["opt"] = o = orig_build(*a, **k)
        return o
    S.ReplayBenchmark, S.build = Rec, build
    rows = list(S.run(data, method, seed, eps))
    name, f, n, usd, recs, stop = next(x for x in rows if x[1] == F and "[ref_free]" not in x[0])
    bench, opt = inst["b"], inst["opt"]
    # the adapter's own accounting: reference cells first, then history cells in order, cut at the 10% count
    n_ref = len(bench.calls) - sum(1 for h in opt.history)
    seen = list(dict.fromkeys(bench.calls[:n_ref]))
    for h in opt.history:
        c = (bench.row_of(h.config), int(h.query))
        if c not in seen:
            seen.append(c)
    return n, recs, stop, seen[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("family")
    ap.add_argument("method")
    ap.add_argument("data", type=Path)
    ap.add_argument("seed", type=int)
    ap.add_argument("--eps", type=float)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.data = a.data.resolve()
    meta = json.loads((a.data / "metadata.json").read_text())
    plans, tasks = meta["plans"], meta["tasks"]
    name = list(plans.values())
    if a.family == "agentopt":
        n, set_, stop, cells = agentopt(a.data, a.method, a.seed)
        set_ = [plans[m] for m in set_]
        cells = [(plans[m], tasks[q]) for m, q in cells]
    else:
        n, set_, stop, cells = {"malbo": lambda: malbo(a.data, a.seed), "llmselector": lambda: llmselector(a.data, a.seed),
                                "scope": lambda: scope(a.data, a.method, a.seed, a.eps)}[a.family]()
        set_ = [name[r] for r in set_]
        cells = [(name[r], tasks[int(q)]) for r, q in cells]
    assert len(cells) == int(n) and len(set(cells)) == len(cells), (len(cells), n)
    out = {"method": f"{a.family}:{a.method}", "setting": meta["setting"], "seed": a.seed, "eps": a.eps, "budget": F,
           "evaluations": int(n), "plans": set_, "stop": stop, "cells": cells}
    tmp = a.out.with_suffix(".part")
    tmp.write_text(json.dumps(out))
    tmp.rename(a.out)


if __name__ == "__main__":
    sys.exit(main())

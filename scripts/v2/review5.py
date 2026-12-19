#!/usr/bin/env python3
"""Review 5 (fairness log 204): descriptive, post hoc; registered numbers unchanged. Node only, CPU only, existing outputs
and code only. Run at nice 19 (DEP2 has priority).
    nice -n 19 third_party/.venvs/main/bin/python scripts/v2/review5.py   -> results/v2/review/REVIEW5_20261219.md, review5_*.csv"""
import hashlib
import json
import re
import socket
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines import tables as T  # noqa: E402
from agentqo.baselines.metrics import REF  # noqa: E402
from agentqo.latsim.fit import betas_for  # noqa: E402
from agentqo.latsim.predict import PLACEMENTS as LS_PLACEMENTS, SETTINGS as LS_SETTINGS, load_setting  # noqa: E402
from agentqo.latsim.sim import pct, simulate  # noqa: E402
from agentqo.search.ground_truth import hv3, pareto_mask  # noqa: E402

OUT = ROOT / "results/v2/review"
K, PL, BUDGETS, SEEDS = 16, ("separate", "shared"), ("0.05", "0.1"), list(range(20))
X1S = ["hotpot_iso_q15_7", "hotpot_q15_7", "math_granite", "math_phi", "math_q15_7", "math_q3_14"]
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "")
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
params = json.loads((ROOT / "results/latsim/params.json").read_text())
pc = pd.read_csv(ROOT / "results/latsim/predictions.csv")
pc = pc[pc.k == K].set_index(["setting", "plan", "placement"]).pred_p95
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")


def quote(rel, pattern, n=None):
    out = []
    for i, line in enumerate((ROOT / rel).read_text().splitlines(), 1):
        if re.search(pattern, line):
            out.append(f"    {rel}:{i}: {line.strip()}")
    return out[:n] if n else out


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def table(df, fmt="{:.3f}"):
    rows = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return rows + [""]


md = ["# Review 5: four checks (fairness log 204)", f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", "",
      "Descriptive, post hoc, requested by internal review 5; registered numbers unchanged; existing outputs and code only; "
      "no new model runs.", ""]

# ======================================================================= 1. three-objective pairs lost by pruning
md += ["## 1. Three-objective pairs lost by accuracy-cost pruning (M5)", "", "Where latency enters (quoted code):", "",
       "- AgentQO search (agentqo/baselines/agentqo_method.py) has no latency anywhere; its objectives, NSGA-II call, the "
       "checking rule and the final filter use only observed accuracy and observed token cost:"]
md += quote("agentqo/baselines/agentqo_method.py", r"return np\.c_\[y\[:, 1\]|G, F = nsga2|good_enough\(d, cfg|keep = pareto_mask|def observed|return float\(self\._t\.correct")
md += ["- Words matching lat|p95|latency in that file: "
       f"{sum(1 for l in (ROOT / 'agentqo/baselines/agentqo_method.py').read_text().splitlines() if re.search(r'(?<![a-z])(lat|latency|p95)', l))}.",
       "- Latency enters only after search, when a returned plan's placement is predicted by frozen latsim:"]
md += quote("agentqo/latsim/predict.py", r"def predict_plan|lat = simulate\(problems|return \{\"pred_p50")
md += [""]

rows1, runs1 = [], []
for s in X1S:
    t = T.load(s)
    acc, tok = t.correct.mean(1), t.cost.mean(1)
    ix = {p: i for i, p in enumerate(t.plans)}
    summ = pd.concat(pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary)
    m95 = summ[summ.k == K].groupby(["plan", "placement"]).p95_s.mean()
    pairs = [(p, pl) for p in t.plans for pl in PL]
    assert all(pr in m95.index for pr in pairs), s
    A = np.array([acc[ix[p]] for p, _ in pairs])
    Cc = np.array([tok[ix[p]] for p, _ in pairs])
    L = np.array([m95[pr] for pr in pairs])
    front = pareto_mask(np.c_[Cc, L, -A])
    front_pairs = [pr for pr, f in zip(pairs, front) if f]
    two = set(np.array(t.plans)[pareto_mask(np.c_[tok, -acc])])          # exhaustive (accuracy, token cost) front plans
    cmax, lmax = REF * Cc.max(), REF * L.max()
    hv_front = hv3(A[front], Cc[front], L[front], cmax, lmax)
    reg = ROOT / f"results/v2/B/raw/agentqo/{s}.csv"
    rr = ROOT / f"results/v2/deploy2/reruns/agentqo/agentqo/{s}/all.csv"
    if not rr.exists() or sha(rr) != sha(reg):
        sys.exit(f"STOP: AgentQO rerun for {s} missing or not byte-identical to the registered output; 'checked' needs it")
    ev = pd.read_csv(rr.with_suffix(".evals.csv"), dtype={"run": str, "plan": str})
    checked_by = ev.groupby("run").plan.agg(lambda x: set(x))
    aq = pd.read_csv(reg, keep_default_na=False)
    aq["b"] = pd.to_numeric(aq.budget, errors="coerce").map(lambda v: f"{v:g}" if v == v else "")
    for r in aq[aq.b.isin(BUDGETS) & aq.seed.isin(SEEDS)].itertuples():
        ret = [p for p in str(r.plans).split(";") if p]
        chk = checked_by.get(f"s{r.seed}_b{float(r.b)}", set())
        assert set(ret) <= chk, (s, r.seed, r.b)
        best = [(p, min(PL, key=lambda pl: (pc[(s, p, pl)], PL.index(pl)))) for p in ret]
        hv = hv3([acc[ix[p]] for p, _ in best], [tok[ix[p]] for p, _ in best], [m95[b] for b in best], cmax, lmax)
        runs1.append({"setting": s, "budget": r.b, "seed": r.seed, "front_pairs": len(front_pairs), "returned": len(ret),
                      "checked": len(chk),
                      "b_front_plan_returned": np.mean([p in ret for p, _ in front_pairs]),
                      "c_front_plan_checked": np.mean([p in chk for p, _ in front_pairs]),
                      "d_hv_ratio": hv / hv_front})
    rows1.append({"setting": s, "plans": len(t.plans), "pairs": len(pairs), "3-obj front pairs": len(front_pairs),
                  "front plans": len({p for p, _ in front_pairs}),
                  "front pairs whose plan is on the 2-obj (acc, cost) front": np.mean([p in two for p, _ in front_pairs])})
    print(f"1: {s} done", flush=True)
r1 = pd.DataFrame(runs1)
r1.to_csv(OUT / "review5_item1_runs.csv", index=False)
f1 = pd.DataFrame(rows1)
f1.to_csv(OUT / "review5_item1_fronts.csv", index=False)
agg = []
for b in BUDGETS:
    x = r1[r1.budget == b]
    for s, g in list(x.groupby("setting")) + [("pooled (mean over the 120 runs)", x)]:
        agg.append({"budget": b, "setting": s, "runs": len(g), "returned (mean)": g.returned.mean(),
                    "checked (mean)": g.checked.mean(), "b: front pairs, plan returned": g.b_front_plan_returned.mean(),
                    "c: front pairs, plan checked": g.c_front_plan_checked.mean(), "d: HV ratio (median)": g.d_hv_ratio.median(),
                    "d: HV ratio (mean)": g.d_hv_ratio.mean()})
a1 = pd.DataFrame(agg)
a1.to_csv(OUT / "review5_item1_summary.csv", index=False)
md += ["Exhaustive three-objective front over (plan, placement) pairs (exhaustive accuracy on eval problems, mean token cost, "
       "measured X1 p95 at K=16; separate and shared):", ""]
md += table(f1)
md += ["Per budget, AgentQO's registered runs (20 seeds). b, c = share of front pairs whose plan AgentQO returned / checked "
       "(checked = every plan it evaluated at any stage, from its byte-identical DEP2 logging rerun). d = 3-objective HV of "
       "its returned plans, each at the placement with the lower latsim p95, scored on measured values, over the exhaustive "
       "front's HV (reference 1.1 x max cost and p95, accuracy 0).", ""]
md += table(a1)

# ======================================================================= 2. full cost accounting
md += ["## 2. Full cost accounting (M8)", ""]
lt = []
for s in ["math_q15_7", "math_tiers", "complex_q15_7"]:
    c0 = time.process_time()
    probs = load_setting(str(ROOT / "results/v2"), s)
    c1 = time.process_time()
    n, dev = 0, 0.0
    for p, pr in probs.items():
        models = sorted({c[0] for q in pr for c in q})
        for pl in LS_PLACEMENTS:
            lat = simulate(pr, params["models"], K, betas_for(models, pl, params))
            if (s, p, pl) in pc.index:
                dev = max(dev, abs(pct(lat, 0.95) - pc[(s, p, pl)]))
            n += 1
    c2 = time.process_time()
    lt.append({"setting": s, "plans": len(probs), "pairs scored": n, "load CPU s": c1 - c0, "scoring CPU s": c2 - c1,
               "per pair CPU ms": 1000 * (c2 - c1) / n, "max |p95 - predictions.csv|": dev})
    print(f"2: latsim {s} done", flush=True)
lt = pd.DataFrame(lt)
lt.to_csv(OUT / "review5_item2_latsim_cpu.csv", index=False)
jobs = pd.read_csv(ROOT / "third_party/.work/agentqo_peak/jobs.csv")
cpucol = "cpu_s"
assert cpucol in jobs.columns, list(jobs.columns)
imports = [l.strip() for l in (ROOT / "agentqo/baselines/agentqo_method.py").read_text().splitlines() if l.startswith(("from ", "import "))]
md += [f"latsim CPU time, single-threaded process CPU time on this node, K=16, 64 problems per plan, placements "
       f"{', '.join(LS_PLACEMENTS)}:", ""]
md += table(lt)
md += [f"Registered AgentQO CPU time: third_party/.work/agentqo_peak/jobs.csv, {len(jobs)} runs, max {cpucol} = "
       f"{jobs[cpucol].max():.1f}. It times only AgentQO's search: agentqo_peak.py's job() calls agentqo() and nothing else:"]
md += quote("scripts/baselines/agentqo_peak.py", r"r = agentqo\(t, |^def job")
md += [f"and agentqo_method.py imports no latsim module: {'; '.join(imports)}. So the 3.1 CPU-s includes NO latsim time.", ""]

gp = []
for s, d in LS_SETTINGS.items():
    base = ROOT / "results/v2" / d / "plans/h3_calls.csv"
    f = base if base.exists() else Path(str(base) + ".gz")
    if not f.exists():
        continue
    h = pd.read_csv(f, usecols=["plan", "task_id", "latency_s", "cache_hit"])
    per = h.groupby(["plan", "task_id"]).latency_s.sum()
    try:
        t = T.load(s)
        P, Q = t.P, t.Q
    except Exception:
        P, Q = h.plan.nunique(), np.nan
    executed = h[~h.cache_hit.astype(str).str.lower().eq("true")].latency_s.sum()
    gp.append({"setting": s, "plans": P, "eval problems": Q, "mean call-seconds per (plan, problem)": per.mean(),
               "10% of P x Q, call-hours (no batching credit)": 0.1 * P * Q * per.mean() / 3600,
               "calls executed (not cache hits)": int((~h.cache_hit.astype(str).str.lower().eq("true")).sum()),
               "executed call-hours, whole table": executed / 3600})
    print(f"2: gpu {s} done", flush=True)
gp = pd.DataFrame(gp)
gp.to_csv(OUT / "review5_item2_gpu.csv", index=False)
md += ["Evaluation budget in GPU terms. Per-evaluation GPU timing is NOT recorded: the plan tables were built problem by "
       "problem with a call cache shared across plans, 32 workers, two GPUs (small and large model on separate GPUs), and "
       "the runs record per-call latency (h3_calls.csv latency_s, cache_hit) and phase timestamps only. From per-call "
       "latency: a (plan, problem) evaluation's call-seconds = the sum of its calls' latencies; '10% of P x Q' multiplies "
       "the mean by 10% of the evaluations (each as if run alone, so no batching credit: an upper bound on GPU-busy "
       "time); 'executed' sums the latency of the calls actually sent (cache hits excluded), i.e. the whole exhaustive "
       "table. Call latency was measured under 32-way concurrency, so it is not GPU-time per call.", ""]
md += table(gp)

# ======================================================================= 3. accuracy under both placements
x3 = []
for s in X1S:
    fr = []
    for pl in PL:   # run folders as listed in X1_coverage.csv (shared runs of three settings are in X1_vmB)
        d = (ROOT / "results/v2" / cov[(cov.setting == s) & (cov.placement == pl)].summary.iloc[0]).parent
        for f in sorted(d.glob("run_*_r*.csv")):
            fr.append(pd.read_csv(f, usecols=["plan", "placement", "repeat", "task_id", "correct"]))
    x = pd.concat(fr)
    assert set(x.placement) == set(PL), (s, set(x.placement))
    w = x.pivot_table(index=["plan", "task_id", "repeat"], columns="placement", values="correct", aggfunc="first").dropna()
    cross = float((w["separate"] != w["shared"]).mean())
    within = {}
    for pl in PL:
        v = x[x.placement == pl].pivot_table(index=["plan", "task_id"], columns="repeat", values="correct", aggfunc="first").dropna()
        within[pl] = float((v[0] != v[1]).mean()) if {0, 1} <= set(v.columns) else float("nan")
    x3.append({"setting": s, "matched outcomes": len(w), "differ separate vs shared (same repeat)": cross,
               "flip r0 vs r1, separate": within["separate"], "flip r0 vs r1, shared": within["shared"],
               "accuracy separate - shared (points)": 100 * (x[x.placement == "separate"].correct.mean()
                                                             - x[x.placement == "shared"].correct.mean())})
x3 = pd.DataFrame(x3)
x3.to_csv(OUT / "review5_item3_placement_correctness.csv", index=False)
md += ["## 3. Accuracy under both placements (minor 2)", "",
       "X1 recorded correctness per (plan, problem, repeat) (run_<plan>_r<rep>.csv, column correct). Share of outcomes "
       "that differ between the separate and shared runs of the same plan, problem and repeat index, beside the "
       "run-to-run flip rate between the two repeats within one placement (same X1 runs). For math_granite, math_phi "
       "and math_q3_14 the shared runs were measured on a second VM (X1_vmB), so separate vs shared there also differs "
       "by machine:", ""]
md += table(x3)

# ======================================================================= 4. equation 3 definitions
md += ["## 4. Equation 3 definitions (M7)", "",
       "Measured (H4 grid fit, scripts/h4_fit.py load_cells): u = union of a model's request intervals / level wall time; "
       "omega = intersection of the small and large busy intervals / wall time; multiplier 1 + beta * u_other * omega:"]
md += quote("scripts/h4_fit.py", r"u = \{m: length\(iv\[m\]\) / wall|overlap = length\(intersect|return 1\.0 \+ beta \* c\[\"u_other\"\]|AgentIconq L = ")
md += ["Predicted (H4 fixed point, scripts/h4_fit.py simulate; used by the A2 latency model, scripts/v2/pareto.py): "
       "u_m = 1 - (1 - share_m)^K, omega = u_small * u_large:"]
md += quote("scripts/h4_fit.py", r"new_u\[m\] = 1 - \(1 - share\) \*\* k|ov = u\[\"small\"\] \* u\[\"large\"\]|\"overlap\": u\[\"small\"\] \* u\[\"large\"\]")
md += quote("scripts/v2/pareto.py", r"lambda m, u_other, ov, conc: 1\.0 \+ beta\[m\] \* u_other \* ov|return \{m: 1\.0 \+ beta\[m\] \* state")
md += ["latsim (the registered latency model) has no u or omega: a server's rates are divided by 1 + sum of beta over "
       "the other servers busy at that instant (indicator), event by event:"]
md += quote("agentqo/latsim/sim.py", r"busy_o = 1 while server|slow = 1\.0 \+ sum\(b for")
md += ["",
       "Can u_b * omega count the same time twice? omega is the fraction of time BOTH models are busy, so every overlapping "
       "second is also inside u_b (omega <= u_b). The product is not a sum, so no second is added twice, but the overlap "
       "time enters through both factors: in the measured fit the term is beta * u_b * omega, and in the fixed point, "
       "where omega = u_a * u_b, it is beta * u_a * u_b^2. If Eq. 3 means 'the fraction of a's time during which b is "
       "busy', that quantity is omega / u_a, and u_b * omega is not it. latsim, which produces the paper's latency "
       "predictions, does not use Eq. 3's product.", ""]
bq = params.get("beta_quantile")
md += ["Does latsim use omega = u_small x u_large? No. latsim has no busy fraction and no overlap fraction: at each event "
       "it multiplies a server's per-token times by 1 + beta for every OTHER server that has a call at that instant (lines "
       "quoted above). Overlap is therefore resolved in time, not averaged. omega = u_small x u_large appears only in the H4 "
       "fixed point (h4_fit.simulate), which the A2 latency model (scripts/v2/pareto.py) uses; there the multiplier is "
       "1 + beta x u_other x omega, with u_other and omega both from the fixed point.", "",
       "Were the betas fitted with the same formula used in prediction?",
       f"- latsim betas: {'; '.join(sorted(params['betas']))} grids, quantile {bq}, read from each grid's "
       "fit_results.json / mps_fit.json, model AgentIconq (fit.py grid_betas):"]
md += quote("agentqo/latsim/fit.py", r"fr = json\.load\(open\(f\"\{results\}/P5/h4grid|\"shared\": dict\(zip\(names, fr\[f\"AgentIconq_|b = params\[\"betas\"\]\[grid_pair")
md += ["  That AgentIconq fit (h4_fit.py factor and load_cells, quoted above) regresses latency on 1 + beta x u_other x omega "
       "with u_other and omega MEASURED per grid level (interval unions over the level's wall time). latsim then applies the "
       "same beta as 1 + beta x 1[other server busy now]. So the fitted formula (time-averaged u_other x omega) and the "
       "prediction formula (instantaneous indicator) are NOT the same; latsim's betas are not refitted under its own "
       "formula. What latsim checked against its own formula is only the choice of quantile (p50 vs p95 fit), scored on "
       "P5 shared / shared_mps runs:"]
md += quote("agentqo/latsim/fit.py", r"params\[\"beta_quantile\"\], params\[\"beta_choice_scores\"\]")
md += [f"  recorded choice: {bq}, scores {params.get('beta_choice_scores')}.",
       "- A2 betas (configs/v2_interference.yaml, the Qwen 1.5B/7B p95 AgentIconq fit): same functional form as the fit "
       "(1 + beta x u_other x omega), but in prediction u_other and omega come from the fixed point, with omega = "
       "u_small x u_large, while the fit used measured omega (the measured intersection of busy intervals, which need not "
       "equal the product of the busy fractions). Same formula, different estimator of omega.", ""]

(OUT / "REVIEW5_20261219.md").write_text("\n".join(md) + "\n")
print("\n".join(md))

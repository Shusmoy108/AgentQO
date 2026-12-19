#!/usr/bin/env python3
"""Review round 4 (fairness log 197): (a) latsim throughput by completion count (N / simulated makespan) vs the registered
K / mean; (b) latsim p95 / measured p95 of the pairs each section-1A rule chose vs its candidate pool. Descriptive, post hoc;
registered numbers unchanged; existing node outputs only (no simulation). Node only.
    third_party/.venvs/main/bin/python scripts/v2/review4.py   -> results/v2/review/REVIEW4_20261219.md, review4_*.csv"""
import json
import socket
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.metrics.cost_model import gpus_for, load_prices  # noqa: E402
from agentqo.policies.v2_rules import parse_plan_name  # noqa: E402
from scripts.run_real_pipeline import WORKFLOWS  # noqa: E402
from scripts.v2.pareto import two_step  # noqa: E402

OUT = ROOT / "results/v2/review"
RATE = load_prices(ROOT / "configs/v2_prices.yaml")["gpu_hour_usd"]
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "")
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
pairs = pd.read_csv(OUT / "review3_item1A_pairs.csv")
grid = pd.read_csv(OUT / "review3_item1A_limit_grid.csv")
s6 = pd.read_csv(ROOT / "results/v2/deploy/s6_latsim_throughput.csv", comment="#")
KEY = ["setting", "plan", "placement"]


def task(s):
    return "HotpotQA" if s.startswith("hotpot") else "math"


# ------------------------------------------------------------------ (a)
a = pairs.merge(s6, on=KEY, how="outer", validate="1:1", indicator=True)
if (a._merge != "both").any() or len(a) != len(s6):
    sys.exit(f"STOP: pairs and S6 rows differ: {a[a._merge != 'both'][KEY].head().to_dict('records')}")
a["tput_ms"] = a.pred_conc / a.pred_mean_s                       # N / makespan = (sum lat / makespan) / mean lat
nmod = np.where(a.mixed, 2, 1)
gpus = np.array([gpus_for(pl, n, "needed") for pl, n in zip(a.placement, nmod)])
tput_cost = gpus * RATE / 3600 / a.pcost                         # pcost = gpus * (makespan / N) * RATE / 3600
dev = (tput_cost / a.tput_ms - 1).abs().max()
if dev > 1e-9:
    sys.exit(f"STOP: N / makespan from the pairs file's cost disagrees with concurrency / mean (max rel. dev. {dev:.2e})")
a["task"] = a.setting.map(task)
a["r_ms"], a["r_reg"] = a.tput_ms / a.meas_tput, a.pred_tput / a.meas_tput
if (abs((a.r_reg - 1).abs() - a.err) > 1e-12).any():
    sys.exit("STOP: registered S6 error does not reproduce")


def summ(g):
    return pd.Series({"pairs": len(g),
                      "N/makespan: median pred/meas": g.r_ms.median(), "mean |err|": (g.r_ms - 1).abs().mean(),
                      "within 10%": ((g.r_ms - 1).abs() <= 0.10).mean(),
                      "K/mean (registered S6): median pred/meas": g.r_reg.median(), "mean |err| ": (g.r_reg - 1).abs().mean(),
                      "within 10% ": ((g.r_reg - 1).abs() <= 0.10).mean(),
                      "sim. concurrency (median)": g.pred_conc.median()})


ta = pd.DataFrame([{"task": k[0], "placement": k[1], **summ(x)} for k, x in a.groupby(["task", "placement"])])
sa = pd.DataFrame([{"setting": k[0], "placement": k[1], **summ(x)} for k, x in a.groupby(["setting", "placement"])])
a[KEY + ["task", "pred_conc", "pred_mean_s", "tput_ms", "pred_tput", "meas_tput", "r_ms", "r_reg"]].to_csv(
    OUT / "review4_a_pairs.csv", index=False)
ta.to_csv(OUT / "review4_a_by_task.csv", index=False)
sa.to_csv(OUT / "review4_a_by_setting.csv", index=False)

# ------------------------------------------------------------------ (b)
pairs["r"] = pairs.pp95 / pairs.mp95
g = grid[grid.pred_row]
rows, chosen_rows = [], []
for s, d in pairs.groupby("setting"):
    cfg = json.loads((ROOT / f"results/v2/P6/{s}/pareto_gpusneeded/run_config.v2.json").read_text())
    topo = list(WORKFLOWS[cfg["workflow"]][1]().topological_order)
    pts = [{**p, "plan_set": parse_plan_name(p["plan"], topo), "cost": p["pcost"], "p95_latency": p["pp95"]}
           for p in d.to_dict("records")]
    seq_pool = {f"{p['plan']}|{p['placement']}" for p in two_step(pts, len(topo))}
    r = {f"{p['plan']}|{p['placement']}": p["r"] for p in pts}
    gs = g[g.setting == s]
    if not set(gs.seq) <= seq_pool or not set(gs.joint) <= set(r):
        sys.exit(f"STOP: {s}: a section-1A choice is not in the rebuilt candidate pool")
    for rule, col, pool in (("joint", "joint", set(r)), ("sequential", "seq", seq_pool)):
        ch = sorted(set(gs[col]))
        cr, pr_, cell = np.array([r[x] for x in ch]), np.array([r[x] for x in pool]), np.array([r[x] for x in gs[col]])
        rows.append({"setting": s, "rule": rule, "limits": len(gs), "chosen pairs": len(ch),
                     "chosen: median pred/meas p95": np.median(cr), "pool size": len(pool),
                     "pool: median pred/meas p95": np.median(pr_),
                     "chosen: share underestimated >10%": (cr < 0.9).mean(), "pool: share underestimated >10%": (pr_ < 0.9).mean(),
                     "per limit: median pred/meas p95": np.median(cell), "per limit: share underestimated >10%": (cell < 0.9).mean()})
        chosen_rows += [{"setting": s, "rule": rule, "pair": x, "pred_over_meas_p95": r[x], "limits_chosen": int((gs[col] == x).sum())}
                        for x in ch]
tb = pd.DataFrame(rows)
tb.to_csv(OUT / "review4_b_summary.csv", index=False)
pd.DataFrame(chosen_rows).to_csv(OUT / "review4_b_chosen.csv", index=False)


# ------------------------------------------------------------------ report
def table(df, fmt="{:.3f}"):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    out += ["| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return out + [""]


md = ["# Review round 4: two descriptive checks (fairness log 197)",
      f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", "",
      "Descriptive, post hoc; registered numbers unchanged; computed from existing node outputs only (no simulation, no new runs).",
      "", "## (a) latsim throughput by completion count (N / simulated makespan) beside the registered K / mean",
      "N / makespan = simulated concurrency / predicted mean latency, from the frozen-latsim run of section 1A (N = 64, K = 16, "
      "drain included; cross-checked against the makespan in 1A's predicted cost). K / mean and measured throughput: the "
      "registered S6 file. pred/meas = predicted / measured throughput; |err| = |pred/meas - 1|. Per setting: review4_a_by_setting.csv.", ""]
md += table(ta)
md += ["## (b) Winner's curse on latency: chosen pairs vs the pool they were chosen from",
       "Rules and limits of REVIEW3 section 1A (limits where sequential has a predicted-feasible choice). Ratio = latsim p95 / "
       "measured p95. Pool: joint = all pairs of the setting; sequential = its two-step list from latsim predictions. "
       "'Chosen' counts each distinct chosen pair once; 'per limit' counts each limit at which it was chosen. "
       "Underestimated >10% = ratio < 0.9.", ""]
md += table(tb)
(OUT / "REVIEW4_20261219.md").write_text("\n".join(md) + "\n")
print("\n".join(md))

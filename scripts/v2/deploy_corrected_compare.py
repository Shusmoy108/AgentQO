#!/usr/bin/env python3
"""v1 registered vs v1 corrected (fairness log 210; POST HOC CORRECTION THAT FAVORS AgentQO). Reads only
results/v2/deploy/{tests,deployments}.csv and results/v2/deploy/corrected_gpus/{tests,deployments}.csv; writes
results/v2/deploy/corrected_gpus/COMPARE_v1_registered_vs_corrected.md. Node only."""
import math
import socket
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R, C = ROOT / "results/v2/deploy", ROOT / "results/v2/deploy/corrected_gpus"
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "")
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
rd = lambda p: pd.read_csv(p, comment="#")  # noqa: E731
t0, t1 = rd(R / "tests.csv"), rd(C / "tests.csv")
d0, d1 = rd(R / "deployments.csv"), rd(C / "deployments.csv")
KEY = ["variant", "method", "budget", "eps", "setting", "seed", "d", "c"]


def fmt(r):   # D1_pct = 100 (exp(mean log ratio) - 1); interval the same way
    e = lambda v: 100 * (math.exp(v) - 1)  # noqa: E731
    return f"{r.D1_pct:+.1f}% [{e(r.D1_lo):+.1f}, {e(r.D1_hi):+.1f}]"


md = ["# deploy-v1: registered vs corrected GPU count (POST HOC CORRECTION THAT FAVORS AgentQO; fairness log 210)",
      f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", "",
      "Corrected = the registered analysis (tag prereg-deploy-v1) with one line changed: AgentQO's predicted GPU cost uses "
      "gpus_for(placement, n_models, \"needed\") (1 GPU on shared) instead of the plan's model count on both placements. "
      "The registered script and outputs are unchanged; this is post hoc and favors AgentQO.", ""]
for variant in ["primary"] + sorted(set(t0.variant) - {"primary"}):
    for b in sorted(set(t0.budget), reverse=True):
        a = t0[(t0.variant == variant) & (t0.budget == b)].set_index("comparator")
        z = t1[(t1.variant == variant) & (t1.budget == b)].set_index("comparator")
        if a.empty:
            continue
        md += [f"## {variant}, budget {b:g}", "",
               "| comparator | D1 registered | D1 corrected | D2 diff registered | D2 diff corrected | DEP registered | DEP corrected |",
               "|---|---|---|---|---|---|---|"]
        for c in a.index:
            x, y = a.loc[c], z.loc[c]
            md.append(f"| {c} | {fmt(x)} | {fmt(y)} | {100 * x.D2_diff:+.1f} [{100 * x.D2_lo:+.1f}, {100 * x.D2_hi:+.1f}] | "
                      f"{100 * y.D2_diff:+.1f} [{100 * y.D2_lo:+.1f}, {100 * y.D2_hi:+.1f}] | "
                      f"{'HOLDS' if x.DEP else 'fails'} | {'HOLDS' if y.DEP else 'fails'} |")
        md += [f"DEP holds: registered {int(a.DEP.sum())} of {len(a)}, corrected {int(z.DEP.sum())} of {len(z)}.", ""]
        if variant != "primary":
            break   # secondary variants: 10% only beyond the primary
m = d0.merge(d1, on=KEY, suffixes=("_r", "_c"))
assert len(m) == len(d0) == len(d1)
other = m[~m.method.str.contains("AgentQO", case=False)]
assert ((other.plan_r == other.plan_c) & (other.placement_r == other.placement_c)).all(), "a baseline deployment changed"
aq = m[m.method.str.contains("AgentQO", case=False)]
rows = ["| variant | budget | AgentQO deployments | changed (plan or placement) | share | feasible registered | feasible corrected |",
        "|---|---|---|---|---|---|---|"]
for (v, b), g in aq.groupby(["variant", "budget"]):
    ch = (g.plan_r != g.plan_c) | (g.placement_r != g.placement_c)
    rows.append(f"| {v} | {b:g} | {len(g)} | {int(ch.sum())} | {ch.mean():.1%} | {g.feasible_r.mean():.1%} | {g.feasible_c.mean():.1%} |")
md += ["## AgentQO deployments that change", "", "Baseline deployments: identical in both runs (checked).", ""] + rows + [""]
(C / "COMPARE_v1_registered_vs_corrected.md").write_text("\n".join(md) + "\n")
print("\n".join(md))

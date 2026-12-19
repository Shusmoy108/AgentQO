#!/usr/bin/env python3
"""Review 2 (fairness log 189): descriptive numbers, no registered test, no new runs. Node only.
    third_party/.venvs/main/bin/python scripts/v2/review2.py   -> results/v2/review/REVIEW2_20261219.md (+ review2_*.csv)"""
import glob
import platform
import socket
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.metrics.cost_model import gpus_for  # noqa: E402

OUT = ROOT / "results/v2/review"
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "") \
    if Path("/proc/cpuinfo").exists() else platform.processor()
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
md = [f"# Review 2: descriptive numbers (fairness log 189; no registered test, no new runs)",
      f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", ""]


def nmodels(setting: str) -> pd.Series:
    t = pd.read_parquet(ROOT / f"results/v2/B/tables/{setting}.parquet", columns=["plan", "genome"])
    return t.drop_duplicates("plan").set_index("plan").genome.map(lambda g: len(set(g)))


def table(df: pd.DataFrame, fmt="{:.3f}") -> list:
    cols = list(df.columns)
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        rows.append("| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return rows + [""]


# 1. P5 GPU-seconds per problem
nm = nmodels("math_q15_7")
p5 = pd.concat(pd.read_csv(ROOT / f"results/v2/P5/{pl}/placement_summary.csv") for pl in ("separate", "shared", "shared_mps"))
p5 = p5[p5.k == 16]
assert set(p5.plan) <= set(nm.index) and p5.groupby(["plan", "placement"]).size().eq(3).all()
p5["gpu_s"] = [gpus_for(r.placement, nm[r.plan], "needed") / r.throughput_per_s for r in p5.itertuples()]
g1 = p5.groupby(["plan", "placement"]).gpu_s.agg(["mean", "min", "max"]).reset_index()
g1.insert(1, "models", g1.plan.map(nm))
g1.to_csv(OUT / "review2_item1_p5_gpu_seconds.csv", index=False)
w = g1.assign(v=g1.apply(lambda r: f"{r['mean']:.3f} [{r['min']:.3f}-{r['max']:.3f}]", axis=1)).pivot(index="plan", columns="placement", values="v")
w.insert(0, "models", w.index.map(nm))
ov = g1[g1.plan == "only_verifier"].set_index("placement")["mean"].round(3)
exp = {"separate": 0.367, "shared": 0.379, "shared_mps": 0.312}
md += ["## 1. Figure 1a GPU time (P5, GSM8K, Qwen 1.5B/7B, K=16, 3 repeats; gpus=needed)",
       "GPU-seconds per problem = GPUs needed / throughput_per_s; mean [min-max] over repeats.", ""]
md += table(w.reset_index())
md += [f"only_verifier: separate {ov['separate']:.3f}, shared {ov['shared']:.3f}, shared_mps {ov['shared_mps']:.3f}; "
       f"expected 0.367 / 0.379 / 0.312: " + ("MATCH (3 decimals)" if all(ov[k] == v for k, v in exp.items()) else
                                                "DIFFERS: " + ", ".join(f"{k} {ov[k]:.3f} vs {v}" for k, v in exp.items() if ov[k] != v)), ""]

# 2. shared vs separate GPU time, mixed plans, X1 K=16
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
both = sorted(s for s, g in cov.groupby("setting") if set(g.placement) == {"separate", "shared"})
assert len(both) == 6
r2 = []
for s in both:
    summ = pd.concat(pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary)
    summ = summ[summ.k == 16]
    n = nmodels(s)
    summ["gpu_s"] = [gpus_for(r.placement, n[r.plan], "needed") / r.throughput_per_s for r in summ.itertuples()]
    m = summ.groupby(["plan", "placement"]).gpu_s.mean().unstack()
    m = m[m.index.map(n) == 2]
    r2 += [{"setting": s, "plan": p, "ratio": v} for p, v in (m.shared / m.separate).items()]
r2 = pd.DataFrame(r2)
r2.to_csv(OUT / "review2_item2_mixed_ratio.csv", index=False)
agg = lambda g: pd.Series({"mixed plans": len(g), "min": g.ratio.min(), "median": g.ratio.median(), "max": g.ratio.max(),
                          "shared cheaper": f"{(g.ratio < 1).mean():.1%}"})
t2 = pd.concat([r2.groupby("setting").apply(agg).reset_index(), agg(r2).to_frame().T.assign(setting="ALL")])
t2["mixed plans"] = t2["mixed plans"].astype(int)
md += ["## 2. Shared / separate GPU-seconds per problem, mixed plans (X1, K=16, gpus=needed: 1 GPU vs 2)",
       "ratio = mean over repeats of shared GPU-seconds / mean over repeats of separate GPU-seconds; < 1 = shared cheaper.", ""]
md += table(t2[["setting", "mixed plans", "min", "median", "max", "shared cheaper"]])

# 3. A2 gaps, gpus=needed (existing P6 outputs)
r3, top = [], []
third = lambda q: "tightest (10-30)" if q <= 30 else ("middle (40-70)" if q <= 70 else "loosest (80-100)")
for s in sorted(p.parent.name for p in (ROOT / "results/v2/P6").glob("*/pareto_gpusneeded")):
    g = pd.read_csv(ROOT / f"results/v2/P6/{s}/pareto_gpusneeded/limit_gaps.csv")
    g["gap"] *= 100
    g["third"] = g.p95_pct.map(third)
    mx = g.gap.max()
    at = g[g.gap >= mx - 1e-9]
    bythird = g.groupby("third").gap.max()
    r3.append({"setting": s, "grid rows": len(g), "max": mx, "median": g.gap.median(), "mean": g.gap.mean(),
               "max at p95 decile(s)": ",".join(str(q) for q in sorted(at.p95_pct.unique())),
               "max in third(s)": "; ".join(sorted(at.third.unique())),
               "max tightest": bythird.get("tightest (10-30)", np.nan), "max middle": bythird.get("middle (40-70)", np.nan),
               "max loosest": bythird.get("loosest (80-100)", np.nan)})
r3 = pd.DataFrame(r3)
assert len(r3) == 10, len(r3)
r3.to_csv(OUT / "review2_item3_a2_gaps.csv", index=False)
md += ["## 3. A2 gaps, joint vs two-step, gpus=needed (results/v2/P6/<s>/pareto_gpusneeded/limit_gaps.csv; points)",
       "Over the registered grid rows (cost decile x p95 decile, rows where two-step has a feasible plan). "
       "Thirds of the p95-limit deciles: tightest 10-30, middle 40-70, loosest 80-100.", ""]
md += table(r3, "{:.1f}")
md += [f"Median of the per-setting medians: {r3['median'].median():.1f} points. "
       f"Check: math_q15_7 max {r3.set_index('setting').at['math_q15_7', 'max']:.1f} (expected 34), "
       f"math_q3_14 {r3.set_index('setting').at['math_q3_14', 'max']:.1f} (21.5), "
       f"complex_q15_7 {r3.set_index('setting').at['complex_q15_7', 'max']:.1f} (38).", ""]

# 4. error direction on the 938 X1 pairs (W4's merge)
lt = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(ROOT / "results/v2/B/tables/*_latency.parquet"))))
lt = lt[(lt.flag == "measured") & (lt.k == 16) & lt.placement.isin(["separate", "shared"])]
d = lt.merge(pd.read_csv(ROOT / "results/v2/B/raw/atlas/latency_estimates.csv"), on=["setting", "plan"], how="left")
assert len(d) == 938 and d.atlas_p95_s.notna().all() and d.latsim_frozen_p95.notna().all()
r4 = []
for name, col in (("Atlas (p95)", "atlas_p95_s"), ("latsim (frozen)", "latsim_frozen_p95")):
    e = d[col].to_numpy(float) / d.measured_p95.to_numpy(float) - 1
    r4.append({"estimator": name, "pairs": len(e), "over > 20%": float(np.mean(e > 0.2)), "under > 20%": float(np.mean(e < -0.2)),
               "within 20%": float(np.mean(np.abs(e) <= 0.2)), "median pred/meas": float(np.median(e + 1))})
r4 = pd.DataFrame(r4)
r4["sum"] = r4[["over > 20%", "under > 20%", "within 20%"]].sum(axis=1)
r4.to_csv(OUT / "review2_item4_direction.csv", index=False)
md += ["## 4. Error direction on the 938 X1 pairs (K=16); e = predicted / measured p95 - 1", ""] + table(r4)

# 5. Atlas on the 402-pair set
at = pd.read_csv(ROOT / "results/v2/B/raw/atlas/latency_estimates.csv")
md += ["## 5. Atlas on the 402-pair set (X1b, K = 4/8/32)",
       f"Not computed. Atlas's estimates (results/v2/B/raw/atlas/latency_estimates.csv, columns {', '.join(at.columns)}) are one p95 "
       "per (setting, plan), built from isolated per-stage profiles (agentqo/baselines/adapters/atlas.py): there is no K and no "
       "placement. They were compared at K=16 only (W4, entry 181). No estimate exists for K in {4, 8, 32}; using the same value "
       "at other loads would be an extrapolation, so no number is reported.", ""]
(OUT / "REVIEW2_20261219.md").write_text("\n".join(md))
print("\n".join(md))

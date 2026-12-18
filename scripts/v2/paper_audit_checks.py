#!/usr/bin/env python3
"""Derived values for the paper number audit (fairness log 172), computed on the node from node outputs only.

    third_party/.venvs/main/bin/python scripts/v2/paper_audit_checks.py > results/v2/B/paper_audit_checks.txt

Each line: a label and the value(s) the paper's number is checked against. Reads only; writes nothing else.
"""
import glob
import statistics as st

import pandas as pd

R = "results/v2"

# P5 (Figure 1a, sec. 5.2): mean and median p95 over the three repeats, K = 16
for pl in ("separate", "shared", "shared_mps"):
    d = pd.read_csv(f"{R}/P5/{pl}/placement_summary.csv")
    for plan, g in d.groupby("plan"):
        print(f"P5 {pl:10s} {plan:20s} p95 mean {g.p95_s.mean():.3f} median {g.p95_s.median():.3f} repeats {len(g)}")

# Intro example: math_q15_7 eval accuracy and cost of three plans
t = pd.read_parquet(f"{R}/B/tables/math_q15_7.parquet")
e = t[t.split == "eval"].groupby("plan").agg(acc=("correct", "mean"), usd=("cost_usd", "mean"))
s, l, v = e.loc["all_small"], e.loc["all_large"], e.loc["only_verifier"]
print(f"math_q15_7 eval acc all_small {s.acc:.4f} all_large {l.acc:.4f} only_verifier {v.acc:.4f}; "
      f"only_verifier extra-cost share {(v.usd - s.usd) / (l.usd - s.usd):.4f}")

# Intro: single-researcher upgrades in the 10-agent workflow, eval accuracy minus all-small (points)
t = pd.read_parquet(f"{R}/B/tables/complex_q15_7.parquet")
e = t[t.split == "eval"].groupby("plan")["correct"].mean()
for p in sorted(x for x in e.index if x.startswith("only_")):
    print(f"complex_q15_7 {p:22s} minus all_small {100 * (e[p] - e['all_small']):+.2f} points")

# Interference fits: held-out MAPE p95 per model over tests and pairs
rows = []
for f in sorted(glob.glob(f"{R}/P5/h4grid/*/fit/tests.csv") + glob.glob(f"{R}/X1c/phi/fit/tests.csv")):
    x = pd.read_csv(f)
    x["pair"] = f.split("/")[-3]
    rows.append(x)
x = pd.concat(rows)
for m, g in x.groupby("model"):
    print(f"fit {m:11s} held-out MAPE p95 min {g.mape_p95.min():.3f} max {g.mape_p95.max():.3f} "
          f"(tests {sorted(g.test.unique())}, pairs {sorted(g.pair.unique())})")

# Run-to-run: the pairs where nothing changed
r = pd.read_csv("results/split_confirmation/exploratory/run_to_run.csv")
for pair, g in r[r.differs.str.contains("pure run-to-run|nothing", case=False)].groupby("pair"):
    shift = g.delta_diff_to_all_large_points.dropna()
    print(f"run-to-run {pair:28s} flips per plan {100 * (1 - g.agreement.max()):.1f}-{100 * (1 - g.agreement.min()):.1f}% "
          f"(median {100 * (1 - g.agreement.median()):.1f}%), mean shift {shift.mean():+.2f}, mean |shift| {shift.abs().mean():.2f}")

# latsim within-group Kendall tau, median over groups (X1 frozen; X1b frozen and rev1)
for f, col in (("results/latsim/compare/X1_by_setting.csv", "latsim_frozen_tau"),
               ("results/latsim/compare/X1b_by_setting.csv", "latsim_frozen_tau"),
               ("results/latsim/compare/X1b_by_setting.csv", "latsim_rev1_tau")):
    d = pd.read_csv(f)
    d = d[d.setting != "ALL"]
    print(f"latsim median tau {f.split('/')[-1]} {col}: {st.median(d[col].astype(float)):.3f} over {len(d)} groups")

# HB4 detail (exploratory k = 3 too): UV and Shapley regret on new problems, mean over the 9 settings
h = pd.read_csv(f"{R}/B/hb/hb4.csv")
print("hb4 columns", list(h.columns))
for k, g in h.groupby("k"):
    print(f"hb4 k={k} settings {len(g)} uv regret mean {g.regret_uv.mean():.2f} zero in {(g.regret_uv == 0).sum()}; "
          f"shapley mean {g.regret_shapley.mean():.2f}")

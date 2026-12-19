#!/usr/bin/env python3
"""W5 (fairness log 178): certification sample size with the empirical Bernstein bound (Maurer & Pontil 2009, Thm 4)
instead of Hoeffding, for the 9 HS1 settings.  third_party/.venvs/main/bin/python scripts/v2/w5_bernstein.py"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import agentqo.split_confirm as SC  # noqa: E402

DELTA, TAU = 0.05, SC.TAU
OUT = ROOT / "results/v2/review"


def m_bernstein(p: float, L: float) -> int:
    """Smallest m with sqrt(2 V L / m) + 7 L / (3 (m - 1)) <= tau / 4, V = p / 4 (Z' in [0,1], Delta = 0)."""
    ok = lambda m: math.sqrt(2 * (p / 4) * L / m) + 7 * L / (3 * (m - 1)) <= TAU / 4  # noqa: E731
    lo, hi = 2, 2
    while not ok(hi):
        hi *= 2
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if ok(mid) else (mid + 1, hi)
    return lo


assert m_bernstein(0.3, 5.0) > 0
runs = pd.read_csv(ROOT / "results/split_confirmation/raw/runs.csv", keep_default_na=False)
sp = runs[(runs.arm == "AQ-split") & (runs.budget == 0.1) & (runs.ref == "large")]
rows = []
for s, g in sp.groupby("setting"):
    t = SC.load_eval(s)
    C, big = t.correct, t.plans.index("all_large")
    shortlists = [[x for x in str(v).split(";") if x] for v in g.S]
    nS = max(len(x) for x in shortlists)
    nB = t.Q - t.Q // 2
    R = SC.rounds_max(nB, int(g.budget_cells.iloc[0]), nS)
    p = np.array([np.mean(C[t.plans.index(x)] != C[big]) for sl in shortlists for x in sl])
    L = math.log(2 * max(nS, 1) * max(R, 1) / DELTA)
    L2 = math.log(4 * max(nS, 1) * max(R, 1) / DELTA)
    mh = 8 * L / TAU ** 2
    mb = {k: m_bernstein(v, L) for k, v in (("mean", p.mean()), ("min", p.min()), ("max", p.max()))}
    rows.append({"setting": s, "B": nB, "S": nS, "R": R, "entries": len(p), "p_mean": p.mean(), "p_min": p.min(),
                 "p_max": p.max(), "m_hoeffding": round(mh), "m_bern_mean_p": mb["mean"], "m_bern_min_p": mb["min"],
                 "m_bern_max_p": mb["max"], "ratio_B": mb["mean"] / nB, "ratio_hoeffding": mb["mean"] / mh,
                 "m_bern_mean_p_two_sided": m_bernstein(p.mean(), L2)})
r = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
r.to_csv(OUT / "w5_bernstein.csv", index=False)
print(r.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
print(f"W5: Hoeffding m {r.m_hoeffding.min():,}-{r.m_hoeffding.max():,}; empirical Bernstein m (mean p) "
      f"{r.m_bern_mean_p.min():,}-{r.m_bern_mean_p.max():,} ({r.ratio_B.min():,.0f}-{r.ratio_B.max():,.0f}x |B| of "
      f"{r.B.min()}-{r.B.max()}); over min/max p {r.m_bern_min_p.min():,}-{r.m_bern_max_p.max():,}; "
      f"two-sided L' (mean p) {r.m_bern_mean_p_two_sided.min():,}-{r.m_bern_mean_p_two_sided.max():,}")

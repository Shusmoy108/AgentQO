#!/usr/bin/env python3
"""LLMSelector (official, no diagnoser) by budget (fairness log 180): accuracy and extra-cost share of its recommended
plans.  third_party/.venvs/main/bin/python scripts/v2/llmselector_budget.py"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines.metrics import hv_ratio  # noqa: E402
from agentqo.baselines.tables import load  # noqa: E402

OUT = ROOT / "results/v2/review"
raw = pd.concat(pd.read_csv(f, keep_default_na=False)
                for f in sorted(glob.glob(str(ROOT / "results/v2/B/raw/llmselector_official_no_diagnoser/*.csv"))))
rows = []
for s, g in raw.groupby("setting"):
    t = load(s)
    lo, hi = t.usd[t.plans.index("all_small")], t.usd[t.plans.index("all_large")]
    for r in g.itertuples(index=False):
        idx = [t.plans.index(p) for p in str(r.plans).split(";") if p]
        assert idx, (s, r.seed, r.budget)
        rows.append({"setting": s, "seed": r.seed, "budget": float(r.budget), "n_plans": len(idx),
                     "acc": float(np.mean(t.acc[idx])), "share": float(np.mean((t.usd[idx] - lo) / (hi - lo))),
                     "all_large": t.plans.index("all_large") in idx, "hv": hv_ratio(t, idx)})
d = pd.DataFrame(rows)
assert d.groupby("budget").size().eq(17 * 20).all(), d.groupby("budget").size()
OUT.mkdir(parents=True, exist_ok=True)
d.to_csv(OUT / "llmselector_budget_rows.csv", index=False)
b = d.groupby("budget").agg(rows=("acc", "size"), mean_acc=("acc", "mean"), mean_share=("share", "mean"),
                            median_share=("share", "median"), all_large=("all_large", "mean"), plans=("n_plans", "mean"),
                            hv=("hv", "mean"))
b.to_csv(OUT / "llmselector_budget.csv")
print(b.to_string(float_format=lambda v: f"{v:.4f}"))

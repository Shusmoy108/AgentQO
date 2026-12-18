#!/usr/bin/env python3
"""N1 (cheap plan not significantly worse than the best uniform plan) and N3 (verifier headroom), fairness log 174.

    third_party/.venvs/main/bin/python scripts/v2/n1_n3.py [--tables results/v2/B/tables] [--out results/v2/n1_n3]

Node response tables only, eval split. Definitions in fairness log 174.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--tables", default="results/v2/B/tables")
ap.add_argument("--out", default="results/v2/n1_n3")
a = ap.parse_args()
files = sorted(f for f in Path(a.tables).glob("*.parquet") if not f.stem.endswith("_latency") and f.stem != "isolated_profiles")
assert len(files) == 17, [f.stem for f in files]
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)


def eval_matrix(f):
    t = pd.read_parquet(f, columns=["plan", "genome", "task_id", "split", "correct", "cost_usd"])
    t = t[t.split == "eval"]
    acc = t.pivot(index="task_id", columns="genome", values="correct").sort_index()
    assert not acc.isna().any().any(), f"{f.stem}: a plan misses an eval problem"
    usd = t.groupby("genome")["cost_usd"].mean()
    name = t.groupby("genome")["plan"].first()
    return acc, usd, name


n1 = []
for f in files:
    acc, usd, name = eval_matrix(f)
    g = list(acc.columns)
    width = len(g[0])
    uniform = [x for x in g if len(set(x)) == 1]
    best = max(uniform, key=lambda x: (acc[x].mean(), x))
    small, large = "0" * width, "1" * width
    idx = np.random.default_rng(0).integers(0, len(acc), size=(10_000, len(acc)))
    cand = [x for x in g if 1 <= sum(c != "0" for c in x) <= 3]
    ok = []
    for x in cand:
        d = (acc[x] - acc[best]).to_numpy()
        hi = np.percentile(d[idx].mean(axis=1), 97.5)
        if hi >= 0:
            ok.append(x)
    row = {"setting": f.stem, "n_problems": len(acc), "best_uniform": name[best], "best_uniform_acc": acc[best].mean(),
           "candidates": len(cand), "qualifying": len(ok)}
    if ok:
        c = min(ok, key=lambda x: (usd[x], name[x]))
        row.update(cheapest=name[c], cheapest_acc=acc[c].mean(), upgraded=sum(ch != "0" for ch in c),
                   extra_cost_share=(usd[c] - usd[small]) / (usd[large] - usd[small]))
    n1.append(row)
n1 = pd.DataFrame(n1)
n1.to_csv(out / "n1_cheap_plan.csv", index=False)
q = n1.dropna(subset=["extra_cost_share"])
print(n1.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
print(f"N1: {len(q)} of {len(n1)} settings have a qualifying plan with 1-3 upgrades; extra-cost share median "
      f"{100 * q.extra_cost_share.median():.1f}%, range {100 * q.extra_cost_share.min():.1f}-{100 * q.extra_cost_share.max():.1f}%")

n3 = []
for s, plan in [("math_q15_7", "only_verifier"), ("math_q3_14", "only_verifier"), ("math_granite", "only_verifier"),
                ("math_phi", "only_verifier"), ("complex_q15_7", "only_verifier"), ("hotpot_q15_7", "only_aggregator")]:
    acc, usd, name = eval_matrix(Path(a.tables) / f"{s}.parquet")
    up = {v: k for k, v in name.items()}[plan]
    small = "0" * len(up)
    n3.append({"setting": s, "plan": plan, "n_problems": len(acc),
               "helps": ((acc[up] == 1) & (acc[small] == 0)).mean(), "hurts": ((acc[up] == 0) & (acc[small] == 1)).mean()})
n3 = pd.DataFrame(n3)
n3.to_csv(out / "n3_headroom.csv", index=False)
print(n3.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

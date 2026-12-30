"""E4 (prereg-liu-v1, registered procedure): are cheap plans (1-3 upgraded agents) non-inferior to the best uniform plan?

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e4
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from scripts.v2.liu.common import NB, boot_mean, md_table, require_tag, run_jobs, summary, write

E, DELTAS = "E4", (0.02, 0.03, 0.05)


def select(G: np.ndarray, cA: np.ndarray, uA: np.ndarray, delta: float) -> tuple:
    """(best uniform plan on A, cheapest plan with 1-3 upgrades whose mean difference to it on A is >= -delta, or None).
    Ties: the uniform plan with fewer / smaller models; the cheaper plan's row order."""
    acc, usd = cA.mean(1), uA.mean(1)
    uni = [i for i in range(len(G)) if len(set(G[i])) == 1]
    best = min(uni, key=lambda i: (-acc[i], tuple(G[i])))
    ok = [i for i in range(len(G)) if 1 <= (G[i] > 0).sum() <= 3 and (cA[i] - cA[best]).mean() >= -delta - 1e-12]
    return best, (min(ok, key=lambda i: (usd[i], i)) if ok else None)


def test(d: np.ndarray, delta: float, n: int = NB) -> tuple:
    """(mean difference on B, one-sided 95% lower bound, passes)."""
    lo = float(np.percentile(boot_mean(d, n=n), 5))
    return float(d.mean()), lo, bool(lo > -delta)


def row(t, G, cA, uA, cB, delta) -> dict:
    best, c = select(G, cA, uA, delta)
    small, large = t.all_small, t.all_large
    usd = uA.mean(1)
    r = {"margin_points": 100 * delta, "best_uniform": t.plans[best], "chosen": t.plans[c] if c is not None else "", "nA": cA.shape[1], "nB": cB.shape[1]}
    if c is None:
        return r | {"passes": False}
    m, lo, ok = test(cB[c] - cB[best], delta)
    return r | {"upgraded": int((G[c] > 0).sum()), "extra_cost_share": (usd[c] - usd[small]) / (usd[large] - usd[small]),
                "diff_A_points": 100 * (cA[c] - cA[best]).mean(), "diff_B_points": 100 * m, "lower_bound_points": 100 * lo, "passes": ok}


def job(s: str, seed: Optional[int]) -> list:
    from agentqo.baselines import tables as T
    t = T.load(s)
    G = np.asarray(t.genomes)
    if seed is None:
        parts = (t.correct, t.cost, t.new_correct)
    else:
        p = np.random.default_rng(seed).permutation(t.Q)
        A, B = p[: t.Q // 2], p[t.Q // 2:]
        parts = (t.correct[:, A], t.cost[:, A], t.correct[:, B])
    return [{"setting": s, "split": "eval -> new" if seed is None else f"half split {seed}", **row(t, G, *parts, d)} for d in DELTAS]


def main():
    require_tag()
    from agentqo.baselines import tables as T
    jobs = [(s, None) for s in T.NEW] + [(s, seed) for s in T.SETTINGS if s not in T.NEW for seed in range(20)]
    d = pd.DataFrame([r for x, _ in run_jobs(job, jobs) for r in x])
    write(d, E, "tests.csv")
    a = d[d.split == "eval -> new"]
    h = d[d.split != "eval -> new"].groupby(["margin_points", "setting"]).agg(
        splits=("passes", "size"), share_pass=("passes", "mean"), no_plan=("chosen", lambda x: (x == "").sum()),
        most_chosen=("chosen", lambda x: x.mode().iloc[0]), extra_cost_share=("extra_cost_share", "median"),
        diff_B_points=("diff_B_points", "mean")).reset_index()
    write(h, E, "half_splits.csv")
    c = a.groupby("margin_points").agg(settings=("passes", "size"), passes=("passes", "sum"),
                                       median_extra_cost_share=("extra_cost_share", "median")).reset_index()
    p = c[c.margin_points == 3].iloc[0]
    write(c, E, "verdicts.csv")
    L = [f"**Primary (margin 3 points): {int(p.passes)} of {int(p.settings)} settings pass** the non-inferiority test on new problems.", ""]
    L += md_table(c, "results/v2/liu/E4/verdicts.csv")
    for x in (3.0, 2.0, 5.0):
        L += [f"## 9 settings with new problems, margin {x:g} points" + (" (primary)" if x == 3 else ""), ""]
        L += md_table(a[a.margin_points == x].drop(columns=["split", "margin_points"]), "results/v2/liu/E4/tests.csv")
    L += ["## The other 8 settings: share of 20 half splits that pass", ""] + md_table(h, "results/v2/liu/E4/half_splits.csv")
    L += ["## Caveats", "", "- New problems were run separately from the evaluation problems; both plans of a pair come from the same new run.",
          "- Half splits of one setting overlap, so their share is descriptive."]
    summary(E, "E4: non-inferiority of cheap plans", L)


if __name__ == "__main__":
    main()

"""E5 (prereg-liu-v1, descriptive): which agent pairs to correct.

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e5
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scripts.v2.liu.common import md_table, require_tag, run_jobs, summary, write

E, RULES, ISO = "E5", ("frozen", "random", "adjacent", "oracle"), ("hotpot_iso_q15_7", "hotpot_iso_granite")


def label(t, p) -> str:
    return " x ".join(t.agents[i] + (f"={t.tiers[k]}" if len(t.tiers) > 2 else "") for i, k in p)


def job(s: str, seed: int) -> list:
    from agentqo.baselines import metrics as M
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_variants import interactions, with_pairs
    t = T.load(s)
    I = interactions(t)
    big = max(I, key=lambda p: (abs(I[p]), tuple(-x for o in p for x in o)))
    out = []
    for f in (0.01, 0.05, 0.10):
        for rule in RULES:
            r = with_pairs(t, int(f * t.P * t.Q), seed, rule, I)
            row = {"setting": s, "seed": seed, "budget": f, "rule": rule, "evals": r["evals"],
                   "hv": M.hv_ratio(t, r["rows"]) if r["rows"] else 0.0}
            if "est" in r:
                err = 100 * np.abs(r["est"] - t.acc)[~r["setup"]]
                row |= {"pairs": ";".join(label(t, p) for p in r["pairs"]), "has_largest": big in r["pairs"],
                        "err_mean": err.mean(), "err_max": err.max()}
            out.append(row)
    return out


def table_I(s: str) -> list:
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_variants import interactions
    t = T.load(s)
    I = interactions(t)
    gain = {o: t.acc[t.row([o[1] if i == o[0] else 0 for i in range(t.n)])] - t.acc[t.all_small] for p in I for o in p}
    top = sorted(gain, key=lambda o: (-gain[o], o))[:3]
    r = sorted(I, key=lambda p: (-abs(I[p]), p))
    return [{"setting": s, "pair": label(t, p), "I_points": 100 * I[p], "rank": i + 1,
             "in_top3_by_true_gain": p[0] in top and p[1] in top} for i, p in enumerate(r)]


def main():
    require_tag()
    from agentqo.baselines.tables import SETTINGS
    res = run_jobs(job, [(s, seed) for s in SETTINGS for seed in range(20)])
    d = pd.DataFrame([r for x, _ in res for r in x])
    write(d, E, "runs.csv.gz")
    I = pd.DataFrame([r for x, _ in run_jobs(table_I, [(s,) for s in SETTINGS]) for r in x])
    write(I, E, "interactions.csv")
    fz = d[(d.rule == "frozen") & d.err_mean.notna()].assign(has_largest=lambda x: x.has_largest.astype(float))
    inc = fz.pivot_table(index="setting", columns="budget", values="has_largest").add_prefix("seeds with it, ").reset_index()
    big = I[I["rank"] == 1].merge(inc, on="setting")
    first = I[I.in_top3_by_true_gain].groupby("setting")["rank"].min().rename("best |I| rank among top-3 pairs (true gains)").reset_index()
    big = big.merge(first, on="setting", how="left").drop(columns=["rank"])
    write(big, E, "largest_interaction.csv")
    g = d.groupby(["setting", "budget", "rule"])[["err_mean", "err_max", "hv"]].mean().reset_index()
    write(g, E, "by_setting.csv")
    src = "results/v2/liu/E5/"

    def pool(x):
        p = x.groupby(["budget", "rule"])[["err_mean", "err_max", "hv"]].mean().reset_index()
        return p.rename(columns={"err_mean": "mean error on unmeasured plans (points)", "err_max": "max error (points)", "hv": "HV ratio"})
    L = ["## Pooled over the 17 settings", ""] + md_table(pool(g), src + "by_setting.csv")
    L += ["## Isolated HotpotQA only", ""] + md_table(pool(g[g.setting.isin(ISO)]), src + "by_setting.csv")
    L += ["## The largest interaction of each setting, and how often frozen AgentQO's 3 pairs include it", ""] + md_table(big, src + "largest_interaction.csv")
    L += ["## Every setting", ""] + md_table(g, src + "by_setting.csv")
    L += ["## Caveats", "", "- `oracle` chooses pairs from the exhaustive table; it is a reference, not a method.",
          "- Every rule measures at most 3 pairs under the same budget. On three-tier spaces the frozen rule can measure fewer."]
    summary(E, "E5: which pairs to correct (descriptive)", L)


if __name__ == "__main__":
    main()

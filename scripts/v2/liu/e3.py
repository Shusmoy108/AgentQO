"""E3 (prereg-liu-v1, descriptive): AgentQO with every plan enumerated instead of NSGA-II; and a logging-only rerun of frozen
AgentQO that records the distinct plans NSGA-II visits (its rows must equal the registered ones byte for byte).

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e3
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from scripts.v2.liu.common import ROOT, md_table, require_tag, run_jobs, summary, write

E, MARGIN = "E3", 0.005


def job(s: str, seed: int) -> list:
    from agentqo.baselines import metrics as M
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_method import CONFIG
    from agentqo.baselines.agentqo_variants import enum, visited
    t = T.load(s)
    raw = pd.read_csv(ROOT / f"results/v2/B/raw/agentqo/{s}.csv", dtype=str, keep_default_na=False)
    out = []
    for f in CONFIG["budgets"]:
        B = int(f * t.P * t.Q)
        c0 = time.process_time()
        r, n = visited(t, B, seed)
        c1 = time.process_time()
        e = enum(t, B, seed)
        c2 = time.process_time()
        reg = raw[(raw.seed == str(seed)) & (raw.budget == str(f))].iloc[0]
        names = lambda q: ";".join(t.plans[i] for i in q["rows"])  # noqa: E731
        same = [str(r["evals"]), repr(r["usd"]), names(r), ";".join(repr(x) for x in r["est"])] == \
            [reg.evaluations, reg.usd_spent, reg.plans, reg.est]
        out.append({"setting": s, "plans": t.P, "seed": seed, "budget": f, "identical_to_registered": same, "visited": n,
                    "hv_nsga2": M.hv_ratio(t, r["rows"]) if r["rows"] else 0.0, "hv_enum": M.hv_ratio(t, e["rows"]) if e["rows"] else 0.0,
                    "evals_nsga2": r["evals"], "evals_enum": e["evals"], "cpu_nsga2": c1 - c0, "cpu_enum": c2 - c1,
                    "plans_nsga2": names(r), "plans_enum": names(e)})
    return out


def main():
    require_tag()
    from agentqo.baselines.tables import SETTINGS
    res = run_jobs(job, [(s, seed) for s in SETTINGS for seed in range(20)])
    d = pd.DataFrame([r for x, _ in res for r in x])
    write(d, E, "runs.csv.gz")
    if not d.identical_to_registered.all():
        raise SystemExit(f"STOP: {(~d.identical_to_registered).sum()} logging-only rows differ from the registered AgentQO outputs")
    g = d.groupby(["setting", "plans", "budget"]).agg(hv_nsga2=("hv_nsga2", "mean"), hv_enum=("hv_enum", "mean"), visited_mean=("visited", "mean"),
                                                      visited_min=("visited", "min"), cpu_nsga2=("cpu_nsga2", "mean"),
                                                      cpu_enum=("cpu_enum", "mean")).reset_index()
    g["diff"] = g.hv_enum - g.hv_nsga2
    g["within_0.005"] = g["diff"].abs() <= MARGIN
    write(g, E, "by_setting.csv")
    ok = bool(g["within_0.005"].all())
    pool = g.groupby("budget").agg(hv_nsga2=("hv_nsga2", "mean"), hv_enum=("hv_enum", "mean"), min_diff=("diff", "min"), max_diff=("diff", "max"),
                                   cells_within=("within_0.005", "sum"), cells=("diff", "size")).reset_index()
    write(pool, E, "pooled.csv")
    size = g.groupby("plans").agg(visited_mean=("visited_mean", "mean"), visited_min=("visited_min", "min"), cpu_nsga2=("cpu_nsga2", "mean"),
                                  cpu_enum=("cpu_enum", "mean")).reset_index()
    write(size, E, "by_size.csv")
    L = [f"- **Decision rule: {'MET' if ok else 'NOT MET'}** ({int(g['within_0.005'].sum())} of {len(g)} (setting, budget) cells within 0.005): "
         + ("the paper replaces NSGA-II with enumeration up to 4,096 plans." if ok else "the paper keeps NSGA-II as its search."),
         f"- Logging-only rerun: {len(d)} of {len(d)} rows equal to the registered AgentQO outputs.", "",
         "## Pooled over settings", ""] + md_table(pool, "results/v2/liu/E3/pooled.csv", "{:.4f}")
    L += ["## Distinct plans visited and CPU seconds, by size of the space", ""] + md_table(size, "results/v2/liu/E3/by_size.csv", "{:.2f}")
    L += ["## Every setting", ""] + md_table(g, "results/v2/liu/E3/by_setting.csv", "{:.4f}")
    summary(E, "E3: enumeration against NSGA-II (descriptive)", L)


if __name__ == "__main__":
    main()

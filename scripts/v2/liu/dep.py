"""DEP2's rules and statistics (scripts/v2/deploy_cost_v2.py, taken by name, not copied) with another source of latency
predictions and other AgentQO variants. Used by E1 (DEP2 rescored with latsim-B) and E2 (DEP3).

Changed on purpose, nothing else: (1) predicted p95 and predicted GPU cost come from the `pred` argument for every method;
(2) AgentQO can be replaced by a variant with its own reported plans, estimates and p95 margin."""
from __future__ import annotations

import functools
import heapq
import json
import math
import multiprocessing
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Callable, Dict, List

import numpy as np
import pandas as pd

from scripts.v2.liu.common import ROOT, frozen_defs

SRC = "scripts/v2/deploy_cost_v2.py"
NAMES = ["D2", "RR", "MAT", "SETTINGS", "PLACEMENTS", "K", "RATE", "CFG", "RANDOM_Q", "COMPARATORS", "OBS", "PER_BUDGET",
         "makespan", "cells", "deploy", "rerun_rows", "_logs", "log_cells", "_alloc", "recommended", "estimates", "plan_list",
         "run_method", "boot", "compare", "key"]


def namespace() -> Dict:
    from agentqo.metrics.cost_model import gpus_for, load_prices, measured_throughput_costs
    env = dict(functools=functools, heapq=heapq, json=json, math=math, defaultdict=defaultdict, Path=Path, np=np, pd=pd,
               ROOT=ROOT, gpus_for=gpus_for, load_prices=load_prices, measured_throughput_costs=measured_throughput_costs)
    return frozen_defs(SRC, NAMES, env)


def makespan(lat: List[float], k: int) -> float:
    """deploy_cost_v2.makespan: the closed loop of sim.simulate."""
    return frozen_defs(SRC, ["makespan"], dict(heapq=heapq))["makespan"](lat, k)


def truth(ns: Dict, pred: Dict[tuple, tuple]) -> Dict:
    """TR as deploy_cost_v2 builds it, with (p95, GPU cost) predictions from `pred[(setting, plan, placement)]`."""
    cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
    TR = {}
    for s in ns["SETTINGS"]:
        tab = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet")
        nmod = tab.drop_duplicates("plan").set_index("plan").genome.map(lambda g: len(set(g)))
        acc = tab[tab.split == "eval"].groupby("plan").correct.mean()
        new = tab[tab.split == "new"].groupby("plan").correct.mean()
        summ = pd.concat([pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary])
        summ = summ[summ.k == ns["K"]]
        cost = pd.DataFrame(ns["measured_throughput_costs"](summ.to_dict("records"), ns["RATE"], "needed", nmod.to_dict())
                            ).set_index(["plan", "placement"]).gpu_usd_throughput
        p95 = summ.groupby(["plan", "placement"]).p95_s.mean()
        plans = sorted(summ.plan.unique())
        meta = json.loads((ns["MAT"] / s / "metadata.json").read_text())
        am = pd.read_csv(ns["MAT"] / s / "accuracy_matrix.csv", index_col=0)
        row = {meta["plans"][m]: i for i, m in enumerate(am.index)}
        corr = am.to_numpy(float)
        assert all(abs(corr[row[p]].mean() - acc[p]) < 1e-12 for p in plans), f"matrix and table accuracy differ: {s}"
        TR[s] = dict(plans=plans, acc=acc, new=new, nmod=nmod, p95={k: p95[k] for k in cost.index}, cost=cost.to_dict(),
                     pp95={(p, pl): pred[(s, p, pl)][0] for p in plans for pl in ns["PLACEMENTS"]},
                     pcost={(p, pl): pred[(s, p, pl)][1] for p in plans for pl in ns["PLACEMENTS"]}, row=row, corr=corr)
    return TR


_NS: Dict = {}


def _fork(ns: Dict, fn: Callable, jobs: list) -> list:
    """[fn(job)] in job order, one forked process per job; `ns` (functions made by exec, not picklable) is inherited."""
    _NS["ns"] = ns
    with ProcessPoolExecutor(min(20, len(jobs)), mp_context=multiprocessing.get_context("fork")) as ex:
        return list(ex.map(fn, jobs))


def _baseline(name: str) -> list:
    ns, dep = _NS["ns"], []
    fam, m = ns["COMPARATORS"][name]
    x = ns["rerun_rows"](fam, m)
    fn = lambda r: ns["estimates"](fam, m, r)  # noqa: E731
    if name != "SCOPE":
        return ns["run_method"]("primary", name, fam, m, x, "pred", fn)
    for e, g in x.groupby("eps"):
        dep += ns["run_method"]("primary", f"SCOPE eps{float(e):g}", fam, m, g, "pred", fn)
    return dep


def _compare(job: tuple) -> dict:
    return _NS["ns"]["compare"]("primary", *job, _NS["sub"])


def baselines(ns: Dict) -> pd.DataFrame:
    """Every comparator's deployments from its logged DEP2 evaluations, plus SCOPE at its best epsilon (after the fact)."""
    dep = [r for x in _fork(ns, _baseline, list(ns["COMPARATORS"])) for r in x]
    dep = finish(pd.DataFrame(dep))
    best = []
    for _, g in dep[dep.method.str.startswith("SCOPE eps")].groupby(["variant", "setting", "budget"]):
        sc = {m: (-h.feasible.mean(), h[h.feasible].log_cost.mean() if h.feasible.any() else 1e9, float(m[9:]))
              for m, h in g.groupby("method")}
        best.append(g[g.method == min(sc, key=sc.get)].assign(method="SCOPE best eps"))
    return pd.concat([dep] + best, ignore_index=True)


def finish(dep: pd.DataFrame) -> pd.DataFrame:
    return dep.assign(log_cost=np.log(dep.cost), ratio=dep.cost / dep.oracle)


def ours(ns: Dict, name: str, rows: pd.DataFrame, est: Callable, margin: Dict[str, float] = None) -> pd.DataFrame:
    """Deployments of an AgentQO variant. margin: setting -> q; a pair meets the ceiling only if p95 x (1 + q) does."""
    TR = ns["TR"]
    if margin:
        ns["TR"] = {s: {**t, "pp95": {k: v * (1 + margin[s]) for k, v in t["pp95"].items()}} for s, t in TR.items()}
    try:
        return finish(pd.DataFrame(ns["run_method"]("primary", name, "agentqo", "agentqo", rows, "pred", est)))
    finally:
        ns["TR"] = TR


def verdicts(ns: Dict, a: pd.DataFrame, base: pd.DataFrame, budgets=("0.1", "0.05"), sub=None) -> pd.DataFrame:
    """deploy_cost_v2.compare for one AgentQO variant against every comparator. sub: filter on (setting, seed, d, c) rows."""
    ns["dep"] = pd.concat([a.assign(method="AgentQO"), base], ignore_index=True)
    _NS["sub"] = sub
    return pd.DataFrame(_fork(ns, _compare, [(b, m) for b in budgets for m in base.method.unique()]))


def rates(dep: pd.DataFrame, TR: Dict) -> pd.DataFrame:
    """Per method and budget: feasible share, floor and ceiling misses on measured values, cost vs the oracle, fallbacks,
    and feasibility on new problems (accuracy there against all-large's there; measured p95; settings that have them)."""
    d = dep.copy()
    d["miss_floor"] = [TR[s]["acc"][p] < TR[s]["acc"]["all_large"] - dd / 100 for s, p, dd in zip(d.setting, d.plan, d.d)]
    d["miss_p95"] = [TR[s]["p95"][(p, pl)] > c * TR[s]["p95"][("all_large", "separate")]
                     for s, p, pl, c in zip(d.setting, d.plan, d.placement, d.c)]
    d["new_ok"] = [np.nan if TR[s]["new"].empty else float(TR[s]["new"][p] >= TR[s]["new"]["all_large"] - dd / 100 and not m)
                   for s, p, dd, m in zip(d.setting, d.plan, d.d, d.miss_p95)]
    d["cost_ratio_feasible"] = d.ratio.where(d.feasible)
    return d.groupby(["budget", "method"]).agg(
        deployments=("feasible", "size"), feasible=("feasible", "mean"), miss_floor=("miss_floor", "mean"),
        miss_p95=("miss_p95", "mean"), cost_over_oracle=("ratio", "mean"), cost_over_oracle_feasible=("cost_ratio_feasible", "mean"),
        fallback=("fallback", "mean"), feasible_new=("new_ok", "mean")).reset_index()


def overall(v: pd.DataFrame, budget: str = "0.1") -> tuple:
    """(comparators the test holds against, comparators) over the 9 registered ones; after-the-fact picks are left out."""
    x = v[(v.budget == budget) & ~v.comparator.str.contains("best")]
    return int(x.DEP2.sum()), len(x)

"""R2 (prereg-liu2-v1): AQ-R, confirmed and cautious deployment. DEP4. Needs R1's pairs.csv.gz and round 1's E2 runs.

    third_party/.venvs/main/bin/python -m scripts.v2.liu2.r2
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scripts.v2.liu import dep as D
from scripts.v2.liu.e1 import verdict_table
from scripts.v2.liu.e2 import BUDGETS, SEEDS, arrays, estimators
from scripts.v2.liu2.common import md_table, read, read1, require_tag, run_jobs, summary, write

E = "R2"
#        variant of the search -> (latency predictor, reserve share)
SEARCH = {"AQ-R": ("latsim_C", .25), "no reserve": ("latsim_C", 0.), "latsim-B": ("latsim_B", .25)}
PRIMARY = "AQ-R"
_CTX = {}


def predictions(m: pd.DataFrame, ns: dict, name: str) -> dict:
    """(setting, plan, placement) -> (p95, GPU cost). The factor is on p95; the cost uses latsim-B's simulated makespan."""
    from scripts.v2.liu.e1 import pred_for_dep
    return pred_for_dep(m.assign(latsim_C_makespan=m.latsim_B_makespan), ns, name)


def ctx():
    if not _CTX:
        m = read("R1", "pairs.csv.gz")
        ns = D.namespace()
        _CTX.update(ns=ns, m=m, TR={n: D.truth(ns, predictions(m, ns, n)) for n in ("latsim_C", "latsim_B")})
        ns["TR"] = _CTX["TR"]["latsim_C"]
    return _CTX["ns"], _CTX["m"], _CTX["TR"]


def margins(m: pd.DataFrame, settings, name: str) -> dict:
    """q per setting: 90th percentile of measured / predicted - 1 over the K = 16 pairs of every OTHER setting."""
    x = m[m.test == "X1"]
    err = x.meas_p95 / x[f"{name}_p95"] - 1
    return {s: float(np.quantile(err[x.setting != s], .9)) for s in settings}


def job(s: str, seed: int) -> list:
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_confirm import aq_r
    ns, _, TR = ctx()
    t, pls, out = T.load(s), ns["PLACEMENTS"], []
    for b in BUDGETS:
        for name, (pred, reserve) in SEARCH.items():
            a = arrays(t, TR[pred][s], pls)
            r = aq_r(t, int(float(b) * t.P * t.Q), seed, a["pcost"], a["pp95"], reserve)
            v = lambda k: ";".join(repr(float(r[k][p])) for p in r["plans"])  # noqa: E731
            out.append({"method": name, "setting": s, "seed": seed, "budget": b, "eps": "", "evaluations": r["evals"],
                        "budget_cells": int(float(b) * t.P * t.Q), "pairs": ";".join(f"{t.plans[p]}@{pls[k]}" for p, k in r["pairs"]),
                        "plans": ";".join(t.plans[p] for p in r["plans"]), "x": v("x"), "n": v("n"), "mu": v("mu"), "m": r["m"],
                        "m_with_setup": r["m_with_setup"], "m_plans": r["m_plans"], **{f"evals_{k}": n for k, n in r["steps"].items()}})
    return out


def eb(r) -> dict:
    from agentqo.baselines.agentqo_confirm import eb_lower
    f = lambda c: [float(v) for v in str(c).split(";") if v]  # noqa: E731
    return {p: float(eb_lower(x, n, mu, float(r.m))) for p, x, n, mu in zip(r.plans.split(";"), f(r.x), f(r.n), f(r.mu)) if p}


def wald(r) -> dict:
    """AQ-U's bound on the same evaluations."""
    from agentqo.baselines.agentqo_latency import lcb
    f = lambda c: [float(v) for v in str(c).split(";") if v]  # noqa: E731
    return {p: lcb(x / n, int(n)) for p, x, n in zip(r.plans.split(";"), f(r.x), f(r.n)) if p}


def variants(ns, TR, runs: pd.DataFrame, q: dict) -> dict:
    """Name -> deployments. Placement and cost use latsim-C, except in the variant that removes latsim-C."""
    old = read1("E2", "runs.csv")
    old = old[old.method == "AQ-L"].assign(budget=lambda x: x.budget.astype(str), eps="")
    of = lambda n: runs[runs.method == n]  # noqa: E731
    est = estimators()
    out = {"AQ-R": D.ours(ns, "AQ-R", of("AQ-R"), eb, q["latsim_C"]),
           "AQ-R without reserve": D.ours(ns, "AQ-R without reserve", of("no reserve"), eb, q["latsim_C"]),
           "AQ-R without empirical Bayes": D.ours(ns, "AQ-R without empirical Bayes", of("AQ-R"), wald, q["latsim_C"])}
    ns["TR"] = TR["latsim_B"]
    try:
        out["AQ-R with latsim-B"] = D.ours(ns, "AQ-R with latsim-B", of("latsim-B"), eb, q["latsim_B"])
    finally:
        ns["TR"] = TR["latsim_C"]
    out["AQ-U"] = D.ours(ns, "AQ-U", old, est["AQ-U"], q["latsim_C"])
    out["AQ-L-LCB"] = D.ours(ns, "AQ-L-LCB", old, est["AQ-L-LCB"])
    out["AQ-L"] = D.ours(ns, "AQ-L", old, est["AQ-L"])
    out["AQ"] = D.ours(ns, "AQ", ns["rerun_rows"]("agentqo", "agentqo"), lambda r: ns["estimates"]("agentqo", "agentqo", r))
    return out


def main():
    require_tag()
    ns, m, TR = ctx()
    S = list(ns["SETTINGS"])
    q = {n: margins(m, S, n) for n in ("latsim_C", "latsim_B")}
    write(pd.DataFrame([{"setting": s, "q_latsim_C": q["latsim_C"][s], "q_latsim_B": q["latsim_B"][s]} for s in S]), E, "q_per_setting.csv")
    runs = pd.DataFrame([r | {"cpu_seconds_job": c} for x, c in run_jobs(job, [(s, k) for s in S for k in SEEDS]) for r in x])
    write(runs, E, "runs.csv")
    base = D.baselines(ns)
    a = variants(ns, TR, runs, q)
    v = pd.concat([D.verdicts(ns, x, base).assign(ours=n) for n, x in a.items()], ignore_index=True)
    write(v, E, "dep4_tests.csv")
    lv = pd.concat([D.verdicts(ns, a[PRIMARY], base, ("0.1",), lambda j, s=s: j.index.get_level_values("setting") != s).assign(left_out=s)
                    for s in S], ignore_index=True)
    write(lv, E, "dep4_leave_one_out.csv")
    dep = pd.concat([*a.values(), base], ignore_index=True)
    write(dep, E, "deployments.csv.gz")
    rt = D.rates(dep, ns["TR"])
    write(rt, E, "deployment_rates.csv")
    rs = pd.concat([D.rates(g, ns["TR"]).assign(setting=s) for s, g in dep.groupby("setting")], ignore_index=True)
    write(rs, E, "deployment_rates_by_setting.csv")
    steps = runs.groupby(["method", "budget", "setting"])[["budget_cells", "evaluations", "evals_setup", "evals_representatives", "evals_checking",
                                                           "evals_reserve", "evals_unused_checking", "evals_unused_reserve"]].mean().reset_index()
    write(steps, E, "steps.csv")
    fm = runs[runs.method == PRIMARY].groupby(["budget", "setting"]).agg(
        plans_in_fit=("m_plans", "mean"), m_p10=("m", lambda x: x.quantile(.1)), m_median=("m", "median"), m_p90=("m", lambda x: x.quantile(.9)),
        at_2=("m", lambda x: (x == 2).mean()), at_200=("m", lambda x: (x == 200).mean()),
        median_if_setup_plans_counted=("m_with_setup", "median")).reset_index()
    write(fm, E, "fitted_m.csv")
    n, of = D.overall(v[v.ours == PRIMARY])
    write(pd.DataFrame([{"test": "DEP4", "holds": n == of, "holds_against": n, "of": of}]), E, "verdicts.csv")
    src = "results/v2/liu2/R2/"
    L = ["## Registered verdict", "", f"- **DEP4** (AQ-R, 10%): holds against **{n} of {of}** comparators"
         + (": overall claim allowed." if n == of else "; no overall claim."), "", "## AQ-R against every comparator, 10%", ""]
    for b in BUDGETS:
        L += ([] if b == "0.1" else ["### 5% (reported)", ""]) + md_table(verdict_table(v[v.ours == PRIMARY], b), src + "dep4_tests.csv")
    k = pd.DataFrame([{"variant": x, **{f"holds against (of 9), {float(b):.0%}": D.overall(v[v.ours == x], b)[0] for b in BUDGETS}} for x in a])
    L += ["## Every AgentQO variant, all placed with latsim-C except where named", ""] + md_table(k, src + "dep4_tests.csv")
    for x in a:
        if x != PRIMARY:
            L += [f"### {x}, 10%", ""] + md_table(verdict_table(v[v.ours == x], "0.1"), src + "dep4_tests.csv")
    L += ["## Deployments: feasibility, misses on measured values, cost", ""] + md_table(rt, src + "deployment_rates.csv")
    w = pd.DataFrame([{"left out": s, "AQ-R holds against (of 9)": D.overall(g)[0]} for s, g in lv.groupby("left_out")])
    L += ["## DEP4 with one setting left out", ""] + md_table(w, src + "dep4_leave_one_out.csv")
    L += ["## AQ-R by setting, 10%", ""] + md_table(rs[(rs.method == PRIMARY) & (rs.budget == "0.1")], src + "deployment_rates_by_setting.csv")
    L += ["## Fitted prior strength m", ""] + md_table(fm, src + "fitted_m.csv", "{:.2f}")
    L += ["## Evaluations per step (mean over seeds)", ""] + md_table(steps, src + "steps.csv", "{:.1f}")
    L += ["## Latency margin q", ""] + md_table(pd.DataFrame([{"setting": s, "latsim-C": q["latsim_C"][s], "latsim-B": q["latsim_B"][s]} for s in S]),
                                                src + "q_per_setting.csv", "{:.4f}")
    L += ["## Caveats", "", "- The reserve is spent on returned plans only; checking budget that AQ-L leaves unused stays unused.",
          "- latsim's probes on the 64 timed problems are a profiling cost on top of the budget (round 1, E1/profiling_cost.csv)."]
    summary(E, "R2: AQ-R, confirmed and cautious deployment", L)


if __name__ == "__main__":
    main()

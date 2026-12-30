"""E2 (prereg-liu-v1): AQ-L, AQ-L-LCB, AQ-U; L3 (coverage) and DEP3 (deployment). Needs E1's pairs.csv.gz.

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e2
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scripts.v2.liu import dep as D
from scripts.v2.liu.common import ROOT, boot_mean, md_table, read, require_tag, run_jobs, summary, write
from scripts.v2.liu.e1 import pred_for_dep, verdict_table

E, BUDGETS, SEEDS = "E2", ("0.1", "0.05"), range(20)
_CTX = {}


def margins(m: pd.DataFrame, settings) -> pd.DataFrame:
    """q per setting: 90th percentile of measured / latsim-B - 1 over the K = 16 pairs of every OTHER setting."""
    x = m[m.test == "X1"]
    err = x.meas_p95 / x.latsim_B_p95 - 1
    return pd.DataFrame([{"setting": s, "q": float(np.quantile(err[x.setting != s], .9)), "pairs": int((x.setting != s).sum())}
                         for s in settings])


def ctx():
    """(DEP namespace with latsim-B predictions, E1's pairs); built once per process."""
    if not _CTX:
        m = read("E1", "pairs.csv.gz")
        ns = D.namespace()
        ns["TR"] = D.truth(ns, pred_for_dep(m, ns))
        _CTX.update(ns=ns, m=m)
    return _CTX["ns"], _CTX["m"]


def arrays(t, tr: dict, pls) -> dict:
    """(P, placements) arrays in the table's row order: predicted and measured cost and p95."""
    return {k: np.array([[tr[k][(p, pl)] for pl in pls] for p in t.plans]) for k in ("pp95", "pcost", "p95", "cost")}


def hv3_of(t, a: dict, pairs, full=None) -> float:
    """Three-objective hypervolume on true accuracy, measured GPU cost and measured p95; reference 1.1 x the largest."""
    from agentqo.baselines.metrics import REF
    from agentqo.search.ground_truth import hv3
    r, k = np.array([p for p, _ in pairs], int), np.array([q for _, q in pairs], int)
    return hv3(t.acc[r], a["cost"][r, k], a["p95"][r, k], REF * a["cost"].max(), REF * a["p95"].max())


def job(s: str, seed: int) -> list:
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_latency import aq_l, joint_placement
    from agentqo.search.ground_truth import pareto_mask
    ns, _ = ctx()
    t, pls = T.load(s), ns["PLACEMENTS"]
    a = arrays(t, ns["TR"][s], pls)
    every = [(r, k) for r in range(t.P) for k in range(len(pls))]
    full = hv3_of(t, a, every)
    on = pareto_mask(np.c_[-np.repeat(t.acc, len(pls)), a["cost"].ravel(), a["p95"].ravel()])
    true_front = {p for p, k in zip(every, on) if k}
    reg = pd.read_csv(ROOT / f"results/v2/B/raw/agentqo/{s}.csv", keep_default_na=False)
    out = []
    for b in BUDGETS:
        r = aq_l(t, int(float(b) * t.P * t.Q), seed, a["pcost"], a["pp95"])
        x = reg[(reg.seed.astype(str) == str(seed)) & (reg.budget.astype(str) == b)].iloc[0]
        rows = [t.plans.index(p) for p in x.plans.split(";") if p]
        aq = joint_placement([float(v) for v in x.est.split(";") if v], rows, a["pcost"], a["pp95"])
        for name, pr, est, n, ev, st in (("AQ-L", r["pairs"], r["est"], r["n"], r["evals"], r["steps"]),
                                         ("AQ", aq, [], [], int(x.evaluations), {})):
            out.append({"method": name, "setting": s, "seed": seed, "budget": b, "evaluations": ev,
                        "pairs": ";".join(f"{t.plans[p]}@{pls[k]}" for p, k in pr),
                        "plans": ";".join(dict.fromkeys(t.plans[p] for p, _ in pr)),
                        "est": ";".join(repr(e) for e in {t.plans[p]: e for (p, _), e in zip(pr, est)}.values()),
                        "n": ";".join(str(e) for e in {t.plans[p]: e for (p, _), e in zip(pr, n)}.values()),
                        "hv3_ratio": hv3_of(t, a, pr) / full, "front_recovered": len(true_front & set(pr)) / len(true_front),
                        **{f"evals_{k}": st.get(k, "") for k in ("setup", "representatives", "checking")},
                        "candidates": st.get("candidates", ""), "dropped": st.get("dropped", ""), "eps": ""})
    return out


def l3(runs: pd.DataFrame, budget: str, settings=None) -> dict:
    x = runs[runs.budget == budget]
    if settings is not None:
        x = x[x.setting.isin(settings)]
    p = x.pivot(index=["setting", "seed"], columns="method", values="hv3_ratio")
    d = (p["AQ-L"] - p["AQ"]).to_numpy()
    b = boot_mean(d)
    from agentqo.baselines.metrics import bootstrap
    two = bootstrap((p["AQ-L"] - p["AQ"]).unstack("seed").to_numpy())
    return {"budget": budget, "clusters": len(d), "AQ-L": p["AQ-L"].mean(), "AQ": p["AQ"].mean(), "diff": d.mean(),
            "lo": np.percentile(b, 2.5), "hi": np.percentile(b, 97.5), "lo_settings_then_seeds": two[0], "hi_settings_then_seeds": two[1]}


def estimators() -> dict:
    """AgentQO variant -> estimate of each reported plan that the floor is compared with."""
    from agentqo.baselines.agentqo_latency import lcb
    raw = lambda r: dict(zip(r.plans.split(";"), (float(v) for v in str(r.est).split(";")))) if r.plans else {}  # noqa: E731
    low = lambda r: {p: lcb(e, int(n)) for (p, e), n in zip(raw(r).items(), str(r.n).split(";"))}  # noqa: E731
    return {"AQ-L": raw, "AQ-L-LCB": low, "AQ-U": low}


def main():
    require_tag()
    ns, m = ctx()
    S = list(ns["SETTINGS"])
    q = margins(m, S)
    write(q, E, "q_per_setting.csv")
    res = run_jobs(job, [(s, seed) for s in S for seed in SEEDS])
    runs = pd.DataFrame([r | {"cpu_seconds_job": c} for x, c in res for r in x])
    write(runs, E, "runs.csv")
    cov = pd.DataFrame([l3(runs, b) for b in BUDGETS])
    write(cov, E, "l3.csv")
    loo = pd.DataFrame([{"left_out": s, **l3(runs, "0.1", [x for x in S if x != s])} for s in S])
    write(loo, E, "l3_leave_one_out.csv")
    per = runs.groupby(["budget", "setting", "method"]).agg(hv3_ratio=("hv3_ratio", "mean"), front_recovered=("front_recovered", "mean"),
                                                            evaluations=("evaluations", "mean")).reset_index()
    write(per, E, "coverage_by_setting.csv")
    al = runs[runs.method == "AQ-L"].copy()
    steps = al.assign(**{c: pd.to_numeric(al[c]) for c in al if c.startswith("evals_") or c in ("candidates", "dropped")}).groupby(
        ["budget", "setting"])[["evaluations", "evals_setup", "evals_representatives", "evals_checking", "candidates", "dropped"]].mean().reset_index()
    write(steps, E, "steps.csv")
    # deployment
    base = D.baselines(ns)
    reg = ns["rerun_rows"]("agentqo", "agentqo")
    a = {"AQ": D.ours(ns, "AQ", reg, lambda r: ns["estimates"]("agentqo", "agentqo", r))}
    for name, fn in estimators().items():
        a[name] = D.ours(ns, name, al, fn, dict(zip(q.setting, q.q)) if name == "AQ-U" else None)
    v = pd.concat([D.verdicts(ns, x, base).assign(ours=n) for n, x in a.items()], ignore_index=True)
    write(v, E, "dep3_tests.csv")
    lv = pd.concat([D.verdicts(ns, a["AQ-U"], base, ("0.1",), lambda j, s=s: j.index.get_level_values("setting") != s).assign(left_out=s)
                    for s in S], ignore_index=True)
    write(lv, E, "dep3_leave_one_out.csv")
    dep = pd.concat([*a.values(), base], ignore_index=True)
    write(dep, E, "deployments.csv.gz")
    rt = D.rates(dep, ns["TR"])
    write(rt, E, "deployment_rates.csv")
    rs = pd.concat([D.rates(g, ns["TR"]).assign(setting=s) for s, g in dep.groupby("setting")], ignore_index=True)
    write(rs, E, "deployment_rates_by_setting.csv")
    n, of = D.overall(v[v.ours == "AQ-U"])
    c = cov[cov.budget == "0.1"].iloc[0]
    holds3 = bool(c.lo > 0)
    write(pd.DataFrame([{"test": "L3", "holds": holds3, "value": c["diff"], "lo": c.lo, "hi": c.hi},
                        {"test": "DEP3", "holds": n == of, "value": n, "lo": of, "hi": np.nan}]), E, "verdicts.csv")
    src = "results/v2/liu/E2/"
    L = ["## Registered verdicts", "",
         f"- **L3 {'HOLDS' if holds3 else 'FAILS'}**: AQ-L minus AgentQO in three-objective hypervolume ratio at 10%: {c['diff']:+.4f} "
         f"[{c.lo:+.4f}, {c.hi:+.4f}] ({c['AQ-L']:.4f} against {c['AQ']:.4f}; 120 (setting, seed) clusters; rule: lower end above 0).",
         f"- **DEP3** (AQ-U, 10%): holds against **{n} of {of}** comparators" + (": overall claim allowed." if n == of else "; no overall claim."), "",
         "## DEP3, AQ-U against every comparator, 10%", ""]
    for b in BUDGETS:
        L += ([] if b == "0.1" else ["### 5% (reported)", ""]) + md_table(verdict_table(v[v.ours == "AQ-U"], b), src + "dep3_tests.csv")
    k = pd.DataFrame([{"variant": x, "budget": b, "holds against (of 9)": D.overall(v[v.ours == x], b)[0]} for x in a for b in BUDGETS])
    L += ["## Every AgentQO variant", ""] + md_table(k, src + "dep3_tests.csv")
    for x in ("AQ", "AQ-L", "AQ-L-LCB"):
        L += [f"### {x}, 10%", ""] + md_table(verdict_table(v[v.ours == x], "0.1"), src + "dep3_tests.csv")
    L += ["## Deployments: feasibility and misses on measured values", ""] + md_table(rt, src + "deployment_rates.csv")
    L += ["## Coverage", ""] + md_table(cov, src + "l3.csv", "{:.4f}") + md_table(per, src + "coverage_by_setting.csv")
    L += ["### L3 with one setting left out", ""] + md_table(loo, src + "l3_leave_one_out.csv", "{:.4f}")
    w = pd.DataFrame([{"left out": s, "AQ-U holds against (of 9)": D.overall(g)[0]} for s, g in lv.groupby("left_out")])
    L += ["### DEP3 with one setting left out", ""] + md_table(w, src + "dep3_leave_one_out.csv")
    L += ["## Evaluations per step, AQ-L (mean over seeds)", ""] + md_table(steps, src + "steps.csv", "{:.1f}")
    L += ["## Cautious latency margin q", ""] + md_table(q, src + "q_per_setting.csv", "{:.4f}")
    L += ["## Caveats", "", "- latsim-B's probes on the 64 timed problems are a profiling cost on top of the evaluation budget (E1/profiling_cost.csv).",
          "- AQ-L stops when its candidate list is checked, so it can leave budget unused."]
    summary(E, "E2: latency-aware retention and cautious deployment", L)


if __name__ == "__main__":
    main()

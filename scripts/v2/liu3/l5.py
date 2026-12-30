"""L5 (prereg-liu-L5-v1): AQ-L against every comparator on three-objective hypervolume. Evaluation only; needs logged.py run.

    third_party/.venvs/main/bin/python -m scripts.v2.liu3.l5
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import scripts.v2.liu.common as C
from agentqo.baselines.agentqo_latency import joint_placement, patched
from scripts.v2.liu import dep as D
from scripts.v2.liu import e2
from scripts.v2.liu.common import ROOT, boot_mean, md_table

TAG, OUT, E = "prereg-liu-L5-v1", ROOT / "results/v2/liu3", "L5"
BUDGETS, SEEDS = e2.BUDGETS, 20
EXTRA = {"EGE-SR 3obj": "ege_sr_3d", "EGE-SH 3obj": "ege_sh_3d", "CoPSI": "copsi"}
REF = "AgentQO (frozen)"                                   # reference only: L3's comparison, already known
_check = C.require_tag


def require_tag(tag: str = TAG) -> str:
    return _check(TAG)


def here(fn, *a):
    with patched(C, TAG=TAG, OUT=OUT, require_tag=require_tag):
        return fn(*a)


def first_cells(cells: list, n: int, acc_of) -> dict:
    """Plan -> mean correctness over the first n logged evaluations (DEP2's estimate)."""
    if len(cells) < n:
        raise RuntimeError(f"log has {len(cells)} cells, the row says {n}")
    by: dict = {}
    for p, c in cells[:n]:
        by.setdefault(p, []).append(acc_of(p, c))
    return {p: float(np.mean(v)) for p, v in by.items()}


def score(t, a: dict, est: dict, full: float, front: set) -> dict:
    """Joint selection on the estimates and predictions, then measured hypervolume. `unpruned` keeps every pair."""
    rows = [t.plans.index(p) for p in est]
    pr = joint_placement(list(est.values()), rows, a["pcost"], a["pp95"])
    every = [(r, k) for r in rows for k in range(a["p95"].shape[1])]
    return {"pairs": len(pr), "hv3_ratio": e2.hv3_of(t, a, pr) / full if pr else 0.0,
            "front_recovered": len(front & set(pr)) / len(front), "hv3_unpruned": e2.hv3_of(t, a, every) / full if every else 0.0}


def setting(s: str):
    from agentqo.baselines import tables as T
    from agentqo.search.ground_truth import pareto_mask
    ns, _ = e2.ctx()
    t, L = T.load(s), len(ns["PLACEMENTS"])
    a = e2.arrays(t, ns["TR"][s], ns["PLACEMENTS"])
    every = [(r, k) for r in range(t.P) for k in range(L)]
    on = pareto_mask(np.c_[-np.repeat(t.acc, L), a["cost"].ravel(), a["p95"].ravel()])
    return t, a, e2.hv3_of(t, a, every), {p for p, k in zip(every, on) if k}


def rows_of(name: str) -> list:
    """Every (setting, seed, budget) of one comparator family, scored. Runs in a forked process."""
    ns, _ = e2.ctx()
    out, sets = [], {s: setting(s) for s in ns["SETTINGS"]}

    def add(label, s, seed, b, plans, est, n):
        t, a, full, front = sets[s]
        out.append({"method": label, "setting": s, "seed": int(seed), "budget": b, "evaluations": int(n), "returned": len(plans),
                    "with_estimate": len(est), "plans": ";".join(est), **score(t, a, est, full, front)})
    if name in EXTRA:
        chk = pd.read_csv(OUT / "logs/check.csv")
        assert len(chk) == 360 and chk.identical.all() and chk.log_ok.all(), "logged reruns are not all identical to the registered runs"
        for s in ns["SETTINGS"]:
            tr = ns["TR"][s]
            for seed in range(SEEDS):
                f = OUT / f"logs/{EXTRA[name]}/{s}/s{seed}.csv"
                log = pd.read_csv(f.with_suffix(".evals.csv.gz"))
                cells = {k: list(zip(g.plan, g.col)) for k, g in log.groupby("run", sort=False)}
                x = pd.read_csv(f, keep_default_na=False).assign(budget=lambda d: d.budget.astype(str))
                for r in x[x.budget.isin(BUDGETS)].itertuples(index=False):
                    e = first_cells(cells.get(f"s{seed}_b{r.budget}", []), int(r.evaluations), lambda p, c: tr["corr"][tr["row"][p], c])
                    plans = ns["plan_list"](r.plans)
                    add(name, s, seed, r.budget, plans, {p: e[p] for p in plans if p in e}, r.evaluations)
        return out
    fam, m = ("agentqo", "agentqo") if name == REF else ns["COMPARATORS"][name]
    for r in ns["rerun_rows"](fam, m).itertuples(index=False):
        label = f"SCOPE eps{float(r.eps):g}" if name == "SCOPE" else name
        add(label, r.setting, r.seed, r.budget, ns["recommended"](fam, m, r), ns["estimates"](fam, m, r), r.evaluations)
    return out


def verdict(runs: pd.DataFrame, b: str, m: str, col: str = "hv3_ratio", drop: str = None) -> dict:
    """AQ-L minus m, paired over (setting, seed); 95% bootstrap over those clusters, L3's procedure."""
    from agentqo.baselines.metrics import bootstrap
    x = runs[(runs.budget == b) & (runs.setting != drop)]
    p = x[x.method.isin(["AQ-L", m])].assign(v=lambda d: np.where(d.method == "AQ-L", d.hv3_ratio, d[col])).pivot(
        index=["setting", "seed"], columns="method", values="v")
    assert not p.isna().any().any() and len(p) == SEEDS * x.setting.nunique(), (b, m, len(p))
    d = p["AQ-L"] - p[m]
    q = np.percentile(boot_mean(d.to_numpy()), [2.5, 97.5])
    two = bootstrap(d.unstack("seed").to_numpy())
    return {"budget": b, "comparator": m, "clusters": len(d), "AQ-L": p["AQ-L"].mean(), "B": p[m].mean(), "diff": d.mean(), "lo": q[0], "hi": q[1],
            "holds": bool(q[0] > 0), "wins": int((d > 1e-12).sum()), "losses": int((d < -1e-12).sum()), "lo_settings_then_seeds": two[0],
            "hi_settings_then_seeds": two[1]}


def shown(v: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([{"comparator": r.comparator, "AQ-L": r[4], "comparator's value": r.B, "difference [95%]": f"{r.diff:+.4f} [{r.lo:+.4f}, {r.hi:+.4f}]",
                          "L5": "HOLDS" if r.holds else "fails", "wins / losses": f"{r.wins} / {r.losses}",
                          "settings also resampled": f"[{r.lo_settings_then_seeds:+.4f}, {r.hi_settings_then_seeds:+.4f}]"}
                         for r in v.itertuples()])


def main():
    require_tag()
    ns, _ = e2.ctx()
    names = [*ns["COMPARATORS"], *EXTRA, REF]
    runs = pd.DataFrame([r for x in D._fork(ns, rows_of, names) for r in x])
    al = C.read("E2", "runs.csv").assign(budget=lambda d: d.budget.astype(str))
    al = al[al.method == "AQ-L"]
    sets, mine = {s: setting(s) for s in ns["SETTINGS"]}, []
    for r in al.itertuples(index=False):                          # AQ-L's returned pairs, scored again from the file
        t, a, full, front = sets[r.setting]
        pr = [(t.plans.index(p), list(ns["PLACEMENTS"]).index(k)) for p, k in (q.split("@") for q in r.pairs.split(";"))]
        h = e2.hv3_of(t, a, pr) / full
        assert abs(h - r.hv3_ratio) < 1e-12
        mine.append({"method": "AQ-L", "setting": r.setting, "seed": r.seed, "budget": r.budget, "evaluations": r.evaluations, "pairs": len(pr),
                     "returned": len(r.plans.split(";")), "with_estimate": len(r.plans.split(";")), "plans": r.plans, "hv3_ratio": h,
                     "front_recovered": len(front & set(pr)) / len(front)})
    runs = pd.concat([pd.DataFrame(mine), runs], ignore_index=True)
    here(C.write, runs, E, "runs.csv")
    comp = [m for m in runs.method.unique() if m not in ("AQ-L", REF)]
    assert len(comp) == 12, comp
    v = pd.DataFrame([verdict(runs, b, m) for b in BUDGETS for m in comp])
    ref = pd.DataFrame([verdict(runs, b, REF) for b in BUDGETS])
    old = C.read("E2", "l3.csv")
    assert np.allclose(ref[["diff", "lo", "hi"]], old[["diff", "lo", "hi"]], atol=1e-12, rtol=0), "L3 is not reproduced"
    here(C.write, pd.concat([v, ref]), E, "tests.csv")
    un = pd.DataFrame([verdict(runs, b, m, "hv3_unpruned") for b in BUDGETS for m in comp])
    here(C.write, un, E, "tests_unpruned.csv")
    loo = pd.DataFrame([{"left_out": s, **verdict(runs, "0.1", m, drop=s)} for s in ns["SETTINGS"] for m in comp])
    here(C.write, loo, E, "leave_one_out.csv")
    per = runs.groupby(["budget", "method", "setting"]).agg(hv3_ratio=("hv3_ratio", "mean"), front_recovered=("front_recovered", "mean"),
                                                            evaluations=("evaluations", "mean"), pairs=("pairs", "mean")).reset_index()
    here(C.write, per, E, "by_setting.csv")
    use = runs.groupby(["budget", "method"]).agg(hv3_ratio=("hv3_ratio", "mean"), front_recovered=("front_recovered", "mean"), evaluations=("evaluations", "mean"),
                                                 returned=("returned", "mean"), with_estimate=("with_estimate", "mean"), pairs=("pairs", "mean"),
                                                 empty=("pairs", lambda x: int((x == 0).sum()))).reset_index()
    here(C.write, use, E, "coverage.csv")
    p = v[v.budget == "0.1"]
    n = int(p.holds.sum())
    src = "results/v2/liu3/L5/"
    L = ["## Registered verdicts, 10%", "", f"**L5 holds against {n} of {len(p)} comparators" + (": overall claim allowed.**" if n == len(p) else "; no overall claim.**"), ""]
    L += md_table(shown(p), src + "tests.csv", "{:.4f}") + ["## 5% (reported)", ""] + md_table(shown(v[v.budget == "0.05"]), src + "tests.csv", "{:.4f}")
    order = ["AQ-L", REF, *comp]
    for b in BUDGETS:
        w = per[per.budget == b].pivot(index="method", columns="setting", values="hv3_ratio").loc[order].reset_index()
        L += [f"## By setting, hypervolume ratio, {float(b):.0%}", ""] + md_table(w, src + "by_setting.csv")
    w = loo.pivot(index="comparator", columns="left_out", values="holds").loc[comp].replace({True: "holds", False: "fails"}).reset_index()
    L += ["## Leave one setting out, 10%", ""] + md_table(w, src + "leave_one_out.csv")
    L += ["## Front pairs recovered and evaluations used (means)", ""] + md_table(use, src + "coverage.csv")
    L += ["## Every comparator pair kept (no pruning), 10%", ""] + md_table(shown(un[un.budget == "0.1"]), src + "tests_unpruned.csv", "{:.4f}")
    here(C.summary, E, "L5: AQ-L against the baselines on three-objective hypervolume", L)


if __name__ == "__main__":
    main()

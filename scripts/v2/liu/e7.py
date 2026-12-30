"""E7 (prereg-liu-v1, descriptive): tolerance sweep of the safe mode and of good-enough checking; X4 repeat noise in points.

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e7
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scripts.v2.liu.common import ROOT, V2, md_table, require_tag, run_jobs, summary, write

E = "E7"
TAUS = (0.005, 0.01, 0.0134, 0.02, 0.03, 0.05)
SAFE = ["math_q15_7", "math_phi", "math_granite", "math_tiers", "complex_q15_7", "math500_q15_7", "code_c15_7", "hotpot_q15_7", "hotpot_iso_q15_7"]
LEVELS = (0.01, 0.05, 0.10, 0.30)


def reason(r: dict, tau: float) -> str:
    """Why a run returned all-large."""
    if r["pick"] != r["ref"]:
        return ""
    if r["arm"] == "AQ-full":
        return "no front plan within tau"
    return {"S empty": "shortlist empty", "R = 0": "no round affordable", "all dropped": "all dropped"}.get(r["stop"], "none within tau")


def safe(tau: float, s: str, seed: int) -> list:
    import agentqo.split_confirm as SC
    import agentqo.split_confirm_score as SS
    from agentqo.baselines.agentqo_variants import tolerance
    t = SC.load_eval(s)
    with tolerance(tau):
        sel = [(f, r) for f in LEVELS for r in (SC.aq_full(t, f, seed), SC.aq_split(t, f, seed))]
    new = SS.load_new(s, t.plans)                                      # scoring only after every pick is fixed
    out = []
    for f, r in sel:
        row = {"tau_points": 100 * tau, "setting": s, "seed": seed, "budget": f, "arm": r["arm"], "na": r["na"]}
        if not r["na"]:
            a, b = (SS.score(new, r["pick"], r["ref"], t.all_small, x) for x in (tau, 0.0134))
            row |= {"pick": t.plans[r["pick"]], "stop": r.get("stop", ""), "fallback": reason(r, tau), "evals": r["cells_A"] + r["cells_B"],
                    "budget_cells": r["budget"], "failure_own_tau": a["failure"], "failure_1.34": b["failure"], "extra_cost_share": a["extra_cost_share"],
                    "gap_points": 100 * a["gap_to_ref"]}
        out.append(row)
    return out


def plain(tau: float, s: str, seed: int) -> list:
    from agentqo.baselines import metrics as M
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_method import agentqo
    from agentqo.baselines.agentqo_variants import tolerance
    t = T.load(s)
    out = []
    with tolerance(tau):
        for f in LEVELS:
            r = agentqo(t, int(f * t.P * t.Q), seed)
            out.append({"tau_points": 100 * tau, "setting": s, "seed": seed, "budget": f, "hv": M.hv_ratio(t, r["rows"]) if r["rows"] else 0.0,
                        "evals": r["evals"], "plans_returned": len(r["rows"])})
    return out


def job(kind, *a):
    return safe(*a) if kind == "safe" else plain(*a)


def noise() -> pd.DataFrame:
    rows = []
    for s in ("math_q15_7", "hotpot_q15_7"):
        a, b = (pd.read_csv(V2 / d / s / "plans/h3_plans.csv").set_index("plan").accuracy for d in ("P2", "X4"))
        assert set(a.index) == set(b.index)
        d = 100 * (b - a.loc[b.index])
        g = d - d["all_large"]
        for n, x in (("accuracy, repeat minus first run", d), ("gap to all-large, repeat minus first run", g.drop("all_large"))):
            rows.append({"setting": s, "quantity (points)": n, "plans": len(x), "mean": x.mean(), "sd": x.std(ddof=1), "mean |change|": x.abs().mean(),
                         "95th percentile of |change|": np.percentile(x.abs(), 95), "95th percentile": np.percentile(x, 95), "max |change|": x.abs().max()})
    return pd.DataFrame(rows)


def main():
    require_tag()
    from agentqo.baselines.tables import SETTINGS
    J = [("safe", tau, s, seed) for tau in TAUS for s in SAFE for seed in range(20)]
    J2 = [("plain", tau, s, seed) for tau in TAUS for s in SETTINGS for seed in range(20)]
    res = run_jobs(job, J + J2)
    d = pd.DataFrame([r for x, _ in res[:len(J)] for r in x])
    p = pd.DataFrame([r for x, _ in res[len(J):] for r in x])
    reg = pd.read_csv(ROOT / "results/split_confirmation/raw/runs.csv", keep_default_na=False)
    reg = reg[reg.ref == "large"]
    k = ["setting", "seed", "budget", "arm"]
    j = d[(d.tau_points - 1.34).abs() < 1e-9].merge(reg[k + ["na", "pick", "cells_total"]], on=k, suffixes=("", "_reg"), validate="1:1")
    same = (j.pick.fillna("") == j.pick_reg) & (j.na.astype(str) == j.na_reg.astype(str))
    if len(j) != len(reg) or not same.all():
        raise SystemExit(f"STOP: tau = 1.34 does not reproduce the registered safe-mode picks ({(~same).sum()} of {len(j)} differ)")
    write(d, E, "safe_mode_runs.csv.gz")
    write(p, E, "checking_runs.csv.gz")
    # not applicable for any seed in either arm at the registered tau -> the (setting, level) is left out for every tau
    na = {tuple(x) for x in d[d.na][["setting", "budget"]].drop_duplicates().itertuples(index=False)}
    x = d[[(s, b) not in na for s, b in zip(d.setting, d.budget)]].copy()
    for c in ("failure_own_tau", "failure_1.34", "extra_cost_share", "evals", "gap_points"):
        x[c] = x[c].astype(float)
    x["evals_share"] = x.evals / x.budget_cells
    g = x.groupby(["arm", "budget", "tau_points"]).agg(runs=("evals", "size"), failure_own_tau=("failure_own_tau", "mean"),
                                                       **{"failure_at_1.34": ("failure_1.34", "mean")}, extra_cost_mean=("extra_cost_share", "mean"),
                                                       extra_cost_median=("extra_cost_share", "median"), gap_points=("gap_points", "mean"),
                                                       all_large=("fallback", lambda v: (v != "").mean()), evals_share=("evals_share", "mean")).reset_index()
    write(g, E, "safe_mode.csv")
    fb = x[x.fallback != ""].groupby(["arm", "budget", "tau_points", "fallback"]).size().unstack(fill_value=0).reset_index()
    write(fb, E, "fallbacks.csv")
    c = p.groupby(["budget", "tau_points"]).agg(hv=("hv", "mean"), evals=("evals", "mean"), plans_returned=("plans_returned", "mean")).reset_index()
    write(c, E, "checking.csv")
    n = noise()
    write(n, E, "x4_noise.csv")
    src = "results/v2/liu/E7/"
    L = ["At tau = 1.34 every pick equals the registered safe-mode run.", ""]
    for arm in ("AQ-split", "AQ-full"):
        L += [f"## {arm}, 10% budget", ""] + md_table(g[(g.arm == arm) & (g.budget == .1)].drop(columns=["arm", "budget"]), src + "safe_mode.csv")
    L += ["## Fallbacks to all-large by reason", ""] + md_table(fb, src + "fallbacks.csv")
    L += ["## Good-enough checking without safe mode, 17 settings", ""] + md_table(c, src + "checking.csv")
    L += ["## Run-to-run noise of an exact repeat (X4 against P2)", ""] + md_table(n, src + "x4_noise.csv")
    L += ["## Other budgets", ""] + md_table(g[g.budget != .1], src + "safe_mode.csv")
    if na:
        L += ["Left out as not applicable: " + ", ".join(f"{a} at {100 * b:g}%" for a, b in sorted(na)) + ".", ""]
    summary(E, "E7: tolerance sweep (descriptive)", L)


if __name__ == "__main__":
    main()

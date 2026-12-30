"""R3 (prereg-liu2-v1, reported, not tested): the pick on new problems, accuracy and token cost only. 9 settings, 10%, 20 seeds.

    third_party/.venvs/main/bin/python -m scripts.v2.liu2.r3
"""
from __future__ import annotations

import pandas as pd

from scripts.v2.liu.d import SAFE
from scripts.v2.liu2.common import ROOT, md_table, read1, require_tag, run_jobs, summary, write

E, DS, BUDGET = "R3", (2, 3, 5), .10
HARD = {"math500_q15_7": "MATH-500", "code_c15_7": "coding", "math_granite": "Granite", "hotpot_iso_q15_7": "isolated HotpotQA"}
BASE = {("malbo:botorch_qlogehvi", "primary"): "MALBO", ("scope:SCOPEOptimizer", "own"): "SCOPE", ("llmselector:official_no_diagnoser", "own"): "LLMSelector",
        ("agentopt:cc_gittins", "primary"): "CC-Gittins", ("agentopt:cc_gittins_3d", "primary"): "CC-Gittins 3-obj",
        ("AQ-full", "registered"): "AgentQO (registered, tau 1.34)", ("AQ-split", "registered"): "AgentQO safe mode (registered, tau 1.34)"}


def rules(t, budget: int, seed: int, ref: int) -> list:
    """AQ-R's rule and AQ-L-LCB's rule on one eval table. No new problem is read."""
    from agentqo.baselines.agentqo_confirm import aq_r_tokens, eb_lower, eb_mean, pick
    from agentqo.baselines.agentqo_latency import lcb
    r, z = aq_r_tokens(t, budget, seed), aq_r_tokens(t, budget, seed, 0.)
    own = float(eb_mean(r["x"][ref], r["n"][ref], r["mu"][ref], r["m"]))
    acc = lambda q, p: float(q["x"][p] / q["n"][p])  # noqa: E731
    low = acc(z, ref) if z["n"][ref] else float(z["mu"][ref])
    out = []
    for d in DS:
        for name, q, bound, v in (("AQ-R rule", r, lambda p: float(eb_lower(r["x"][p], r["n"][p], r["mu"][p], r["m"])), own),
                                  ("AQ-L-LCB rule", z, lambda p: lcb(acc(z, p), int(z["n"][p])), low)):
            p, fb = pick(t, q, bound, v, d / 100, ref)
            out.append({"method": name, "d": d, "pick": t.plans[p], "fallback": fb, "all_large_estimate": v,
                        "all_large_evaluations": int(q["n"][ref]), "evaluations": q["evals"], "m": q["m"], "returned": len(q["plans"])})
    return out


def job(s: str, seed: int) -> list:
    import agentqo.split_confirm as SC
    t = SC.load_eval(s)
    return [{"setting": s, "seed": seed, **r} for r in rules(t, int(BUDGET * t.P * t.Q), seed, SC.ref_row(t))]


def others() -> pd.DataFrame:
    """Registered picks of Figure 3 (one pick, judged at every d), and frozen AgentQO / safe mode run with tau = d (E7)."""
    c = pd.read_csv(ROOT / "results/split_confirmation/exploratory/baseline_curse.csv")
    c = c[[k in BASE for k in zip(c.method, c.rule)]].copy()
    c["method"] = [BASE[(a, b)] + ("" if pd.isna(e) else f" eps {e:g}") for a, b, e in zip(c.method, c.rule, c.eps)]
    c = pd.concat([c[["method", "setting", "seed", "pick"]].assign(d=d) for d in DS])
    x = read1("E7", "safe_mode_runs.csv.gz")
    x = x[(x.budget == BUDGET) & x.tau_points.round(6).isin(DS)]
    x = x.assign(d=x.tau_points.round().astype(int), method=x.arm.map({"AQ-full": "AgentQO (tau = d)", "AQ-split": "AgentQO safe mode (tau = d)"}),
                 fallback=x.fallback.fillna("") != "")
    return pd.concat([c, x[["method", "setting", "seed", "pick", "d", "fallback"]]], ignore_index=True)


def scored(p: pd.DataFrame) -> pd.DataFrame:
    """New-problem loss and failure at d; extra-cost share on the evaluation table's costs, as in Figure 3."""
    import agentqo.split_confirm as SC
    import agentqo.split_confirm_score as SS
    out = []
    for s, g in p[p.pick.notna()].groupby("setting"):
        t = SC.load_eval(s)
        new, usd, ix = SS.load_new(s, t.plans)["correct"].mean(1), t.cost.mean(1), {q: i for i, q in enumerate(t.plans)}
        ref, small = SC.ref_row(t), t.all_small
        i = g.pick.map(ix)
        out.append(g.assign(loss_points=100 * (new[ref] - new[i]), failure=new[i] < new[ref] - g.d / 100 - 1e-12,
                            extra_cost_share=(usd[i] - usd[small]) / (usd[ref] - usd[small]), all_large=i == ref))
    return pd.concat(out, ignore_index=True)


def table(x: pd.DataFrame) -> pd.DataFrame:
    from agentqo.split_confirm_score import cluster_ci
    rows = []
    for (d, n), g in x.groupby(["d", "method"]):
        ci = cluster_ci(g.failure.to_numpy(float), (g.setting + "/" + g.seed.astype(str)).to_numpy())
        rows.append({"d": d, "method": n, "runs": len(g), "failure": ci[0], "lo": ci[1], "hi": ci[2], "extra_cost_mean": g.extra_cost_share.mean(),
                     "extra_cost_median": g.extra_cost_share.median(), "all_large_picked": g.all_large.mean(),
                     "fallback": g.fallback.astype(float).mean() if g.fallback.notna().all() else float("nan"), "loss_points": g.loss_points.mean()})
    return pd.DataFrame(rows)


def main():
    require_tag()
    ours = pd.DataFrame([r for x, _ in run_jobs(job, [(s, k) for s in SAFE for k in range(20)]) for r in x])
    p = pd.concat([ours, others()], ignore_index=True)
    x = scored(p)
    write(x, E, "picks.csv")
    t = table(x)
    write(t, E, "pooled.csv")
    per = pd.concat([table(g).assign(setting=s) for s, g in x.groupby("setting")], ignore_index=True)
    write(per, E, "by_setting.csv")
    src = "results/v2/liu2/R3/"
    L = ["Failure: the pick is more than d points below all-large on new problems. Reported, not tested. AQ-R's and AQ-L-LCB's rules use d; the "
         "registered picks were made with their own targets (tau 1.34, or SCOPE's epsilon) and are only judged at d; the \"tau = d\" rows use d too.", ""]
    for d in DS:
        L += [f"## d = {d} points, 9 settings", ""] + md_table(t[t.d == d].drop(columns="d"), src + "pooled.csv")
    for s, n in HARD.items():
        L += [f"## {n} ({s})", ""] + md_table(per[per.setting == s].drop(columns="setting"), src + "by_setting.csv")
    rest = [s for s in SAFE if s not in HARD]
    L += ["## The other settings, AQ-R rule", ""] + md_table(per[per.setting.isin(rest) & (per.method == "AQ-R rule")], src + "by_setting.csv")
    L += ["## Caveats", "", "- `fallback` is empty for the methods whose files do not record it; `all_large_picked` is given for every method.",
          "- New problems were run separately from the evaluation problems; run-to-run noise in the gap to all-large is about 3.5 to 4 points at the 95th percentile (E7)."]
    summary(E, "R3: the pick on new problems, hard settings", L)


if __name__ == "__main__":
    main()

"""E1 (prereg-liu-v1): latsim with budget-available inputs. L1, L2; Table 3 on each test set; DEP2 rescored with latsim-B.

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e1
"""
from __future__ import annotations

import importlib.util
import json

import numpy as np
import pandas as pd

from scripts.v2.liu import dep as D
from scripts.v2.liu.common import ROOT, boot_mean, md_table, measured_pairs, read, require_tag, run_jobs, summary, write

E = "E1"
PRED = [("latsim", "latsim (frozen, plan's own tokens)"), ("latsim_B", "latsim-B"), ("latsim_S", "latsim-S (strict)"),
        ("latsim_rev1", "latsim (revised, plan's own tokens)"), ("analytic", "analytic"), ("analytic_B", "analytic-B"),
        ("atlas_p99", "Atlas (p99, HB2)"), ("atlas_p95", "Atlas (p95)"), ("sum_fair", "summed latencies (Table 3)"),
        ("isolated_mean", "summed latencies, critical path (HB2)")]


def params() -> dict:
    return json.loads((ROOT / "results/latsim/params.json").read_text())


def analyze():
    spec = importlib.util.spec_from_file_location("analyze", ROOT / "scripts/baselines/analyze.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def predict(problems, par: dict, placement: str, k: int) -> tuple:
    """(p50, p95, simulated makespan) of latsim, unchanged."""
    from agentqo.latsim.fit import betas_for
    from agentqo.latsim.sim import pct, simulate
    models = sorted({c[0] for p in problems for c in p})
    lat = simulate(problems, par["models"], k, betas_for(models, placement, par))
    return pct(lat, .5), pct(lat, .95), D.makespan(lat, k)


def one(setting: str, pairs: list) -> list:
    """latsim-B and latsim-S for the listed (plan, placement, K) of one setting."""
    from agentqo.latsim import budget as B
    pr, g, par = B.load_probes(setting), B.genomes_of(setting), params()
    cols = {"latsim_B": B.timed(pr), "latsim_S": B.strict(pr)}
    probs, out = {}, []
    for plan, pl, k in pairs:
        row = {"setting": setting, "plan": plan, "placement": pl, "k": k, "probe": sum(c != "0" for c in g[plan]) <= 1}
        for name, cs in cols.items():
            if (name, plan) not in probs:
                probs[(name, plan)] = pr.problems([int(c) for c in g[plan]], cs)
            row[f"{name}_p50"], row[f"{name}_p95"], row[f"{name}_makespan"] = predict(probs[(name, plan)], par, pl, k)
        out.append(row)
    return out


def analytic_b(setting: str, plans: list) -> list:
    """h3cfair.predict_setting itself, with load_plans returning the probe-plan tokens."""
    import agentqo.latsim.h3cfair as H
    from agentqo.baselines.agentqo_latency import patched
    from agentqo.latsim import budget as B
    pr, g = B.load_probes(setting), B.genomes_of(setting)
    cells, rates = H.load_inputs(str(ROOT / "results/v2"))
    data = B.as_load_plans(pr, {p: g[p] for p in plans}, B.timed(pr))
    with patched(H, load_plans=lambda results, s, n=64: data):
        rows = H.predict_setting((str(ROOT / "results/v2"), setting, cells, rates, params(), None))
    return [{k: r[k] for k in ("setting", "plan", "placement", "k")} | {"analytic_B_p95": r["h3cfair_p95"],
                                                                     "borrowed_share": r["borrowed_share"]} for r in rows]


def predictions() -> pd.DataFrame:
    m = measured_pairs()
    key = ["setting", "plan", "placement", "k"]
    by = {s: list(g[["plan", "placement", "k"]].itertuples(index=False, name=None)) for s, g in m.groupby("setting")}
    res = run_jobs(_dispatch, [("b", s, v) for s, v in by.items()] + [("a", s, sorted({p for p, _, _ in v})) for s, v in by.items()])
    n = len(by)
    m = m.merge(pd.DataFrame([r for x, _ in res[:n] for r in x]), on=key, validate="1:1")
    m = m.merge(pd.DataFrame([r for x, _ in res[n:] for r in x]), on=key, how="left", validate="1:1")
    for name, f, col in (("latsim", "predictions.csv", "pred_p95"), ("latsim_rev1", "rev1/predictions.csv", "pred_p95"),
                         ("analytic", "h3cfair/predictions.csv", "h3cfair_p95"), ("sum_fair", "h3cfair/predictions.csv", "mean_sum_fair_p95")):
        x = pd.read_csv(ROOT / "results/latsim" / f)[key + [col]].rename(columns={col: f"{name}_p95"})
        m = m.merge(x, on=key, how="left", validate="1:1")
    at = pd.read_csv(ROOT / "results/v2/B/raw/atlas/latency_estimates.csv")
    m = m.merge(at.rename(columns={"atlas_p99_s": "atlas_p99_p95", "atlas_p95_s": "atlas_p95_p95"}), on=["setting", "plan"], how="left")
    A, prof = analyze(), pd.read_parquet(ROOT / "results/v2/B/tables/isolated_profiles.parquet")
    from agentqo.latsim.budget import genomes_of
    gen = {s: genomes_of(s) for s in by}
    iso = {(s, p): A.iso_mean(s, gen[s][p], prof) for s, p in {(s, p) for s, v in by.items() for p, _, _ in v}}
    m["isolated_mean_p95"] = [iso[x] for x in zip(m.setting, m.plan)]
    assert not m[[f"{c}_p95" for c, _ in PRED]].isna().any().any()
    return m


def _dispatch(kind, s, arg):
    return one(s, arg) if kind == "b" else analytic_b(s, arg)


def table3(m: pd.DataFrame, names=PRED) -> pd.DataFrame:
    rows = []
    for c, label in names:
        e = m[f"{c}_p95"] / m.meas_p95 - 1
        rows.append({"predictor": label, "pairs": len(m), "within 10%": (e.abs() <= .1).mean(), "within 20%": (e.abs() <= .2).mean(),
                     "MAPE": e.abs().mean(), "signed error, mean": e.mean(), "signed error, median": e.median()})
    return pd.DataFrame(rows)


def l1(m: pd.DataFrame) -> dict:
    hit = lambda c: ((m[f"{c}_p95"] / m.meas_p95 - 1).abs() <= .1).to_numpy(float)  # noqa: E731
    d = hit("latsim_B") - hit("analytic_B")
    b = boot_mean(d)
    return {"pairs": len(d), "diff": d.mean(), "lo": np.percentile(b, 2.5), "hi": np.percentile(b, 97.5)}


def hb2(m: pd.DataFrame) -> tuple:
    """analyze.hb2's groups, selector and score, with more estimators."""
    from agentqo.baselines import tables as T
    A = analyze()
    tabs = {s: T.load(s) for s in m.setting.unique()}
    look = m.set_index(["setting", "placement", "k", "plan"])
    rows, chosen = [], []
    for G in A.hb2_groups(tabs):
        if not G["primary"]:
            continue
        x = look.loc[(G["setting"], G["placement"], G["k"])].loc[G["plans"]]
        assert np.allclose(x.latsim_p95, G["est"]["latsim"]) and np.allclose(x.isolated_mean_p95, G["est"]["isolated_mean"])
        assert np.allclose(x.meas_p95, G["meas"])
        G["est"] = {c: x[f"{c}_p95"].to_numpy() for c, _ in PRED}
        r = {"setting": G["setting"], "placement": G["placement"], "plans": len(x)}
        for e, v in G["est"].items():
            r[f"hv_{e}"], sel = A.select_score(G, e)
            r[f"slower20_{e}"] = float(np.mean(G["meas"][sel] > 1.2 * v[sel]))
            chosen += [{"setting": G["setting"], "placement": G["placement"], "estimator": e, "plan": G["plans"][i],
                        "estimate_s": v[i], "measured_p95_s": G["meas"][i]} for i in sel]
        rows.append(r)
    assert len(rows) == 14
    return pd.DataFrame(rows), pd.DataFrame(chosen)


def pred_for_dep(m: pd.DataFrame, ns: dict, name: str = "latsim_B") -> dict:
    from agentqo.latsim.budget import genomes_of
    out = {}
    for s in ns["SETTINGS"]:
        g = genomes_of(s)
        for r in m[(m.setting == s) & (m.test == "X1")].itertuples(index=False):
            n = ns["gpus_for"](r.placement, len(set(g[r.plan])), "needed")
            out[(s, r.plan, r.placement)] = (getattr(r, f"{name}_p95"), n * getattr(r, f"{name}_makespan") / 64 * ns["RATE"] / 3600)
    return out


def dep2_rescored(m: pd.DataFrame):
    ns = D.namespace()
    ns["TR"] = D.truth(ns, pred_for_dep(m, ns))
    base = D.baselines(ns)
    a = D.ours(ns, "AgentQO", ns["rerun_rows"]("agentqo", "agentqo"), lambda r: ns["estimates"]("agentqo", "agentqo", r))
    return D.verdicts(ns, a, base), D.rates(pd.concat([a, base], ignore_index=True), ns["TR"]), pd.concat([a, base], ignore_index=True)


def verdict_table(v: pd.DataFrame, budget: str) -> pd.DataFrame:
    x = v[v.budget == budget]
    return pd.DataFrame({"comparator": x.comparator, "D1: cost vs B": [f"{a:+.1f}% [{b:+.1f}, {c:+.1f}]" for a, b, c in
                                                                       zip(x.D1_pct, x.D1_pct_lo, x.D1_pct_hi)],
                         "D1": np.where(x.D1_holds, "holds", "fails"),
                         "D2: feasible, points": [f"{100 * a:+.1f} [{100 * b:+.1f}, {100 * c:+.1f}]" for a, b, c in zip(x.D2_diff, x.D2_lo, x.D2_hi)],
                         "D2": np.where(x.D2_holds, "holds", "fails"), "both": np.where(x.DEP2, "HOLDS", "fails"),
                         "same deployment": [f"{100 * a:.0f}%" for a in x.same_deployment]})


def main():
    require_tag()
    m = predictions()
    write(m, E, "pairs.csv.gz")
    sets = [("908 X1 pairs not timed in P5, K = 16 (primary)", m[m.primary]), ("all 938 X1 pairs, K = 16", m[m.test == "X1"]),
            ("402 X1b pairs, K = 4, 8, 32", m[m.test == "X1b"]),
            ("primary pairs whose plan is not a probe plan", m[m.primary & ~m.probe])]
    tab = pd.concat([table3(x).assign(test_set=n) for n, x in sets], ignore_index=True)
    write(tab, E, "table3.csv")
    per = pd.concat([table3(x).assign(setting=s, placement=p) for (s, p), x in m[m.primary].groupby(["setting", "placement"])])
    write(per, E, "table3_by_setting.csv")
    L1 = l1(m[m.primary])
    holds1 = bool(L1["lo"] > 0)
    g, ch = hb2(m)
    write(g, E, "hb2_groups.csv")
    write(ch, E, "hb2_chosen.csv")
    wa, wb = g.hv_latsim_B > g.hv_atlas_p99, g.hv_latsim_B > g.hv_isolated_mean
    holds2 = bool(wa.mean() >= .7 and wb.mean() >= .7)
    hv = pd.DataFrame([{"estimator": label, "mean HV ratio on measured p95": g[f"hv_{c}"].mean(),
                        "groups where latsim-B is higher": f"{(g.hv_latsim_B > g[f'hv_{c}']).sum()}/14",
                        "chosen plans > 20% slower than predicted (mean over groups)": g[f"slower20_{c}"].mean()} for c, label in PRED])
    write(hv, E, "hb2_summary.csv")
    v, rt, dp = dep2_rescored(m)
    write(v, E, "dep2_rescored_tests.csv")
    write(rt, E, "dep2_rescored_methods.csv")
    write(dp, E, "dep2_rescored_deployments.csv.gz")
    write(pd.DataFrame([{"test": "L1", "holds": holds1, **L1},
                        {"test": "L2", "holds": holds2, "pairs": 14, "diff": wa.sum(), "lo": wb.sum(), "hi": np.nan}]), E, "verdicts.csv")
    from agentqo.latsim.budget import genomes_of
    prof = pd.DataFrame([{"setting": s, "probe plans": (k := sum(sum(c != "0" for c in g_) <= 1 for g_ in genomes_of(s).values())),
                          "profiling evaluations (probes x 64)": 64 * k} for s in sorted(m.setting.unique())])
    write(prof, E, "profiling_cost.csv")
    n, of = D.overall(v)
    L = ["## Registered verdicts", "",
         f"- **L1 {'HOLDS' if holds1 else 'FAILS'}**: latsim-B minus analytic-B, share within 10% on the {L1['pairs']} primary pairs: "
         f"{100 * L1['diff']:+.1f} points, 95% bootstrap interval [{100 * L1['lo']:+.1f}, {100 * L1['hi']:+.1f}] (rule: lower end above 0).",
         f"- **L2 {'HOLDS' if holds2 else 'FAILS'}**: latsim-B's front is strictly higher on measured p95 than Atlas's (p99) in {wa.sum()} of 14 groups "
         f"and than summed latencies' in {wb.sum()} of 14 (rule: at least 70% against both).", ""]
    for name, x in sets:
        L += [f"## Table 3 on {name}", ""] + md_table(tab[tab.test_set == name].drop(columns="test_set"), "results/v2/liu/E1/table3.csv")
    L += ["## Fronts chosen with each estimate (14 HB2 groups)", ""] + md_table(hv, "results/v2/liu/E1/hb2_summary.csv")
    L += [f"## DEP2 rescored with latsim-B placement for every method, 10% budget (not a registered test): holds against {n} of {of}", ""]
    L += md_table(verdict_table(v, "0.1"), "results/v2/liu/E1/dep2_rescored_tests.csv")
    L += ["### 5% budget", ""] + md_table(verdict_table(v, "0.05"), "results/v2/liu/E1/dep2_rescored_tests.csv")
    L += md_table(rt, "results/v2/liu/E1/dep2_rescored_methods.csv")
    L += ["## Profiling cost of the probes", ""] + md_table(prof, "results/v2/liu/E1/profiling_cost.csv")
    L += ["## Caveats", "", "- The probe runs use the 64 timed problems (latsim-B); latsim-S uses none of them.",
          "- Single upgrades are predicted by the registered rule like every other plan: agents after the upgraded one take all-small's "
          "output lengths, although that plan was itself a probe. The last Table 3 leaves probe plans out.",
          "- latsim-B, latsim-S and analytic-B use the frozen parameters at every K; Table 3 of the paper uses the revised latsim on the 402 pairs.",
          "- Atlas and the HB2 summed latencies do not depend on the placement or K."]
    summary(E, "E1: latsim with budget-available inputs", L)


if __name__ == "__main__":
    main()

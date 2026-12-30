"""D1-D5 (prereg-liu-v1, descriptive).

    third_party/.venvs/main/bin/python -m scripts.v2.liu.d
"""
from __future__ import annotations

import inspect
from collections import Counter

import numpy as np
import pandas as pd

from scripts.v2.liu.common import ROOT, V2, md_table, read, require_tag, run_jobs, summary, write

SAFE = ["math_q15_7", "math_phi", "math_granite", "math_tiers", "complex_q15_7", "math500_q15_7", "code_c15_7", "hotpot_q15_7", "hotpot_iso_q15_7"]


# ------------------------------------------------------------------------------------------------ D1
def d1():
    from scripts.v2.liu.e1 import PRED, table3
    m = read("E1", "pairs.csv.gz")
    keep = [x for x in PRED if x[0] in ("latsim", "latsim_B", "latsim_S", "analytic", "analytic_B", "sum_fair")]
    a = pd.concat([table3(x, keep).assign(test_set=n) for n, x in (("908 pairs not timed in P5", m[m.primary]), ("938 pairs (paper)", m[m.test == "X1"]),
                                                                  ("30 pairs timed in P5", m[(m.test == "X1") & ~m.primary]))])
    write(a, "D1", "table3_908.csv")
    s = pd.concat([table3(x, keep[:1]).assign(placement=p) for p, x in m[m.primary].groupby("placement")])
    write(s, "D1", "by_placement.csv")
    L = []
    for n, x in a.groupby("test_set", sort=False):
        L += [f"## {n}", ""] + md_table(x.drop(columns="test_set"), "results/v2/liu/D1/table3_908.csv")
    summary("D1", "D1: Table 3 without the 30 pairs timed in P5", L + ["## latsim by placement (908 pairs)", ""] +
            md_table(s, "results/v2/liu/D1/by_placement.csv"))


# ------------------------------------------------------------------------------------------------ D2
def optimism(c: np.ndarray, p: int, ref: int, sel: np.ndarray, rest: np.ndarray) -> float:
    """Paired difference to all-large on the problems that selected plan p, minus the same on the other problems."""
    return float((c[p, sel] - c[ref, sel]).mean() - (c[p, rest] - c[ref, rest]).mean())


def d2_job(s: str, seed: int) -> list:
    import agentqo.split_confirm as SC
    t = SC.load_eval(s)
    out = []
    r = SC.aq_full(t, .1, seed)
    if not r["na"] and r["pick"] != r["ref"]:
        m = r["seen"][r["pick"]]
        if not m.all():
            out.append({"method": "AgentQO, pick", "setting": s, "seed": seed, "optimism": optimism(t.correct, r["pick"], r["ref"], m, ~m), "n_selecting": int(m.sum())})
    r = SC.aq_split(t, .1, seed)
    if not r["na"]:
        for p in r["S"]:
            if p != r["ref"]:
                a = r["A"][r["seen_A"][p]]
                out.append({"method": "AgentQO safe mode, shortlisted plans (half A against half B)", "setting": s, "seed": seed,
                            "optimism": optimism(t.correct, p, r["ref"], a, r["B_order"]), "n_selecting": len(a)})
    return out


def d2():
    from agentqo.split_confirm_score import cluster_ci
    d = pd.DataFrame([r for x, _ in run_jobs(d2_job, [(s, k) for s in SAFE for k in range(20)]) for r in x])
    b = pd.read_csv(ROOT / "results/split_confirmation/exploratory/baseline_curse.csv")
    b = b[b.method.str.contains(":")]
    every = b[(b.pick.fillna("") != "") & (b.pick != "all_large")].groupby(["method", "rule"]).n_unmeasured.max()
    b = b[b.optimism.notna()]
    b = b.assign(method=b.method + " (" + b.rule + b.eps.map(lambda e: f", eps {e:g}" if e == e else "") + ")", n_selecting=b.n_measured)
    d = pd.concat([d, b[["method", "setting", "seed", "optimism", "n_selecting"]]], ignore_index=True)
    write(d, "D2", "picks.csv")
    rows = []
    for n, g in d.groupby("method", sort=False):
        ci = cluster_ci(g.optimism.to_numpy(), (g.setting + "/" + g.seed.astype(str)).to_numpy())
        rows.append({"method": n, "plans": len(g), "settings": g.setting.nunique(), "optimism, points": 100 * ci[0], "95% low": 100 * ci[1],
                     "95% high": 100 * ci[2], "problems selecting (mean)": g.n_selecting.mean()})
    t = pd.DataFrame(rows)
    write(t, "D2", "optimism.csv")
    skip = [f"{m} ({r})" for (m, r), v in every.items() if v == 0]
    summary("D2", "D2: within-run optimism at the 10% budget", [
        "Difference to all-large on the problems that selected the plan, minus the same on the other evaluation problems. Plans other than "
        "all-large; 9 settings with new problems, 20 seeds; cluster bootstrap over (setting, seed).", "",
        *md_table(t, "results/v2/liu/D2/optimism.csv", "{:.2f}"),
        f"Left out, every pick measured on all evaluation problems: {', '.join(skip) or 'none'}.", "",
        "Baseline rows are read from results/split_confirmation/exploratory/baseline_curse.csv (node output); AgentQO rows are computed here."])


# ------------------------------------------------------------------------------------------------ D3
def d3():
    fig = {("all_small", "separate"): 2.4, ("only_verifier", "separate"): 3.5, ("aggregator+verifier", "separate"): 4.8, ("all_large", "separate"): 5.1,
           ("all_small", "shared"): 2.5, ("only_verifier", "shared"): 8.1, ("aggregator+verifier", "shared"): 8.8, ("all_large", "shared"): 4.9,
           ("all_small", "shared_mps"): 2.7, ("only_verifier", "shared_mps"): 6.7, ("aggregator+verifier", "shared_mps"): 7.248, ("all_large", "shared_mps"): 5.1}
    rows = []
    for (p, pl), v in fig.items():
        r = {"plan": p, "placement": pl, "Figure 1a": v}
        for n, f in (("P5", V2 / "P5" / pl / "placement_summary.csv"), ("X1", V2 / "X1/math_q15_7" / pl / "placement_summary.csv")):
            x = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["plan", "k", "p95_s"])
            x = x[(x.plan == p) & (x.k == 16)].p95_s
            r |= {f"{n} mean": x.mean() if len(x) else np.nan, f"{n} repeats": len(x), f"{n} range": f"{x.min():.2f}-{x.max():.2f}" if len(x) else "",
                  f"{n} file": str(f.relative_to(ROOT)) if len(x) else ""}
        r["matches P5 to the printed digits"] = abs(r["P5 mean"] - v) < .0501
        rows.append(r)
    t = pd.DataFrame(rows)
    write(t, "D3", "figure1a_sources.csv")
    summary("D3", "D3: sources of Figure 1a and of the running example", [
        "Figure 1a and the 3.5 s / 8.1 s / 6.7 s in the text are P5 means of 3 repeats. X1 timed the same plans again (2 repeats, separate and "
        "shared only); the 938 pairs, DEP2 and the running-example limits use X1. Both are measured; they are different runs.", "",
        *md_table(t.drop(columns=["P5 file", "X1 file"]), "results/v2/liu/D3/figure1a_sources.csv", "{:.2f}"),
        "P5 files: `results/v2/P5/{separate,shared,shared_mps}/placement_summary.csv`; X1 files: `results/v2/X1/math_q15_7/{separate,shared}/placement_summary.csv`."])


# ------------------------------------------------------------------------------------------------ D4
def wtl(x) -> str:
    c = Counter(x)
    return f"{c['W']}/{c['T']}/{c['L']}"


def d4():
    a = pd.read_csv(ROOT / "results/search/s4_paired_cells.csv")
    s4b = (ROOT / "results/search/s4b/S4B.md").read_text().split("## PRIMARY data")[1].split("## Secondary, timed only")[0]
    rows = [{"paper number": "S4, registered joint search against plan-first (W/T/L)", "cells": len(a), "as printed": wtl(a.res),
             "without math_tiers": wtl(a[a.setting != "math_tiers"].res), "math_tiers alone": wtl(a[a.setting == "math_tiers"].res),
             "source": "results/search/s4_paired_cells.csv"}]
    t = pd.DataFrame(rows)
    write(t, "D4", "s4_without_math_tiers.csv")
    use = pd.DataFrame([{"setting": s, "separate": x.latency_source.iloc[0].split("separate:")[1].split(",")[0] if "separate:" in x.latency_source.iloc[0] else "all measured or all predicted: " + x.latency_source.iloc[0]}
                        for s, x in a.groupby("setting")])
    write(use, "D4", "s4_latency_sources.csv")
    assert "9/18/6" in s4b and "23/8/2" in s4b and "math_tiers" not in s4b
    summary("D4", "D4: paper numbers that use math_tiers 'separate' predictions", [
        "latsim's 'separate' for three models means three GPUs; it was never timed.", "",
        *md_table(t, "results/v2/liu/D4/s4_without_math_tiers.csv"),
"S4b's primary counts in the paper (9/18/6 and 23/8/2) cover 4 two-model settings, so they do not change; only its secondary all-data "
        "table (not in the paper) contains math_tiers. "
        "HB2 and the 938 pairs use math_tiers on the shared GPU only (measured). A2, H3a, H4a, DEP and DEP2 do not contain math_tiers.", "",
        "## Measured share of the separate-GPU p95 in S4, per setting", "", *md_table(use, "results/v2/liu/D4/s4_latency_sources.csv")])


# ------------------------------------------------------------------------------------------------ D5
def traced():
    """agentqo.latsim.sim with event hooks inserted in its own source; the arithmetic is untouched (checked against simulate)."""
    import agentqo.latsim.sim as sim
    src = inspect.getsource(sim)
    for old, new in (("            todo[cid] = max(c, 0.0)\n", "            todo[cid] = max(c, 0.0)\n            EV.append((t, 'arrive', m, cid, None))\n"),
                     ("            if pre[m]:\n                r =", "            EV.append((t, 'rate', m, None, (slow, sorted(pre[m]), sorted(dec[m]))))\n            if pre[m]:\n                r ="),
                     ("                    c_left = todo.pop(cid)\n", "                    c_left = todo.pop(cid)\n                    EV.append((t, 'prefill end', m, cid, None))\n"),
                     ("                del kv[cid]\n", "                del kv[cid]\n                EV.append((t, 'finish', m, cid, t + params[m]['o']))\n")):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    env = {"__name__": "latsim_traced", "EV": []}
    exec(compile(src, "latsim_traced", "exec"), env)
    return env


def trace(problems, nodes, par, betas, k) -> tuple:
    import agentqo.latsim.sim as sim
    env = traced()
    lat = env["simulate"](problems, par, k, betas)
    assert lat == sim.simulate(problems, par, k, betas), "the trace changed the simulation"
    step, open_, rows = Counter(), {}, []
    for t, kind, m, cid, x in env["EV"]:
        if kind == "arrive":
            i = step[cid]
            open_[cid] = {"problem": cid + 1, "agent": nodes[i], "model": m, "prompt tokens": problems[cid][i][1], "completion tokens": problems[cid][i][2],
                          "queue entry (s)": t, "start (s)": t, "prefill end (s)": np.nan, "slowdown changes": [], "waits for prefill of another call": False}
        elif kind == "rate":
            for c in x[1] + x[2]:
                ch = open_[c]["slowdown changes"]
                if not ch or ch[-1][1] != x[0]:
                    ch.append((t, x[0]))
                if c in x[2] and x[1]:
                    open_[c]["waits for prefill of another call"] = True
        elif kind == "prefill end":
            open_[cid]["prefill end (s)"] = t
        else:
            r = open_.pop(cid)
            rows.append(r | {"server done (s)": t, "finish seen by the workflow (s)": x, "slowdown changes": "; ".join(f"{a:.3f}: x{b:.3f}" for a, b in r["slowdown changes"])})
            step[cid] += 1
    return pd.DataFrame(rows).sort_values(["queue entry (s)", "problem"]), lat


def d5():
    from agentqo.latsim.fit import betas_for
    from agentqo.latsim.predict import load_setting
    from agentqo.baselines.tables import graph
    from scripts.v2.liu.e1 import params
    par = params()
    pr = load_setting(str(V2), "math_q15_7")["only_verifier"][:2]
    b = betas_for(sorted({c[0] for p in pr for c in p}), "shared", par)
    t, lat = trace(pr, list(graph("math_q15_7")), par["models"], b, 2)
    write(t, "D5", "trace.csv")
    summary("D5", "D5: latsim event trace, 2 problems, math_q15_7, only_verifier, shared GPU, K = 2", [
        f"Frozen parameters; the plan's own tokens (first 2 timed problems). Betas: {', '.join(f'{o.split('/')[-1]} slows {m.split('/')[-1]} by 1 + {v:.3f}' for (o, m), v in b.items())}.",
        f"Problem latencies: {', '.join(f'{x:.3f} s' for x in lat)}. The traced code is latsim's source with print hooks; its latencies equal latsim's exactly.", "",
        *md_table(t, "results/v2/liu/D5/trace.csv"),
        "latsim has no waiting queue: a call is admitted on arrival, so start equals queue entry; contention shows as slower prefill and decode. "
        "A slowdown entry 'time: xF' means every rate of that call is divided by F from that time on."])


def main():
    require_tag()
    for f in (d1, d2, d3, d4, d5):
        f()


if __name__ == "__main__":
    main()

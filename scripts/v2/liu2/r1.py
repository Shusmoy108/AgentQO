"""R1 (prereg-liu2-v1): latsim-C, latsim-B calibrated on the P5 whole-plan runs only. L4.

    third_party/.venvs/main/bin/python -m scripts.v2.liu2.r1
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from agentqo.baselines.agentqo_latency import patched
from agentqo.latsim import calibrate as K
from scripts.v2.liu import e1
from scripts.v2.liu.common import P5_SET
from scripts.v2.liu2.common import V2, boot_mean, md_table, read1, require_tag, run_jobs, summary, write

E = "R1"
PRED = [("latsim_C", "latsim-C (calibrated)"), ("latsim_B", "latsim-B"), ("latsim", "latsim (frozen, plan's own tokens)"),
        ("analytic_B", "analytic-B"), ("atlas_p99", "Atlas (p99, HB2)"), ("isolated_mean", "summed latencies, critical path (HB2)")]


def p5_runs() -> pd.DataFrame:
    """One row per P5 whole-plan run (plan, placement, K, repeat) with its measured p95. No prediction."""
    out = []
    for f in sorted((V2 / "P5").glob("*/placement_summary.csv")):
        s = next(P5_SET[q] for q in sorted(P5_SET, key=len, reverse=True) if f.parent.name.startswith(q))
        x = pd.read_csv(f)
        out.append(x[["plan", "placement", "k", "repeat", "p95_s"]].assign(setting=s, folder=f.parent.name))
    d = pd.concat(out, ignore_index=True)
    return d.assign(family=d.setting.map(K.family))


def calibration() -> tuple:
    r = p5_runs()
    key = ["setting", "plan", "placement", "k"]
    jobs = [(s, list(g[key[1:]].drop_duplicates().itertuples(index=False, name=None))) for s, g in r.groupby("setting")]
    p = pd.DataFrame([x for y, _ in run_jobs(e1.one, jobs) for x in y])
    r = r.merge(p[key + ["latsim_B_p95"]], on=key, validate="m:1")
    r["ratio"] = r.p95_s / r.latsim_B_p95
    return r, K.factors(r)


def terciles(m: pd.DataFrame) -> pd.DataFrame:
    """E6's terciles (its own overlap measurements, shared primary pairs with two or more models), with latsim-C."""
    x = read1("E6", "pairs.csv").merge(m[["setting", "plan", "placement", "k", "latsim_C_p95"]], on=["setting", "plan", "placement", "k"], validate="1:1")
    x = x[x.models > 1].copy()
    rows = []
    for c, n in (("omega", "overlap omega"), ("u_other", "busy fraction, larger model(s)"), ("u_small", "busy fraction, small model")):
        q = pd.qcut(x[c], 3, labels=["low", "middle", "high"])
        for k, g in x.groupby(q, observed=True):
            rows.append(e1.table3(g, PRED[:3]).assign(measure=n, tercile=k))
    return pd.concat(rows, ignore_index=True)


def main():
    require_tag()
    runs, f = calibration()
    write(runs, E, "p5_runs.csv")
    write(f, E, "factors.csv")
    m = read1("E1", "pairs.csv.gz")
    m["latsim_C_p95"] = K.apply(m.latsim_B_p95, m.setting, m.placement, K.lookup(f))
    write(m, E, "pairs.csv.gz")
    p = m[m.primary]
    hit = lambda c: ((p[f"{c}_p95"] / p.meas_p95 - 1).abs() <= .1).to_numpy(float)  # noqa: E731
    d = hit("latsim_C") - hit("latsim_B")
    b = boot_mean(d)
    lo, hi = np.percentile(b, [2.5, 97.5])
    holds = bool(lo > 0)
    write(pd.DataFrame([{"test": "L4", "holds": holds, "pairs": len(d), "diff": d.mean(), "lo": lo, "hi": hi}]), E, "verdicts.csv")
    sets = [("908 X1 pairs not timed in P5, K = 16 (primary)", p), ("all 938 X1 pairs, K = 16", m[m.test == "X1"]),
            ("402 X1b pairs, K = 4, 8, 32", m[m.test == "X1b"])]
    tab = pd.concat([e1.table3(x, PRED).assign(test_set=n) for n, x in sets], ignore_index=True)
    write(tab, E, "table3.csv")
    per = pd.concat([e1.table3(x, PRED[:3]).assign(setting=s, placement=pl) for (s, pl), x in p.groupby(["setting", "placement"])], ignore_index=True)
    write(per, E, "table3_by_setting.csv")
    with patched(e1, PRED=PRED):
        g, ch = e1.hb2(m)
    write(g, E, "hb2_groups.csv")
    write(ch, E, "hb2_chosen.csv")
    hv = pd.DataFrame([{"estimator": n, "mean HV ratio on measured p95": g[f"hv_{c}"].mean(),
                        "groups where latsim-C is higher": f"{(g.hv_latsim_C > g[f'hv_{c}'] + 1e-12).sum()}/14",
                        "chosen plans > 20% slower than predicted (mean over groups)": g[f"slower20_{c}"].mean()} for c, n in PRED])
    write(hv, E, "hb2_summary.csv")
    t = terciles(m)
    write(t, E, "overlap_terciles.csv")
    src = "results/v2/liu2/R1/"
    L = ["## Registered verdict", "",
         f"- **L4 {'HOLDS' if holds else 'FAILS'}**: latsim-C minus latsim-B, share within 10% on the {len(d)} primary pairs: {100 * d.mean():+.1f} points, "
         f"95% bootstrap interval [{100 * lo:+.1f}, {100 * hi:+.1f}] (rule: lower end above 0).", "",
         "## Calibration factors", ""] + md_table(f, src + "factors.csv", "{:.4f}")
    for n, _ in sets:
        L += [f"## Table 3 on {n}", ""] + md_table(tab[tab.test_set == n].drop(columns="test_set"), src + "table3.csv")
    L += ["## By setting and placement (primary pairs)", ""] + md_table(per, src + "table3_by_setting.csv")
    L += ["## Fronts chosen with each estimate (14 HB2 groups)", ""] + md_table(hv, src + "hb2_summary.csv")
    L += ["## Terciles of measured overlap (shared primary pairs)", ""] + md_table(t, src + "overlap_terciles.csv")
    L += ["## Caveats", "", "- One factor per (family, placement) cannot change a front chosen inside one (setting, placement, K) group, so latsim-C's "
          "HB2 fronts equal latsim-B's by construction; only the share of slower plans can change.",
          "- P5's shared HotpotQA runs are all_small and all_large only, so they carry no information on two busy models.",
          "- No P5 run uses the 10-agent workflow or the three-tier space; the first uses the placement median, the second the math group."]
    summary(E, "R1: latsim-C, calibrated on fit data only", L)


if __name__ == "__main__":
    main()

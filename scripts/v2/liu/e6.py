"""E6 (prereg-liu-v1, descriptive): latsim's error by measured overlap, shared placement. Needs E1's pairs.csv.gz.

    third_party/.venvs/main/bin/python -m scripts.v2.liu.e6
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scripts.v2.liu.common import ROOT, V2, md_table, read, require_tag, run_jobs, summary, write

E = "E6"


def busy(calls: pd.DataFrame, small: str) -> dict:
    """One timed run: omega = share of its span with at least two models busy; u_small, u_other = busy share of the small
    model and of all other models together (request intervals merged as in scripts/h4_fit.py)."""
    from scripts.h4_fit import intersect, length, merge
    span = calls.request_end_s.max() - calls.request_start_s.min()
    iv = {m: merge(list(zip(g.request_start_s, g.request_end_s))) for m, g in calls.groupby("model")}
    both = []
    ms = sorted(iv)
    for i, a in enumerate(ms):
        for b in ms[i + 1:]:
            both += intersect(iv[a], iv[b])
    other = [x for m in ms if m != small for x in iv[m]]
    return {"omega": length(merge(both)) / span if both else 0.0, "u_small": length(iv[small]) / span if small in iv else 0.0,
            "u_other": length(merge(other)) / span if other else 0.0, "models": len(ms)}


def job(s: str, plans: list) -> list:
    from agentqo.latsim.budget import load_probes
    small = load_probes(s).model
    small = next(m for (a, t), m in small.items() if t == 0)
    base = next(d for d in (V2 / "X1" / s / "shared", V2 / "X1_vmB" / s / "shared") if d.exists())
    out = []
    for p in plans:
        fs = sorted(base.glob(f"calls_{p}_r[0-9].csv"))
        assert fs, (s, p)
        r = [busy(pd.read_csv(f), small) for f in fs]
        out.append({"setting": s, "plan": p, **{k: float(np.mean([x[k] for x in r])) for k in r[0]}})
    return out


def errors(x: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for k, g in x.groupby(by, observed=True):
        for c, n in (("latsim", "latsim"), ("latsim_B", "latsim-B")):
            e = g[f"{c}_p95"] / g.meas_p95 - 1
            rows.append({"group": k, "range": f"{g[by.removeprefix('t_')].min():.2f}-{g[by.removeprefix('t_')].max():.2f}" if by.startswith("t_") else "",
                         "predictor": n, "pairs": len(g), "within 10%": (e.abs() <= .1).mean(), "within 20%": (e.abs() <= .2).mean(),
                         "MAPE": e.abs().mean(), "signed error, mean": e.mean(), "signed error, median": e.median()})
    return pd.DataFrame(rows)


def main():
    require_tag()
    m = read("E1", "pairs.csv.gz")
    m = m[m.primary & (m.placement == "shared")]
    o = pd.DataFrame([r for x, _ in run_jobs(job, [(s, list(g.plan)) for s, g in m.groupby("setting")]) for r in x])
    m = m.merge(o, on=["setting", "plan"], validate="1:1")
    mix = m[m.models > 1].copy()
    for c in ("omega", "u_other", "u_small"):
        mix[f"t_{c}"] = pd.qcut(mix[c], 3, labels=["low", "middle", "high"])
    write(m, E, "pairs.csv")
    L = [f"{len(m)} shared primary pairs: {len(mix)} with two or more models, {len(m) - len(mix)} with one (no overlap; not in the terciles).", ""]
    for c, n in (("omega", "measured overlap omega"), ("u_other", "busy fraction of the larger model(s)"), ("u_small", "busy fraction of the small model")):
        t = errors(mix, f"t_{c}")
        write(t, E, f"by_{c}.csv")
        L += [f"## Terciles of the {n}", ""] + md_table(t, f"results/v2/liu/E6/by_{c}.csv")
    one = errors(m.assign(models=np.where(m.models > 1, "two or more models", "one model")), "models").drop(columns="range")
    write(one, E, "by_models.csv")
    L += ["## One model against several", ""] + md_table(one, "results/v2/liu/E6/by_models.csv")
    t = errors(mix.assign(cell=mix.setting + " / " + mix.t_omega.astype(str)), "cell").drop(columns="range")
    write(t, E, "by_setting_omega.csv")
    L += ["## By setting and omega tercile", ""] + md_table(t, "results/v2/liu/E6/by_setting_omega.csv")
    L += ["## Caveats", "", "- omega and the busy fractions come from the request times of the timed runs, mean of their repeats; the span is "
          "first request start to last request end.", "- With three models, omega is the share of time at least two are busy."]
    summary(E, "E6: latsim's error by overlap (descriptive)", L)


if __name__ == "__main__":
    main()

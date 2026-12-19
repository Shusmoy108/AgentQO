#!/usr/bin/env python3
"""W1 (fairness log 177): joint (plan, placement) front vs the separate-GPU front, X1 K=16, the 6 settings with both
placements. Node outputs only.  third_party/.venvs/main/bin/python scripts/v2/w1_gpu_front.py [--gpus needed]
--gpus needed (fairness log 183): separate charges the models a plan uses (1 or 2 GPUs); outputs get the suffix _gpusneeded,
with the mixed-plan count and the single-model p95 check (w1_single_model_p95_gpusneeded.csv)."""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.metrics.cost_model import load_prices, measured_throughput_costs  # noqa: E402
from agentqo.search.ground_truth import hv3, pareto_mask  # noqa: E402
from agentqo.baselines.metrics import REF  # noqa: E402

OUT = ROOT / "results/v2/review"
ap = argparse.ArgumentParser()
ap.add_argument("--gpus", choices=["reserved", "needed"], default="reserved")
GPUS = ap.parse_args().gpus
SUF = "" if GPUS == "reserved" else "_gpusneeded"
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
both = sorted(s for s, g in cov.groupby("setting") if set(g.placement) == {"separate", "shared"})
assert len(both) == 6, both
rate = load_prices(ROOT / "configs/v2_prices.yaml")["gpu_hour_usd"]
rows, fronts, single = [], [], []
for s in both:
    summ = pd.concat([pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary])
    summ = summ[summ.k == 16]
    ev = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet")
    n_models = ev.drop_duplicates("plan").set_index("plan").genome.map(lambda g: len(set(g)))
    gpu = pd.DataFrame(measured_throughput_costs(summ.to_dict("records"), rate, GPUS, n_models.to_dict())
                       ).set_index(["plan", "placement"]).gpu_usd_throughput
    p95 = summ.groupby(["plan", "placement"]).p95_s.mean()
    if GPUS == "needed":   # task 3: single-model plans, separate vs shared p95, repeat ranges
        rep = summ.groupby(["plan", "placement"]).p95_s.agg(["min", "max", "mean"])
        for pl in n_models[n_models == 1].index:
            a, b = rep.loc[(pl, "separate")], rep.loc[(pl, "shared")]
            single.append({"setting": s, "plan": pl, "sep_mean": a["mean"], "sep_min": a["min"], "sep_max": a["max"],
                           "shared_mean": b["mean"], "shared_min": b["min"], "shared_max": b["max"],
                           "diff_sep_minus_shared": a["mean"] - b["mean"], "repeat_spread_max": max(a["max"] - a["min"], b["max"] - b["min"]),
                           "ranges_overlap": bool(a["min"] <= b["max"] and b["min"] <= a["max"])})
    ev = ev[ev.split == "eval"].groupby("plan").agg(acc=("correct", "mean"), api=("cost_usd", "mean"))
    d = pd.DataFrame({"gpu": gpu, "p95": p95}).reset_index()
    assert d.groupby("plan").placement.nunique().eq(2).all() and d.plan.isin(ev.index).all(), s
    d = d.join(ev, on="plan")
    row = {"setting": s, "plans": d.plan.nunique()}
    for name in ("gpu", "api"):
        c, l, a = d[name].to_numpy(), d.p95.to_numpy(), d.acc.to_numpy()
        on = pareto_mask(pd.DataFrame({"c": c, "l": l, "a": -a}).to_numpy())
        sep = (d.placement == "separate").to_numpy()
        cmax, lmax = REF * c.max(), REF * l.max()
        hv_all = hv3(a, c, l, cmax, lmax)
        shared_on = d[on & ~sep].plan.tolist()
        if GPUS == "needed":
            row[f"{name}_mixed_shared_on_front"] = int(sum(n_models[p] > 1 for p in shared_on))
        row |= {f"{name}_joint_front": int(on.sum()), f"{name}_shared_on_front": len(shared_on),
                f"{name}_hv_sep_over_joint": hv3(a[sep], c[sep], l[sep], cmax, lmax) / hv_all,
                f"{name}_shared_plans": ";".join(sorted(shared_on))}
        fronts += [{"setting": s, "pricing": name, **r} for r in d[on].to_dict("records")]
    rows.append(row)
r = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
r.to_csv(OUT / f"w1_gpu_front{SUF}.csv", index=False)
pd.DataFrame(fronts).to_csv(OUT / f"w1_joint_fronts{SUF}.csv", index=False)
if single:
    sm = pd.DataFrame(single)
    sm.to_csv(OUT / f"w1_single_model_p95{SUF}.csv", index=False)
    print(sm.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
print(r.drop(columns=["gpu_shared_plans", "api_shared_plans"]).to_string(index=False, float_format=lambda v: f"{v:.4f}"))
for s, p in zip(r.setting, r.gpu_shared_plans):
    print(f"{s}: shared pairs on the GPU-time joint front: {p or 'none'}")
n = int((r.gpu_shared_on_front > 0).sum())
print(f"W1 (gpus={GPUS}): the joint front differs from the separate-GPU front in {n} of {len(r)} settings (GPU-time pricing); "
      f"token pricing: {int((r.api_shared_on_front > 0).sum())} of {len(r)}")

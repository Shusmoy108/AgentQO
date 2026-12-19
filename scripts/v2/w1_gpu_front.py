#!/usr/bin/env python3
"""W1 (fairness log 177): joint (plan, placement) front vs the separate-GPU front, X1 K=16, the 6 settings with both
placements. Node outputs only.  third_party/.venvs/main/bin/python scripts/v2/w1_gpu_front.py"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.metrics.cost_model import load_prices, measured_throughput_costs  # noqa: E402
from agentqo.search.ground_truth import hv3, pareto_mask  # noqa: E402
from agentqo.baselines.metrics import REF  # noqa: E402

OUT = ROOT / "results/v2/review"
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
both = sorted(s for s, g in cov.groupby("setting") if set(g.placement) == {"separate", "shared"})
assert len(both) == 6, both
rate = load_prices(ROOT / "configs/v2_prices.yaml")["gpu_hour_usd"]
rows, fronts = [], []
for s in both:
    summ = pd.concat([pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary])
    summ = summ[summ.k == 16]
    gpu = pd.DataFrame(measured_throughput_costs(summ.to_dict("records"), rate)).set_index(["plan", "placement"]).gpu_usd_throughput
    p95 = summ.groupby(["plan", "placement"]).p95_s.mean()
    ev = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet")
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
        row |= {f"{name}_joint_front": int(on.sum()), f"{name}_shared_on_front": len(shared_on),
                f"{name}_hv_sep_over_joint": hv3(a[sep], c[sep], l[sep], cmax, lmax) / hv_all,
                f"{name}_shared_plans": ";".join(sorted(shared_on))}
        fronts += [{"setting": s, "pricing": name, **r} for r in d[on].to_dict("records")]
    rows.append(row)
r = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
r.to_csv(OUT / "w1_gpu_front.csv", index=False)
pd.DataFrame(fronts).to_csv(OUT / "w1_joint_fronts.csv", index=False)
print(r.drop(columns=["gpu_shared_plans", "api_shared_plans"]).to_string(index=False, float_format=lambda v: f"{v:.4f}"))
for s, p in zip(r.setting, r.gpu_shared_plans):
    print(f"{s}: shared pairs on the GPU-time joint front: {p or 'none'}")
n = int((r.gpu_shared_on_front > 0).sum())
print(f"W1: the joint front differs from the separate-GPU front in {n} of {len(r)} settings (GPU-time pricing); "
      f"token pricing: {int((r.api_shared_on_front > 0).sum())} of {len(r)}")

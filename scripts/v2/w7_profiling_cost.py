#!/usr/bin/env python3
"""W7 (fairness log 179): H100 GPU-hours of latsim's inputs per model pair (measurement wall time x GPUs reserved).
third_party/.venvs/main/bin/python scripts/v2/w7_profiling_cost.py"""
import glob
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.latsim.fit import FAMILIES  # noqa: E402
from agentqo.metrics.cost_model import GPUS_RESERVED  # noqa: E402

V2, OUT = ROOT / "results/v2", ROOT / "results/v2/review"
pair_of = {frozenset(m): p for p, m in FAMILIES.items()}
gpus = lambda config: GPUS_RESERVED["shared_mps" if config.startswith("shared_mps") else config.split("_")[0]]  # noqa: E731
rows = []
for f in sorted(glob.glob(str(V2 / "P5/*/placement_summary.csv"))):          # P5 runs, every K
    d = Path(f).parent
    pair = pair_of[frozenset(pd.read_csv(d / "placement_calls.csv", usecols=["model"]).model.unique())]
    s = pd.read_csv(f)
    sec = (s.n / s.throughput_per_s * s.placement.map(GPUS_RESERVED)).sum()
    rows.append({"pair": pair, "source": f"P5/{d.name}", "kind": "P5", "used_by_fit": True, "runs": len(s), "gpu_s": sec})
grids = [(p, g) for p in ("g2_8", "q15_7", "q3_14") for g in sorted((V2 / "P5/h4grid" / p).iterdir()) if g.name != "fit"]
grids += [("phi", g) for g in sorted((V2 / "X1c/phi").iterdir()) if g.name != "fit"]
for pair, g in grids:                                                          # interference grids: per level
    lv = []
    for f in sorted(g.glob("placement_*.csv")):
        if f.stem.endswith("_requests"):
            continue
        s = pd.read_csv(f).drop_duplicates(["config", "concurrency"])
        lv += [(c, w) for c, w in zip(s.config, s.wall_s)]
    rows.append({"pair": pair, "source": str(g.relative_to(V2)), "kind": "grid", "used_by_fit": not g.name.startswith("superseded"),
                 "runs": len(lv), "gpu_s": sum(w * gpus(c) for c, w in lv)})
s = pd.read_csv(V2 / "X1c/a16_three_model/shared/placement_summary.csv")       # rev2 only; 3 models on 2 GPUs
rows.append({"pair": "a16_three_model", "source": "X1c/a16_three_model/shared", "kind": "P5-like", "used_by_fit": "rev2 only",
             "runs": len(s), "gpu_s": (s.n / s.throughput_per_s * 2).sum()})
r = pd.DataFrame(rows)
r["gpu_h"] = r.gpu_s / 3600
OUT.mkdir(parents=True, exist_ok=True)
r.to_csv(OUT / "w7_profiling_cost.csv", index=False)
print(r.drop(columns="gpu_s").to_string(index=False, float_format=lambda v: f"{v:.3f}"))
used = r[r.used_by_fit.astype(str) == "True"]
per = used.pivot_table(index="pair", columns="kind", values="gpu_h", aggfunc="sum", fill_value=0)
per["total"] = per.sum(axis=1)
print(per.to_string(float_format=lambda v: f"{v:.3f}"))
print(f"W7: {per.total.sum():.2f} H100 GPU-hours of measurement in latsim's inputs ({len(per)} pairs, "
      f"{per.total.min():.2f}-{per.total.max():.2f} per pair); superseded "
      f"{r[r.used_by_fit.astype(str) == 'False'].gpu_h.sum():.2f}; A16 (rev2 only) {r[r.kind == 'P5-like'].gpu_h.sum():.2f}")

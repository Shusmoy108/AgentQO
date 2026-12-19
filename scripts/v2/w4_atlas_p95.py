#!/usr/bin/env python3
"""W4 (fairness log 181): Atlas's own p95 estimate on the 938 X1 pairs, Table 3 metrics.
third_party/.venvs/main/bin/python scripts/v2/w4_atlas_p95.py"""
import glob
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.latsim.compare import group_metrics  # noqa: E402

OUT = ROOT / "results/v2/review"
lt = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(ROOT / "results/v2/B/tables/*_latency.parquet"))))
lt = lt[(lt.flag == "measured") & (lt.k == 16) & lt.placement.isin(["separate", "shared"])]
assert len(lt) == 938, len(lt)
at = pd.read_csv(ROOT / "results/v2/B/raw/atlas/latency_estimates.csv")
d = lt.merge(at, on=["setting", "plan"], how="left")
assert len(d) == 938
rows = []
for key, g in [(("ALL", "all"), d)] + list(d.groupby(["setting", "placement"])):
    row = {"setting": key[0], "placement": key[1], "pairs": len(g)}
    for name, col in (("atlas_p95", "atlas_p95_s"), ("latsim_frozen", "latsim_frozen_p95")):
        for k, v in group_metrics(g[col].to_numpy(float), g.measured_p95.to_numpy(float)).items():
            row[f"{name}_{k}"] = v
    rows.append(row)
r = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
r.to_csv(OUT / "w4_atlas_p95.csv", index=False)
print(r.to_string(index=False, float_format=lambda v: f"{v:.3f}"))

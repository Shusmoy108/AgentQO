"""Recompute every placement_summary.csv and placement_calls.csv of results/v2 from its run_*.csv / calls_*.csv records,
with scripts/v2/run_placement.py's own aggregation (its lines after the run loop; same pct from scripts/h4_fit.py and the
same agentqo.metrics.io read_csv / write_csv), in place; `git status` then shows any file that changes (fairness log 157,
provenance row 6: Table P5, the MPS results and the placement summaries latsim and P6 read). Run order of the runs = the
row order of the existing summary. Node only, in a provenance worktree.

    python scripts/baselines/resummarize.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from agentqo.metrics.io import read_csv, write_csv  # noqa: E402
from scripts.h4_fit import pct  # noqa: E402

n = 0
for f in sorted(ROOT.glob("results/v2/**/placement_summary.csv")):
    out = f.parent
    runs = [(r["plan"], r["repeat"]) for r in read_csv(f)]
    if not all((out / f"run_{a}_r{b}.csv").exists() for a, b in runs):
        print(f"SKIP {out}: run files missing")
        continue
    summary, all_calls = [], []
    for name, repeat in runs:   # as run_placement.py main(), after the run loop
        rows = read_csv(out / f"run_{name}_r{repeat}.csv")
        all_calls += read_csv(out / f"calls_{name}_r{repeat}.csv")
        lat = [float(r["latency_s"]) for r in rows]
        wall = float(rows[0]["wall_s"])
        summary.append({"plan": name, "placement": rows[0]["placement"], "k": int(rows[0]["k"]), "repeat": int(repeat),
                        "n": len(rows), "p50_s": pct(lat, .5), "p95_s": pct(lat, .95), "p99_s": pct(lat, .99),
                        "throughput_per_s": len(rows) / wall if wall else float("nan"),
                        "accuracy": float(np.mean([float(r["correct"]) for r in rows]))})
    write_csv(out / "placement_summary.csv", summary)
    if (out / "placement_calls.csv").exists():
        write_csv(out / "placement_calls.csv", all_calls)
    n += 1
print(f"recomputed {n} placement summaries")

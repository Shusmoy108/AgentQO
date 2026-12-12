"""Health check of the full run (selection columns only; prints no new-problem result).

    python3 scripts/split_confirmation/health.py [SEED ...]     # default: every finished seed
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "results" / "split_confirmation"
files = sorted(f for f in (D / "raw_parts").glob("*/s*.csv") if re.fullmatch(r"s\d+\.csv", f.name)
               and (len(sys.argv) < 2 or f.stem[1:] in sys.argv[1:]))
d = pd.concat([pd.read_csv(f, keep_default_na=False) for f in files], ignore_index=True)
log = (D / "run.log").read_text()
ok = d[d.na.astype(str) == "False"].copy()
for c in ("cells_A", "cells_B", "cells_total", "budget_cells"):
    ok[c] = ok[c].astype(float)
full, sp = ok[ok.arm == "AQ-full"], ok[ok.arm == "AQ-split"]
caps = {"AQ-full total <= B": (full.cells_total <= full.budget_cells).all(),
        "AQ-split A <= 0.6B": (sp.cells_A <= (0.6 * sp.budget_cells).astype(int)).all(),
        "AQ-split B <= 0.4B": (sp.cells_B <= (0.4 * sp.budget_cells).astype(int)).all(),
        "AQ-split total <= B": (sp.cells_total <= sp.budget_cells).all()}
print(f"jobs {len(files)} ({d.setting.nunique()} settings), rows {len(d)}, ERROR lines in log {log.count(' ERROR ')}")
print("caps held in every row:", all(caps.values()), {k: bool(v) for k, v in caps.items()})
na = d[d.na.astype(str) == "True"].groupby(["setting", "budget", "arm"]).size()
print("not applicable rows:", dict(na) if len(na) else "none")
ok["kind"] = ["all-large" if p == ("all_xl" if r == "xl" else "all_large") else "all-small" if p == "all_small" else "other"
              for p, r in zip(ok.pick, ok.ref)]
print("picks per arm (primary reference):")
print(ok[ok.ref == "large"].groupby(["budget", "arm"]).kind.value_counts().unstack(fill_value=0).to_string())
print("AQ-split stop reasons:", dict(sp[sp.ref == "large"].stop.value_counts()))

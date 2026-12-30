"""latsim-C (prereg/liu_round2_v1.md, R1): latsim-B's p95 times one constant per (workflow family, placement), the median of
measured / predicted p95 over the P5 whole-plan runs, latsim's own fit data. X1 and X1b are never read here."""
from __future__ import annotations

from typing import Dict, Tuple

import pandas as pd

MIN_RUNS = 10
FAMILIES = ("math", "hotpot", "agents10", "code")


def family(setting: str) -> str:
    """The paper's four workflows. Isolated HotpotQA is a version of the two-hop chain; three tiers do not change the chain."""
    return "hotpot" if setting.startswith("hotpot") else "agents10" if setting.startswith("complex") else \
        "code" if setting.startswith("code") else "math"


def factors(runs: pd.DataFrame) -> pd.DataFrame:
    """runs: one row per P5 run (family, placement, ratio = measured / predicted p95). One row per (family, placement): its
    run count, whether the group or every run of the placement gives the median, and c."""
    out = []
    for pl, g in runs.groupby("placement"):
        for f in FAMILIES:
            own = g[g.family == f]
            use = own if len(own) >= MIN_RUNS else g
            out.append({"family": f, "placement": pl, "p5_runs": len(own), "median_over": "group" if use is own else "placement",
                        "runs_used": len(use), "c": float(use.ratio.median())})
    return pd.DataFrame(out)


def lookup(f: pd.DataFrame) -> Dict[Tuple[str, str], float]:
    return {(a, b): c for a, b, c in zip(f.family, f.placement, f.c)}


def apply(p95, settings, placements, c: Dict[Tuple[str, str], float]) -> list:
    return [v * c[(family(s), pl)] for v, s, pl in zip(p95, settings, placements)]

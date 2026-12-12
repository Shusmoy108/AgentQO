"""Split confirmation SCORING (prereg/split_confirmation_v1.md): the only code that opens new-problem data. Selection
(agentqo/split_confirm.py) never imports this module.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from agentqo.split_confirm import TABLES, TAU


def load_new(setting: str, plans: List[str], root: Path = TABLES) -> Dict[str, np.ndarray]:
    """New-problem correct and cost, (P, Q_new), rows in the eval table's plan order."""
    df = pd.read_parquet(Path(root) / f"{setting}_new.parquet")
    assert set(df.split) == {"new"}, setting
    m = lambda col: df.pivot(index="plan", columns="task_id", values=col).loc[plans].to_numpy(float)  # noqa: E731
    return {"correct": m("correct"), "cost": m("cost_usd")}


def score(new: Dict[str, np.ndarray], pick: int, ref: int, small: int, tau: float = TAU) -> Dict:
    """Failure: pick's new accuracy more than tau below all-large's. Extra-cost share on new-problem mean costs."""
    acc, usd = new["correct"].mean(1), new["cost"].mean(1)
    return {"new_acc": float(acc[pick]), "new_cost": float(usd[pick]), "failure": bool(acc[pick] < acc[ref] - tau),
            "extra_cost_share": float((usd[pick] - usd[small]) / (usd[ref] - usd[small])),
            "gap_to_ref": float(acc[pick] - acc[ref])}


def deltas(correct_sel: np.ndarray, seen: np.ndarray, p: int, ref: int, new_correct: np.ndarray) -> Dict:
    """Paired differences against all-large: on the selection problems where p was measured (with all-large on the
    same problems), and on the new problems."""
    s = seen[p] & seen[ref]
    return {"d_sel": float((correct_sel[p, s] - correct_sel[ref, s]).mean()),
            "d_new": float((new_correct[p] - new_correct[ref]).mean())}


def cluster_ci(x: np.ndarray, units: np.ndarray, n_boot: int = 10_000, seed: int = 0):
    """Mean of x and its 95% cluster-bootstrap interval, resampling units ((setting, seed) labels)."""
    x, units = np.asarray(x, float), np.asarray(units)
    u, inv = np.unique(units, return_inverse=True)
    s, n = np.bincount(inv, x), np.bincount(inv)
    rng = np.random.default_rng(seed)
    b = rng.integers(0, len(u), (n_boot, len(u)))
    means = s[b].sum(1) / n[b].sum(1)
    return float(x.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

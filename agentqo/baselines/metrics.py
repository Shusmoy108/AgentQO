"""STEP 5 metrics, identical for every method. Everything is scored on the full eval table (true accuracy and cost)."""
from __future__ import annotations

from typing import Dict, Optional, Sequence

import numpy as np

from agentqo.baselines.tables import Table
from agentqo.search.ground_truth import hv2, hv3, pareto_mask

REF = 1.1                                               # registered reference: 1.1 x the costliest plan, accuracy 0
CAPS = (0.3, 0.5, 0.7)
EPS = (0.01, 0.02, 0.05)


def front(t: Table) -> np.ndarray:
    return np.flatnonzero(pareto_mask(np.c_[t.usd, -t.acc]))


def hv_ratio(t: Table, rows: Sequence[int], ref: float = REF) -> float:
    cmax = ref * t.usd.max()
    rows = list(rows)
    return hv2(t.acc[rows], t.usd[rows], cmax) / hv2(t.acc, t.usd, cmax)


def gd_igd(t: Table, rows: Sequence[int]) -> tuple:
    """Mean distance from each recommended plan to the exhaustive front, and the reverse, in (cost / costliest, accuracy)."""
    rows = list(rows)
    if not rows:
        return float("nan"), float("nan")
    X = np.c_[t.usd / t.usd.max(), t.acc]
    D = np.sqrt(((X[rows][:, None] - X[front(t)][None]) ** 2).sum(-1))
    return float(D.min(1).mean()), float(D.min(0).mean())


def hv3_ratio(acc, usd, lat, rows, cmax: float, lmax: float) -> float:
    rows = list(rows)
    return hv3(acc[rows], usd[rows], lat[rows], cmax, lmax) / hv3(acc, usd, lat, cmax, lmax)


def constrained(t: Table, rows: Sequence[int], est: Sequence[float], eps: float) -> Dict[str, float]:
    """SCOPE-style: the cheapest recommended plan the method believes keeps (1 - eps) of all_large's accuracy
    (all_large itself if it believes none does)."""
    thr = (1 - eps) * t.acc[t.all_large]
    ok = [r for r, a in zip(rows, est) if a >= thr - 1e-12]
    pick = min(ok, key=lambda r: (t.usd[r], t.plans[r])) if ok else t.all_large
    best = t.usd[t.acc >= thr - 1e-12].min()
    return {"pick": pick, "feasible": bool(t.acc[pick] >= thr - 1e-12), "cost_gap": float(t.usd[pick] / best)}


def cap_usd(t: Table, c: float) -> float:
    lo, hi = t.usd[t.all_small], t.usd[t.all_large]
    return float(lo + c * (hi - lo))


def best_under(t: Table, rows: Sequence[int], cap: float) -> Optional[int]:
    """Highest eval accuracy with cost <= cap; ties: lower cost, then name."""
    ok = [r for r in rows if t.usd[r] <= cap]
    return min(ok, key=lambda r: (-t.acc[r], t.usd[r], t.plans[r])) if ok else None


def new_regret(t: Table, pick: Optional[int], cap: float) -> float:
    """Accuracy lost on the new problems against the best plan (on the new problems) within the cap; no pick = all_small."""
    best = t.new_acc[t.usd <= cap].max()
    return float(best - t.new_acc[t.all_small if pick is None else pick])


def uv_topk(t: Table, k: int, gain: np.ndarray) -> int:
    """Plan upgrading (small -> large) the k agents with the largest gain; ties in workflow order."""
    g = np.zeros(t.n, dtype=int)
    g[np.argsort(-np.asarray(gain), kind="stable")[:k]] = 1
    return t.row(g)


def bootstrap(x: np.ndarray, n: int = 10000, seed: int = 0) -> tuple:
    """x: (settings, seeds) values. 95% CI of the mean, resampling settings, then seeds within each drawn setting."""
    x = np.atleast_2d(np.asarray(x, float))
    rng = np.random.default_rng(seed)
    S, R = x.shape
    out = np.empty(n)
    for b in range(0, n, 500):
        m = min(500, n - b)
        s = rng.integers(0, S, (m, S))
        r = rng.integers(0, R, (m, S, R))
        out[b:b + m] = x[s[..., None], r].mean((1, 2))
    return tuple(np.percentile(out, [2.5, 97.5]))

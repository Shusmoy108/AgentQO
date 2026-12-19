"""AgentQO as frozen in prereg/agentqo_frozen_config.yaml, charging EVERY plan x problem evaluation. No label data.

1. half of the budget (share): all_small, every single upgrade (UV, n+1 runs) and the pairs of the top-m single
   upgrades, all on the same q1 randomly drawn eval problems (paired);
2. pairwise-corrected additive surrogate from those runs; NSGA-II on it;
3. the rest: check candidate plans in surrogate-front order on 25, 75, 225, ... problems (successive-halving
   schedule); a candidate is dropped as soon as a plan that costs no more is good enough (the 95% upper bound of the
   candidate's paired accuracy gain over it is at most tau). Unused budget goes to the next candidate.
The answer is the set of checked plans that no other checked plan beats on (observed cost, observed accuracy).
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import yaml

from agentqo.baselines import evallog
from agentqo.baselines.tables import ROOT, Table
from agentqo.search.ground_truth import pareto_mask
from agentqo.search.methods import HP, nsga2, pick

CONFIG = yaml.safe_load((ROOT / "prereg" / "agentqo_frozen_config.yaml").read_text())
assert {k: HP[k] for k in ("pop", "generations", "crossover", "mutation")} == CONFIG["nsga2"]


class Evaluator:
    """Budget accounting: each distinct (plan, problem) cell costs 1; a repeat is free. The only view of the table."""

    def __init__(self, t: Table, budget: int):
        self._t, self.left, self.budget = t, int(budget), int(budget)
        self.seen = np.zeros((t.P, t.Q), bool)

    def run(self, row: int, cols: np.ndarray) -> None:
        new = np.asarray(cols)[~self.seen[row, cols]]
        if len(new) > self.left:
            raise RuntimeError("budget exceeded")
        self.seen[row, new] = True
        self.left -= len(new)
        if evallog.enabled():                   # DEP2 log (fairness log 200); nothing when AGENTQO_EVAL_LOG is unset
            for c in new:
                evallog.add(evallog.LABEL[0], self._t.plans[row], c, "agentqo:Evaluator.run")

    def observed(self, row: int):
        m = self.seen[row]
        return float(self._t.correct[row, m].mean()), float(self._t.cost[row, m].mean())

    def paired(self, a: int, b: int) -> np.ndarray:
        m = self.seen[a] & self.seen[b]
        return self._t.correct[a, m] - self._t.correct[b, m]

    @property
    def spent(self) -> int:
        return int(self.seen.sum())

    @property
    def usd(self) -> float:
        return float(self._t.cost[self.seen].sum())


def good_enough(d: np.ndarray, tau: float) -> bool:
    """True if the paired gain d is at most tau with 95% confidence (an sd of 0 counts as 0.5, as in H5c-b2)."""
    sd = d.std(ddof=1) or 0.5
    return d.mean() + 1.96 * sd / np.sqrt(len(d)) <= tau


def setup_plans(t: Table) -> int:
    return 1 + t.n * (len(t.tiers) - 1) + CONFIG["pairs_top_m"] * (CONFIG["pairs_top_m"] - 1) // 2


def natural_budget(t: Table) -> int:
    """Setup on every eval problem, and as much again for checking."""
    return int(round(setup_plans(t) * t.Q / CONFIG["setup_share"]))


def agentqo(t: Table, budget: int, seed: int) -> Dict:
    cfg, n, T = CONFIG, t.n, len(t.tiers)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(t.Q)
    ev = Evaluator(t, budget)
    opts = [(i, k) for i in range(n) for k in range(1, T)]
    q1 = min(t.Q, int(budget * cfg["setup_share"]) // setup_plans(t))
    if q1 < 1:
        return {"rows": [], "est": [], "evals": 0, "usd": 0.0}

    def genome(*ups):
        g = np.zeros(n, dtype=np.int64)
        for i, k in ups:
            g[i] = k
        return g

    def setup(*ups):
        r = t.row(genome(*ups))
        ev.run(r, perm[:q1])
        return np.array(ev.observed(r))
    base = setup()
    single = {o: setup(o) - base for o in opts}                        # (accuracy gain = UV, extra cost)
    top = sorted(opts, key=lambda o: (-single[o][0], o))[: cfg["pairs_top_m"]]
    pair = {(a, b): setup(a, b) - base - single[a] - single[b] for a, b in combinations(top, 2) if a[0] != b[0]}

    def objectives(G):
        G = np.asarray(G)
        y = np.tile(base, (len(G), 1))
        for (i, k), d in single.items():
            y += d * (G[:, i] == k)[:, None]
        for ((i, k), (j, m)), d in pair.items():
            y[:, 0] += d[0] * ((G[:, i] == k) & (G[:, j] == m))
        return np.c_[y[:, 1], -np.clip(y[:, 0], 0, 1)]
    G, F = nsga2(np.full(n, T), objectives, rng, cfg["nsga2"]["generations"])
    order = [t.row(G[i]) for i in pick(F, len(F))]

    least = cfg["min_candidates"]
    cap = t.Q if ev.left // t.Q >= least else max(1, ev.left // least)
    rounds = [r for r in (cfg["rounds_first"] * cfg["rounds_factor"] ** i for i in range(9)) if r < cap] + [cap]
    checked: List[int] = [int(r) for r in np.flatnonzero(ev.seen.any(1))]
    dropped = set()

    def beaten(c):
        usd = ev.observed(c)[1]
        for q in checked:
            if q != c and q not in dropped and ev.observed(q)[1] <= usd:
                d = ev.paired(c, q)
                if len(d) >= cfg["rounds_first"] and good_enough(d, cfg["tau"]):
                    return True
        return False
    for c in order:
        if ev.left <= 0:
            break
        for r in rounds:
            todo = perm[:r][~ev.seen[c, perm[:r]]]
            if len(todo) == 0:
                continue
            ev.run(c, todo[: ev.left])
            if c not in checked:
                checked.append(c)
            if beaten(c):
                dropped.add(c)
                break
            if ev.left <= 0:
                break
    counts = ev.seen.sum(1)
    floor = min(cfg["rounds_first"], counts.max())
    cand = [r for r in checked if r not in dropped and counts[r] >= floor]
    obs = np.array([ev.observed(r) for r in cand])
    keep = pareto_mask(np.c_[obs[:, 1], -obs[:, 0]])
    rows = [r for r, k in zip(cand, keep) if k]
    return {"rows": rows, "est": [float(a) for a, k in zip(obs[:, 0], keep) if k], "evals": ev.spent, "usd": ev.usd}


def split_confirm(t: Table, rows: List[int], cap_usd: float, seed: int, tau: Optional[float] = None) -> Optional[int]:
    """Most accurate plan costing at most cap_usd: shortlist on a random half of the eval problems (within tau of the
    best), choose on the other half. Ties: higher accuracy, lower cost, plan name."""
    tau = CONFIG["tau"] if tau is None else tau
    rows = [r for r in rows if t.usd[r] <= cap_usd]
    if not rows:
        return None
    perm = np.random.default_rng(seed).permutation(t.Q)
    A, B = perm[: t.Q // 2], perm[t.Q // 2:]
    a = {r: t.correct[r, A].mean() for r in rows}
    short = [r for r in rows if a[r] >= max(a.values()) - tau]
    return min(short, key=lambda r: (-t.correct[r, B].mean(), t.usd[r], t.plans[r]))

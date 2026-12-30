"""AQ-L, AQ-L-LCB and AQ-U (prereg/liu_review_v1.md, E2): latency-aware retention before pruning, and cautious deployment.

Frozen AgentQO's setup runs, corrected estimates, budget split and evaluator are used BY IMPORT: setup() runs
agentqo_method.agentqo itself and stops it at the point where it would call NSGA-II, taking the evaluator and the objective
function it built. Nothing in agentqo_method.py is edited or copied.

AQ-L's candidates are (plan, placement) pairs: the estimated three-objective front (corrected accuracy, predicted GPU cost,
predicted p95), plus the most accurate pair of each quartile of predicted p95. Accuracy does not depend on the placement, so
an evaluation of a plan counts for both of its pairs and is charged once.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Dict, List, Optional, Tuple

import numpy as np

import agentqo.baselines.agentqo_method as AM
from agentqo.baselines.tables import Table
from agentqo.search.ground_truth import pareto_mask

Z = 1.645


class _SetupDone(Exception):
    pass


@contextmanager
def patched(obj, **kw):
    """Replace attributes of a module for the duration of a call (the module's file is not touched)."""
    old = {k: getattr(obj, k) for k in kw}
    for k, v in kw.items():
        setattr(obj, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(obj, k, v)


@contextmanager
def recorded():
    """Frozen AgentQO's Evaluator, recorded so that the cells it paid for can be read after the call."""
    box: Dict = {}

    class Rec(AM.Evaluator):
        def __init__(self, *a):
            super().__init__(*a)
            box["ev"] = self
    with patched(AM, Evaluator=Rec):
        yield box


def setup(t: Table, budget: int, seed: int):
    """(evaluator after the setup half, estimated accuracy of every plan, problem order), or None below the minimum budget."""
    got = {}

    def stop(card, f, rng, gens, *a, **k):
        got["f"] = f
        raise _SetupDone
    with recorded() as box, patched(AM, nsga2=stop):
        try:
            AM.agentqo(t, budget, seed)
            return None
        except _SetupDone:
            pass
    est = -got["f"](t.genomes)[:, 1]
    return box["ev"], est, np.random.default_rng(seed).permutation(t.Q)      # AgentQO's own order (its first draw)


def candidates(est: np.ndarray, cost: np.ndarray, p95: np.ndarray) -> Tuple[List[int], List[int]]:
    """Flat pair indices (plan * placements + placement): (quartile representatives, fastest quartile first; every
    candidate by estimated accuracy). Ties: lower predicted cost, lower predicted p95, index."""
    P, L = p95.shape
    a, c, l = np.repeat(est, L), cost.ravel(), p95.ravel()
    key = lambda i: (-a[i], c[i], l[i], i)  # noqa: E731
    front = np.flatnonzero(pareto_mask(np.c_[-a, c, l]))
    quart = np.searchsorted(np.quantile(l, [.25, .5, .75]), l, side="left")
    reps = [min(np.flatnonzero(quart == q), key=key) for q in range(4) if (quart == q).any()]
    return [int(i) for i in reps], [int(i) for i in sorted(set(front.tolist()) | {int(r) for r in reps}, key=key)]


def aq_l(t: Table, budget: int, seed: int, cost: np.ndarray, p95: np.ndarray, tau: Optional[float] = None) -> Dict:
    """cost, p95: (P, placements) predictions. Returns pairs [(row, placement)], est (observed accuracy), n (problems)."""
    cfg = AM.CONFIG
    tau = cfg["tau"] if tau is None else tau
    empty = {"pairs": [], "est": [], "n": [], "evals": 0, "usd": 0.0, "steps": {}}
    s = setup(t, budget, seed)
    if s is None:
        return empty
    ev, est, perm = s
    n_setup = ev.spent
    L = p95.shape[1]
    c, l = cost.ravel(), p95.ravel()
    reps, order = candidates(est, cost, p95)
    least = cfg["min_candidates"]                                                 # frozen AgentQO's schedule and cap
    cap = t.Q if ev.left // t.Q >= least else max(1, ev.left // least)
    rounds = [r for r in (cfg["rounds_first"] * cfg["rounds_factor"] ** i for i in range(9)) if r < cap] + [cap]
    dropped = set()

    def beaten(i: int) -> bool:
        """A checked, undropped pair that is predicted no dearer and no slower is good enough."""
        for r in np.flatnonzero(ev.seen.any(1)):
            if r == i // L:
                continue
            for q in range(r * L, r * L + L):
                if q not in dropped and c[q] <= c[i] and l[q] <= l[i]:
                    d = ev.paired(i // L, int(r))
                    if len(d) >= cfg["rounds_first"] and AM.good_enough(d, tau):
                        return True
                    break                                                         # same plan, same paired test
        return False

    def check(i: int, upto) -> None:
        for r in upto:
            row = i // L
            todo = perm[:r][~ev.seen[row, perm[:r]]]
            if len(todo) == 0:
                continue
            ev.run(row, todo[: ev.left])
            if beaten(i):
                dropped.add(i)
                return
            if ev.left <= 0:
                return
    for i in reps:
        if ev.left > 0:
            check(i, rounds[:1])
    n_reps = ev.spent - n_setup
    for i in order:
        if ev.left <= 0:
            break
        if i not in dropped:
            check(i, rounds)
    counts = ev.seen.sum(1)
    floor = min(cfg["rounds_first"], counts.max())
    cand = [int(r) * L + k for r in np.flatnonzero(counts >= max(floor, 1)) for k in range(L) if int(r) * L + k not in dropped]
    obs = np.array([ev.observed(i // L)[0] for i in cand])
    keep = pareto_mask(np.c_[-obs, c[cand], l[cand]])
    sel = [i for i, k in zip(cand, keep) if k]
    return {"pairs": [(i // L, i % L) for i in sel], "est": [float(o) for o, k in zip(obs, keep) if k],
            "n": [int(counts[i // L]) for i in sel], "evals": ev.spent, "usd": ev.usd, "seen": ev.seen,
            "steps": {"setup": n_setup, "representatives": n_reps, "checking": ev.spent - n_setup - n_reps,
                      "candidates": len(order), "dropped": len(dropped)}}


def lcb(acc: float, n: int) -> float:
    """Cautious accuracy: a_hat - 1.645 sqrt(p(1-p)/n), p = (x+1)/(n+2)."""
    p = (acc * n + 1) / (n + 2)
    return acc - Z * float(np.sqrt(p * (1 - p) / n))


def joint_placement(est: np.ndarray, rows: List[int], cost: np.ndarray, p95: np.ndarray) -> List[Tuple[int, int]]:
    """Joint selection for a returned plan set: the (plan, placement) pairs not dominated on (estimate, cost, p95)."""
    L = p95.shape[1]
    pr = [(r, k) for r in rows for k in range(L)]
    if not pr:
        return []
    keep = pareto_mask(np.array([[-e, cost[r, k], p95[r, k]] for e, r in zip(est, rows) for k in range(L)]))
    return [p for p, k in zip(pr, keep) if k]

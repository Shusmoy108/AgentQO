"""AQ-R (prereg/liu_round2_v1.md, R2 and R3): AQ-L's search with part of the budget withheld and spent on the returned plans,
and an empirical-Bayes lower bound on accuracy. AQ-L and frozen AgentQO are used by import and not changed."""
from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np
from scipy.stats import beta

import agentqo.baselines.agentqo_latency as AL
import agentqo.baselines.agentqo_method as AM
from agentqo.baselines.tables import Table

RESERVE, ROUND, M_MIN, M_MAX, CLIP = 0.25, 25, 2.0, 200.0, (0.01, 0.99)


def confirm(ev, perm: np.ndarray, rows: Sequence[int], reserve: int) -> int:
    """Spend `reserve` evaluations on `rows` in the given order, 25 problems a turn that the plan has not seen (the method's
    own problem order), cycling until the reserve is used or every plan has seen every problem. Returns the number spent."""
    left, moved = reserve, True
    while left and moved:
        moved = False
        for r in rows:
            todo = perm[~ev.seen[r, perm]][:min(ROUND, left)]
            if len(todo):
                ev.run(r, todo)
                left, moved = left - len(todo), True
    return reserve - left


def strength(mu: np.ndarray, x: np.ndarray, n: np.ndarray) -> float:
    """Prior strength m by moments. If a plan's accuracy is Beta(m mu, m (1 - mu)) then
    E[(x/n - mu)^2] = mu (1 - mu) [rho + (1 - rho) / n] with rho = 1 / (m + 1); rho is solved from the sums over plans.
    No excess over binomial noise (rho <= 0) is an infinite m, so the upper bound. Fewer than 2 plans, or no plan with
    2 evaluations: not estimable, m = 2."""
    mu, x, n = (np.asarray(a, float) for a in (mu, x, n))
    v = mu * (1 - mu)
    den = float((v * (1 - 1 / n)).sum()) if len(n) > 1 else 0.0
    if den <= 0:
        return M_MIN
    rho = float((((x / n - mu) ** 2).sum() - (v / n).sum()) / den)
    return M_MAX if rho <= 0 else float(np.clip(1 / rho - 1, M_MIN, M_MAX))


def eb_lower(x, n, mu, m: float, level: float = 0.05):
    """The `level` quantile of Beta(m mu + x, m (1 - mu) + n - x)."""
    return beta.ppf(level, m * mu + x, m * (1 - mu) + n - x)


def eb_mean(x, n, mu, m: float):
    return (m * mu + x) / (m + n)


def posterior(t: Table, seen: np.ndarray, mu: np.ndarray, setup: np.ndarray) -> Dict:
    """x, n of every plan and the fitted strength. Setup plans are left out of the fit: the estimate was built from their own
    results, so their discrepancy is 0 by construction and says nothing about the estimate's error."""
    n = seen.sum(1)
    x = (t.correct * seen).sum(1)
    fit, every = np.flatnonzero((n > 0) & ~setup), np.flatnonzero(n > 0)
    return {"x": x, "n": n, "m": strength(mu[fit], x[fit], n[fit]), "m_with_setup": strength(mu[every], x[every], n[every]),
            "m_plans": len(fit)}


def aq_r(t: Table, budget: int, seed: int, cost: np.ndarray, p95: np.ndarray, reserve: float = RESERVE) -> Dict:
    """AQ-L with int(reserve x budget) evaluations withheld from checking, then spent on the returned plans, cheapest
    predicted GPU cost first. cost, p95: (P, placements) predictions."""
    R, box, orig = int(reserve * budget), {}, AL.setup

    def setup(*a):
        s = orig(*a)
        if s is not None:
            box.update(ev=s[0], mu=np.clip(s[1], *CLIP), perm=s[2], setup=s[0].seen.any(1).copy())
            s[0].left -= R
        return s
    with AL.patched(AL, setup=setup):
        r = AL.aq_l(t, budget, seed, cost, p95)
    if not box:
        return {**r, "plans": []}
    ev = box["ev"]
    unused = ev.left
    ev.left += R
    best = {}
    for p, k in r["pairs"]:
        best[p] = min(best.get(p, np.inf), cost[p, k])
    rows = sorted(best, key=lambda p: (best[p], p))
    spent = confirm(ev, box["perm"], rows, R)
    return {**r, "plans": rows, "mu": box["mu"], "evals": ev.spent, "usd": ev.usd, "seen": ev.seen,
            "steps": {**r["steps"], "reserve": spent, "unused_checking": unused, "unused_reserve": R - spent},
            **posterior(t, ev.seen, box["mu"], box["setup"])}


def aq_r_tokens(t: Table, budget: int, seed: int, reserve: float = RESERVE) -> Dict:
    """The same on accuracy and token cost, without latency: frozen AgentQO with the reserve withheld when its checking
    starts (at its NSGA-II call), then spent on its returned plans, cheapest predicted token cost first."""
    R, box, orig = int(reserve * budget), {}, AM.nsga2
    with AL.recorded() as rec:
        def nsga2(card, f, rng, gens, *a, **k):
            F = f(np.asarray(t.genomes))
            box.update(mu=np.clip(-F[:, 1], *CLIP), pred_cost=F[:, 0], setup=rec["ev"].seen.any(1).copy())
            rec["ev"].left -= R
            return orig(card, f, rng, gens, *a, **k)
        with AL.patched(AM, nsga2=nsga2):
            r = AM.agentqo(t, budget, seed)
    if not box:
        return {**r, "plans": []}
    ev = rec["ev"]
    ev.left += R
    rows = sorted(r["rows"], key=lambda p: (box["pred_cost"][p], p))
    spent = confirm(ev, np.random.default_rng(seed).permutation(t.Q), rows, R)
    return {**r, "plans": rows, "mu": box["mu"], "evals": ev.spent, "seen": ev.seen, "reserve": spent,
            **posterior(t, ev.seen, box["mu"], box["setup"])}


def pick(t: Table, r: Dict, bound, ref_value: float, d: float, ref: int) -> tuple:
    """(cheapest returned plan by measured token cost with bound(plan) >= ref_value - d, or all-large; fallback?)."""
    usd = lambda p: float(t.cost[p, r["seen"][p]].mean())  # noqa: E731
    ok: List[int] = [p for p in sorted(r["plans"], key=lambda p: (usd(p), p)) if bound(p) >= ref_value - d]
    return (ok[0], False) if ok else (ref, True)

"""Fixed references: all_small, all_large, the structural rule, random search."""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from agentqo.baselines.agentqo_method import Evaluator
from agentqo.baselines.tables import Table, graph
from agentqo.search.ground_truth import pareto_mask


def downstream_reach(g: Dict[str, List[str]]) -> Dict[str, int]:
    out = {}
    for n in reversed(list(g)):
        kids = {m for m, inp in g.items() if n in inp}
        out[n] = kids.union(*(out[k] for k in kids)) if kids else set()
    return {n: len(v) for n, v in out.items()}


def structural_rows(t: Table) -> List[int]:
    """Prefix plans k = 0..n of 'largest downstream reach first' (agentqo.policies.v2_rules.structural_order); with
    three tiers, each prefix at every tier. The rule evaluates nothing."""
    reach = downstream_reach(graph(t.name))
    order = sorted(range(t.n), key=lambda i: (-reach[t.agents[i]], i))
    rows = [t.all_small]
    for tier in range(1, len(t.tiers)):
        for k in range(1, t.n + 1):
            g = np.zeros(t.n, dtype=int)
            g[order[:k]] = tier
            rows.append(t.row(g))
    return rows


def random_search(t: Table, budget: int, seed: int) -> Dict:
    """Uniform plans without replacement, each on every eval problem, while the budget lasts (at least one plan, on as
    many problems as the budget allows)."""
    rng = np.random.default_rng(seed)
    ev = Evaluator(t, budget)
    k = max(1, budget // t.Q)
    rows = [int(r) for r in rng.permutation(t.P)[:k]]
    cols = rng.permutation(t.Q)[: min(t.Q, budget)]
    for r in rows:
        ev.run(r, cols)
    obs = np.array([ev.observed(r) for r in rows])
    keep = pareto_mask(np.c_[obs[:, 1], -obs[:, 0]])
    return {"rows": [r for r, m in zip(rows, keep) if m], "est": [float(a) for a, m in zip(obs[:, 0], keep) if m],
            "evals": ev.spent, "usd": ev.usd}

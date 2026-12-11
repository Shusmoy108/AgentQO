"""Exact Shapley value of each agent's small -> large upgrade, by the textbook definition over all 2^n measured plans.

Label: "Exact Shapley (definition; AgentCARD's code not released)". This is not an AgentCARD implementation.
"""
from __future__ import annotations

from math import factorial
from typing import Callable

import numpy as np

from agentqo.baselines.tables import Table


def shapley(n: int, value: Callable[[int], float]) -> np.ndarray:
    """value(mask) = worth of the coalition whose members are the set bits of mask."""
    phi = np.zeros(n)
    w = [factorial(s) * factorial(n - s - 1) / factorial(n) for s in range(n)]
    for mask in range(1 << n):
        for i in range(n):
            if not mask >> i & 1:
                phi[i] += w[bin(mask).count("1")] * (value(mask | 1 << i) - value(mask))
    return phi


def shapley_agents(t: Table) -> np.ndarray:
    """On the eval split; 3-tier settings use the small/large plans only."""
    v = [t.acc[t.row([m >> i & 1 for i in range(t.n)])] for m in range(1 << t.n)]
    return shapley(t.n, v.__getitem__)

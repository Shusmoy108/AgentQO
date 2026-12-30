"""Frozen AgentQO with one part replaced (prereg/liu_review_v1.md: E3, E5, E7). Each variant runs agentqo_method.agentqo
itself with one module name rebound for the call; everything else, the checking included, is the frozen code."""
from __future__ import annotations

from contextlib import contextmanager
from itertools import combinations
from typing import Dict, List, Sequence, Tuple

import numpy as np

import agentqo.baselines.agentqo_method as AM
import agentqo.split_confirm as SC
from agentqo.baselines.agentqo_latency import patched, recorded
from agentqo.baselines.tables import Table, graph

Opt = Tuple[int, int]                                   # (agent index, tier)


def enum(t: Table, budget: int, seed: int) -> Dict:
    """AgentQO-Enum: every plan scored with the corrected estimate instead of NSGA-II's archive."""
    G = np.asarray(t.genomes, dtype=np.int64)
    with patched(AM, nsga2=lambda card, f, rng, gens, *a, **k: (G, f(G))):
        return AM.agentqo(t, budget, seed)


def visited(t: Table, budget: int, seed: int) -> Tuple[Dict, int]:
    """Frozen AgentQO, logging only: its result and how many distinct plans NSGA-II visited."""
    n, orig = [0], AM.nsga2

    def log(*a, **k):
        G, F = orig(*a, **k)
        n[0] = len(G)
        return G, F
    with patched(AM, nsga2=log):
        return AM.agentqo(t, budget, seed), n[0]


def option_pairs(t: Table) -> List[Tuple[Opt, Opt]]:
    opts = [(i, k) for i in range(t.n) for k in range(1, len(t.tiers))]
    return [(a, b) for a, b in combinations(opts, 2) if a[0] != b[0]]


def interactions(t: Table) -> Dict[Tuple[Opt, Opt], float]:
    """I(u, v) on the exhaustive table for every pair of upgrades of two different agents."""
    def acc(*ups):
        g = [0] * t.n
        for i, k in ups:
            g[i] = k
        return t.acc[t.row(g)]
    return {(a, b): float(acc(a, b) - acc(a) - acc(b) + acc()) for a, b in option_pairs(t)}


def adjacent_pairs(t: Table, gain: Dict[Opt, float], g=None) -> List[Tuple[Opt, Opt]]:
    """The 3 graph edges closest to the output: child nearest the last agent first, then the later parent, in workflow
    order. On three tiers each agent takes its upper tier with the larger measured gain (tie: the lower tier)."""
    g = graph(t.name) if g is None else g
    up = {i: max(((i, k) for k in range(1, len(t.tiers))), key=lambda o: (gain[o], -o[1])) for i in range(t.n)}
    ix = {a: i for i, a in enumerate(t.agents)}
    edges = sorted(((ix[c], ix[p]) for c in g for p in g[c]), reverse=True)[:3]
    return [tuple(sorted((up[p], up[c]))) for c, p in edges]


def with_pairs(t: Table, budget: int, seed: int, rule: str, oracle=None, g=None) -> Dict:
    """Frozen AgentQO with its 3 measured pairs chosen by `rule`: frozen | random | adjacent | oracle. Adds: the pairs used,
    the estimate of every plan, and which plans the setup measured."""
    box: Dict = {}
    rng = np.random.default_rng([seed, 5])               # separate stream: AgentQO's own draws are unchanged
    orig = AM.nsga2

    with recorded() as rec:
        def choose(top, m):
            ev = rec["ev"]
            if rule == "frozen":
                ps = list(combinations(top, m))
            elif rule == "random":
                al = option_pairs(t)
                ps = [al[i] for i in rng.choice(len(al), min(3, len(al)), replace=False)]
            elif rule == "adjacent":
                base = ev.observed(t.all_small)[0]
                gain = {}
                for i in range(t.n):
                    for k in range(1, len(t.tiers)):
                        x = np.zeros(t.n, int)
                        x[i] = k
                        gain[(i, k)] = ev.observed(t.row(x))[0] - base
                ps = adjacent_pairs(t, gain, g)
            elif rule == "oracle":
                ps = sorted(oracle, key=lambda p: (-abs(oracle[p]), p))[:3]
            else:
                raise ValueError(rule)
            box["pairs"] = [tuple(sorted(p)) for p in ps if p[0][0] != p[1][0]]       # workflow order, as in interactions()
            return ps

        def spy(card, f, rng_, gens, *a, **k):
            box["est"] = -f(np.asarray(t.genomes))[:, 1]
            box["setup"] = rec["ev"].seen.any(1).copy()
            return orig(card, f, rng_, gens, *a, **k)
        with patched(AM, combinations=choose, nsga2=spy):
            r = AM.agentqo(t, budget, seed)
    return {**r, **box}


@contextmanager
def tolerance(tau: float):
    """Frozen AgentQO's good-enough test and the safe mode (shortlist, race, pick) at another tau."""
    old = AM.CONFIG["tau"], SC.passing.__defaults__, SC.race.__defaults__
    assert old[1] == old[2] == (old[0],), "tau is not the only default"
    AM.CONFIG["tau"], SC.passing.__defaults__, SC.race.__defaults__ = tau, (tau,), (tau,)
    try:
        yield
    finally:
        AM.CONFIG["tau"], SC.passing.__defaults__, SC.race.__defaults__ = old

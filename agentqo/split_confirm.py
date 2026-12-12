"""Split confirmation (prereg/split_confirmation_v1.md, tag prereg-split-v1): the two arms' SELECTION, wrapping frozen
AgentQO (agentqo/baselines/agentqo_method.py at 680d17b7e, not modified). Reads only <setting>_eval.parquet: nothing here
opens new-problem data (scoring is agentqo/split_confirm_score.py; tests/test_split_confirm.py checks both).

AQ-full: frozen AgentQO at B - x (x-rule), all-large on the first m problems of its order; pick = cheapest front plan
whose paired mean difference to all-large is >= -tau, else all-large.
AQ-split: seeded 50/50 split; the same on A with 0.6 B; shortlist S = up to k cheapest passing plans; paired race on B
(25 problems a round, at most R rounds and 0.4 B cells); pick = cheapest surviving plan with mean difference >= -tau.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

import agentqo.baselines.agentqo_method as AM
from agentqo.baselines.tables import MULTI, ROOT, Table, graph

TABLES = ROOT / "results" / "split_confirmation" / "tables"
TAU = AM.CONFIG["tau"]              # 1.34 points
K, BATCH, SHARE_A, SHARE_B, GRID = 5, 25, 0.6, 0.4, 25


def load_eval(setting: str, root: Path = TABLES) -> Table:
    """The setting's eval problems only (same construction as tables.load)."""
    df = pd.read_parquet(Path(root) / f"{setting}_eval.parquet")
    assert set(df.split) == {"eval"}, setting
    meta = df.drop_duplicates("plan").set_index("plan")
    plans = list(meta.index)
    g = np.array([[int(c) for c in meta.genome[p]] for p in plans], dtype=np.int8)
    m = lambda col: df.pivot(index="plan", columns="task_id", values=col).loc[plans]  # noqa: E731
    c = m("correct")
    return Table(setting, list(graph(setting)), ["small", "large"] + (["xl"] if setting in MULTI else []), plans, g,
                 list(c.columns), c.to_numpy(float), m("cost_usd").to_numpy(float), m("latency_s").to_numpy(float))


def sub(t: Table, cols) -> Table:
    cols = np.asarray(cols)
    return Table(t.name, t.agents, t.tiers, t.plans, t.genomes, [t.tasks[i] for i in cols], t.correct[:, cols],
                 t.cost[:, cols], t.latency[:, cols])


def ref_row(t: Table, tier: int = 1) -> int:
    """All-large (tier 1 = `large`, the registered reference); tier 2 = all-xl (math_tiers secondary)."""
    return t.row([tier] * t.n)


def interval(d: np.ndarray):
    """AgentQO's paired 95% interval (agentqo_method.good_enough): mean +- 1.96 sd / sqrt(n), an sd of 0 counting as 0.5."""
    sd = d.std(ddof=1) or 0.5
    h = 1.96 * sd / math.sqrt(len(d))
    return float(d.mean() - h), float(d.mean() + h)


def split(Q: int, seed: int):
    """Seeded 50/50 split by problem index: A (sorted) and B in its seeded race order."""
    perm = np.random.default_rng([seed, 1]).permutation(Q)
    return np.sort(perm[: Q // 2]), perm[Q // 2:]


@contextmanager
def _capture():
    """Wrap (not edit) frozen AgentQO: record its Evaluator so the cells it measured are known."""
    box = {}

    class Rec(AM.Evaluator):
        def __init__(self, *a):
            super().__init__(*a)
            box["ev"] = self
    orig, AM.Evaluator = AM.Evaluator, Rec
    try:
        yield box
    finally:
        AM.Evaluator = orig


def aq_with_ref(t: Table, budget: int, seed: int, ref: int) -> Optional[Dict]:
    """Frozen AgentQO at budget - x, x the smallest multiple of 25 with m <= x (m: most problems of any front plan); then
    all-large on the first m problems of AgentQO's order. None = not applicable (no x gives a non-empty front)."""
    perm = np.random.default_rng(seed).permutation(t.Q)          # AgentQO's own order (its first draw from this seed)
    for x in range(0, int(budget) + 1, GRID):
        with _capture() as box:
            r = AM.agentqo(t, int(budget) - x, seed)
        if not r["rows"]:
            continue
        seen = box["ev"].seen.copy()
        m = int(seen[r["rows"]].sum(1).max())
        if m > x:
            continue
        seen[ref, perm[:m]] = True
        assert seen.sum() <= budget
        for p in r["rows"]:                                       # each front plan's problems are covered by all-large's
            assert not (seen[p] & ~seen[ref]).any()
        return {"front": [int(p) for p in r["rows"]], "seen": seen, "x": x, "m": m, "frozen_cells": int(box["ev"].spent)}
    return None


def measured(t: Table, seen: np.ndarray, p: int):
    """(accuracy, mean cost, n) on the problems where p was measured."""
    s = seen[p]
    return float(t.correct[p, s].mean()), float(t.cost[p, s].mean()), int(s.sum())


def paired(t: Table, seen: np.ndarray, p: int, ref: int) -> np.ndarray:
    s = seen[p] & seen[ref]
    return t.correct[p, s] - t.correct[ref, s]


def cheapest_first(t: Table, seen: np.ndarray, rows) -> List[int]:
    """By measured mean cost; equal cost: replay-table row order (plans sorted by name)."""
    return sorted(rows, key=lambda p: (measured(t, seen, p)[1], p))


def passing(t: Table, seen: np.ndarray, front, ref: int, tau: float = TAU) -> List[int]:
    """Front plans whose paired mean difference to all-large (same problems) is >= -tau, cheapest first."""
    return [p for p in cheapest_first(t, seen, front) if paired(t, seen, p, ref).mean() >= -tau]


def aq_full(t: Table, f: float, seed: int, ref_tier: int = 1) -> Dict:
    E, ref = int(f * t.P * t.Q), ref_row(t, ref_tier)
    r = aq_with_ref(t, E, seed, ref)
    if r is None:
        return {"arm": "AQ-full", "na": True, "budget": E}
    ok = passing(t, r["seen"], r["front"], ref)
    return {"arm": "AQ-full", "na": False, "budget": E, "pick": ok[0] if ok else ref, "ref": ref, "front": r["front"],
            "passing": ok, "x": r["x"], "m": r["m"], "cells_A": int(r["seen"].sum()), "cells_B": 0, "seen": r["seen"]}


def rounds_max(nB: int, budget: int, nS: int) -> int:
    return min(math.ceil(nB / BATCH), math.floor(SHARE_B * budget / (BATCH * (nS + 1))))


def race(correct: np.ndarray, key, S: List[int], ref: int, order: np.ndarray, R: int, cap: int, tau: float = TAU) -> Dict:
    """Paired race on B. correct: (P, |B|) accuracies on B (columns = B problems in any fixed indexing); order: the
    seeded race order of those columns. key(plan, used): sort key for "cheapest" given the B columns used so far.
    All-large is measured every round; a plan equal to all-large has difference 0 with no uncertainty."""
    alive, used, cells, log, stop = [p for p in S], [], 0, [], "rounds"
    for r in range(R):
        if not alive:                       # every shortlisted plan dropped: nothing left to race
            stop = "all dropped"
            break
        batch = order[r * BATCH:(r + 1) * BATCH]
        if len(batch) == 0:
            stop = "B exhausted"
            break
        need = len(batch) * (len([p for p in alive if p != ref]) + 1)
        if cells + need > cap:
            stop = "cap"
            break
        used += list(batch)
        cells += need
        rows = []
        for p in sorted(alive, key=lambda q: key(q, used)):
            d = correct[p, used] - correct[ref, used]
            lo, hi = (0.0, 0.0) if p == ref else interval(d)
            drop = p != ref and hi < -tau
            rows.append({"plan": p, "n": len(used), "mean": float(d.mean()), "lo": lo, "hi": hi, "dropped": drop})
        alive = [p for p in alive if not next(x["dropped"] for x in rows if x["plan"] == p)]
        cheapest = min(alive, key=lambda q: key(q, used)) if alive else None
        lo_c = next((x["lo"] for x in rows if x["plan"] == cheapest), None)
        early = cheapest is not None and lo_c >= -tau
        log.append({"round": r + 1, "problems": len(used), "plans": rows, "alive": list(alive), "early_stop": early})
        if early:
            stop = "early stop"
            break
    else:
        if R and len(order) <= R * BATCH and alive:
            stop = "B exhausted"
    ok = [p for p in sorted(alive, key=lambda q: key(q, used)) if used and (correct[p, used] - correct[ref, used]).mean() >= -tau]
    return {"pick": ok[0] if ok else ref, "cells": cells, "used": used, "rounds": log, "stop": stop, "alive": alive}


def aq_split(t: Table, f: float, seed: int, ref_tier: int = 1) -> Dict:
    E, ref = int(f * t.P * t.Q), ref_row(t, ref_tier)
    A, Bord = split(t.Q, seed)
    tA = sub(t, A)
    r = aq_with_ref(tA, int(SHARE_A * E), seed, ref)
    out = {"arm": "AQ-split", "budget": E, "ref": ref, "A": A, "B_order": Bord, "nA": len(A), "nB": len(Bord)}
    if r is None:
        return {**out, "na": True}
    S = passing(tA, r["seen"], r["front"], ref)[:K]
    R = rounds_max(len(Bord), E, len(S))                           # fixed before any outcome in B is read
    out.update(na=False, front=r["front"], S=S, R=R, x=r["x"], m=r["m"], cells_A=int(r["seen"].sum()), seen_A=r["seen"],
               phase_A=[{"plan": p, **dict(zip(("acc", "cost", "n"), measured(tA, r["seen"], p))),
                         "diff": float(paired(tA, r["seen"], p, ref).mean()), "in_S": p in S} for p in r["front"]])
    if not S or R == 0:
        return {**out, "pick": ref, "cells_B": 0, "rounds": [], "stop": "S empty" if not S else "R = 0", "used_B": []}
    cA = {p: (tA.cost[p, r["seen"][p]].sum(), r["seen"][p].sum()) for p in S}
    cB = t.cost[:, Bord]

    def key(p, used):                       # measured mean cost on everything measured for p (A, and the B rounds so far)
        s, n = cA[p]
        return ((s + cB[p, used].sum()) / (n + len(used)), p)
    rc = race(t.correct[:, Bord], key, S, ref, np.arange(len(Bord)), R, int(SHARE_B * E))
    used = Bord[rc["used"]] if rc["used"] else np.array([], int)
    return {**out, "pick": rc["pick"], "cells_B": rc["cells"], "rounds": rc["rounds"], "stop": rc["stop"],
            "used_B": used, "alive": rc["alive"]}

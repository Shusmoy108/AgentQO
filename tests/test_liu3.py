"""prereg-liu-L5-v1: unit tests on toy cases only (no real response table is opened)."""
import numpy as np
import pandas as pd
import pytest

from scripts.v2.liu import e2
from scripts.v2.liu3 import l5
from tests.test_liu import toy


def toy_arrays(t, seed=0):
    rng = np.random.default_rng(seed)
    c, p = rng.random((t.P, 2)) + 1, rng.random((t.P, 2)) + 1
    return {"cost": c, "p95": p, "pcost": c * rng.uniform(.9, 1.1, c.shape), "pp95": p * rng.uniform(.9, 1.1, p.shape)}


def test_estimate_uses_the_first_n_evaluations_only():
    cells = [("a", 0), ("b", 0), ("a", 1), ("a", 2)]
    assert l5.first_cells(cells, 3, lambda p, c: float(c)) == {"a": .5, "b": 0.}
    with pytest.raises(RuntimeError):
        l5.first_cells(cells, 5, lambda p, c: 0.)


def test_score_is_the_joint_front_on_estimates_and_measured_hypervolume():
    t = toy(4, Q=200, seed=1)
    a = toy_arrays(t)
    every = [(r, k) for r in range(t.P) for k in range(2)]
    full = e2.hv3_of(t, a, every)
    est = {t.plans[r]: .5 + r / 100 for r in (1, 4, 9, 15)}
    s = l5.score(t, a, est, full, {(1, 0), (2, 0)})
    # by hand: a pair stays unless another is at least as good on all three and better on one
    q = [(e, a["pcost"][r, k], a["pp95"][r, k], r, k) for r, e in ((t.plans.index(p), e) for p, e in est.items()) for k in (0, 1)]
    keep = [(x[3], x[4]) for x in q if not any(y[0] >= x[0] and y[1] <= x[1] and y[2] <= x[2] and y[:3] != x[:3] for y in q)]
    assert s["pairs"] == len(keep) and s["hv3_ratio"] == pytest.approx(e2.hv3_of(t, a, keep) / full)
    assert 0 < s["hv3_ratio"] <= s["hv3_unpruned"] <= 1 and s["front_recovered"] == ((1, 0) in keep) / 2
    assert l5.score(t, a, {p: 1. for p in t.plans}, full, {(0, 0)})["hv3_unpruned"] == pytest.approx(1)
    assert l5.score(t, a, {}, full, {(0, 0)})["hv3_ratio"] == 0                # nothing returned: nothing covered


def frame(diff, noise=0.):
    rng = np.random.default_rng(0)
    return pd.DataFrame([{"method": m, "setting": s, "seed": k, "budget": "0.1", "hv3_ratio": .9 + (m == "AQ-L") * diff + noise * rng.normal()}
                         for m in ("AQ-L", "B") for s in "abc" for k in range(20)])


def test_verdict_needs_the_whole_interval_above_zero():
    assert l5.verdict(frame(.02), "0.1", "B")["holds"] and not l5.verdict(frame(0.), "0.1", "B")["holds"]
    assert not l5.verdict(frame(-.02), "0.1", "B")["holds"] and not l5.verdict(frame(.001, .05), "0.1", "B")["holds"]
    v = l5.verdict(frame(.02), "0.1", "B", drop="a")
    assert v["clusters"] == 40 and v["wins"] == 40 and v["diff"] == pytest.approx(.02)
    with pytest.raises(AssertionError):                                          # a missing run is never dropped silently
        l5.verdict(frame(.02).iloc[:-1], "0.1", "B")


def test_refuses_without_the_tag(monkeypatch):
    monkeypatch.setattr(l5, "TAG", "no-such-tag")
    with pytest.raises(SystemExit, match="REFUSED"):
        l5.main()

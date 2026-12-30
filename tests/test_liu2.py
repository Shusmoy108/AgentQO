"""prereg-liu2-v1: unit tests on toy cases only (no real response table, no timed run is opened)."""
import numpy as np
import pandas as pd
import pytest
from scipy.stats import beta

import agentqo.baselines.agentqo_confirm as AC
import agentqo.baselines.agentqo_method as AM
from agentqo.baselines import agentqo_latency as AL
from agentqo.latsim import calibrate as K
from tests.test_liu import toy

FLOORS, CEILS = (.01, .0134, .02, .03, .05), (1., 1.1, 1.25, 1.5, 2.)


def preds(t, seed):
    rng = np.random.default_rng(seed)
    return rng.random((t.P, 2)) + 1, rng.random((t.P, 2)) + 1


# ---------------------------------------------------------------- (a) latsim-C
def test_a_factor_one_is_latsim_b():
    s, pl, v = ["math_q15_7", "hotpot_iso_q15_7", "complex_q15_7"], ["shared", "separate", "shared"], [1.234567, 8.1, 3.3]
    runs = pd.DataFrame([{"family": f, "placement": p, "ratio": 1.} for f in ("math", "hotpot") for p in ("shared", "separate") for _ in range(12)])
    assert K.apply(v, s, pl, K.lookup(K.factors(runs))) == v


def test_small_groups_use_the_placement_median_and_families_are_the_papers():
    runs = pd.DataFrame([{"family": "math", "placement": "shared", "ratio": .9}] * 20 + [{"family": "hotpot", "placement": "shared", "ratio": .5}] * 9)
    f = K.factors(runs).set_index("family")
    assert f.c["math"] == .9 and f.c["hotpot"] == .9 and f.c["agents10"] == .9 and f.median_over["hotpot"] == "placement" and f.p5_runs["agents10"] == 0
    assert [K.family(s) for s in ("math_tiers", "math500_q15_7", "hotpot_iso_q15_7", "complex_q15_7", "code_c15_7")] == ["math", "math", "hotpot", "agents10", "code"]


# ---------------------------------------------------------------- (b) AQ-R against AQ-U
@pytest.mark.parametrize("seed", range(6))
def test_b_no_reserve_no_prior_latsim_b_is_aq_u(seed):
    t = toy(4, Q=400, seed=seed, noise=True)
    cost, p95 = preds(t, seed)
    budget = 3 * AM.natural_budget(t)
    r, u = AC.aq_r(t, budget, seed, cost, p95, 0.), AL.aq_l(t, budget, seed, cost, p95)
    assert r["pairs"] == u["pairs"] and r["evals"] == u["evals"] and (r["seen"] == u["seen"]).all()
    q, lim = .08, p95[t.all_large, 0]

    def deploy(low, floor, ceil):
        ok = [(cost[p, k], p, k) for p, k in u["pairs"] if low[p] >= floor and p95[p, k] * (1 + q) <= ceil]
        return min(ok)[1:] if ok else None
    a = {p: AC.eb_lower(r["x"][p], r["n"][p], r["mu"][p], 1e-9) for p in r["plans"]}
    b = {p: AL.lcb(e, n) for (p, _), e, n in zip(u["pairs"], u["est"], u["n"])}
    assert max(abs(a[p] - b[p]) for p in a) < .01                             # exact beta quantile against AQ-U's normal bound
    x = [(deploy(a, f, c), deploy(b, f, c)) for f in (t.acc[t.all_large] - d for d in FLOORS) for c in (c * lim for c in CEILS)]
    assert all(m == n for m, n in x) and sum(n is not None for _, n in x) >= 4   # the same deployments, not only fallbacks


# ---------------------------------------------------------------- (c) empirical-Bayes bound
def test_c_limits_of_the_bound():
    for x, n in ((70, 100), (20, 25), (300, 400)):
        assert AC.eb_lower(x, n, .5, 1e-9) == pytest.approx(beta.ppf(.05, x, n - x), abs=1e-6)
        gap = [abs(AC.eb_lower(x, n, .5, m) - .5) for m in (1e2, 1e4, 1e6, 1e8)]
        assert all(a > b for a, b in zip(gap, gap[1:])) and gap[-1] < 1e-3
    assert abs(AC.eb_lower(70_000, 100_000, .5, 1e-9) - AL.lcb(.7, 100_000)) < 1e-4
    assert AC.eb_lower(0, 25, .01, 2) >= 0 and AC.eb_lower(25, 25, .99, 200) < 1


def test_strength_recovers_the_prior_and_respects_its_bounds():
    rng = np.random.default_rng(0)
    mu, n = rng.uniform(.3, .8, 4000), rng.integers(25, 300, 4000)
    for m in (5., 40., 120.):
        x = rng.binomial(n, rng.beta(m * mu, m * (1 - mu)))
        assert AC.strength(mu, x, n) == pytest.approx(m, rel=.15)
    assert AC.strength(mu, mu * n, n) == 200 and AC.strength(np.full(5, .9), np.zeros(5), np.full(5, 50)) == 2
    assert AC.strength([.5], [10], [20]) == 2 and AC.strength([], [], []) == 2 and AC.strength([.5, .5], [1, 0], [1, 1]) == 2


def test_setup_plans_are_left_out_of_the_fit():
    t = toy(4, Q=300, seed=1, noise=True)
    cost, p95 = preds(t, 1)
    r = AC.aq_r(t, 3 * AM.natural_budget(t), 1, cost, p95)
    ev, est, _ = AL.setup(t, 3 * AM.natural_budget(t), 1)
    base = np.flatnonzero(ev.seen.any(1))
    assert np.allclose(est[base], [ev.observed(p)[0] for p in base])          # discrepancy 0 by construction
    fit = np.setdiff1d(np.flatnonzero(r["n"]), base)
    assert r["m_plans"] == len(fit) > 1 and r["m"] == AC.strength(r["mu"][fit], r["x"][fit], r["n"][fit])


# ---------------------------------------------------------------- (d) (e) budget and reserve
@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("share", [.1, .5])
def test_d_accounting_and_e_no_repeat(seed, share, monkeypatch):
    t = toy(4, 2, 400, seed=seed, noise=True)
    cost, p95 = preds(t, seed)
    budget, asked = int(share * t.P * t.Q), []
    run = AM.Evaluator.run

    def spy(self, row, cols):
        cols = np.asarray(cols)
        asked.append((row, tuple(cols), int((~self.seen[row, cols]).sum())))
        return run(self, row, cols)
    monkeypatch.setattr(AM.Evaluator, "run", spy)
    real, calls = AC.confirm, []
    monkeypatch.setattr(AC, "confirm", lambda ev, perm, rows, R: calls.append(len(asked)) or real(ev, perm, rows, R))
    r = AC.aq_r(t, budget, seed, cost, p95)
    s, R = r["steps"], int(.25 * budget)
    assert s["setup"] + s["representatives"] + s["checking"] + s["unused_checking"] + s["reserve"] + s["unused_reserve"] == budget
    assert s["reserve"] + s["unused_reserve"] == R and r["evals"] == int(r["seen"].sum()) == budget - s["unused_checking"] - s["unused_reserve"]
    tail = asked[calls[0]:]
    assert sum(len(c) for _, c, _ in tail) == s["reserve"] and all(len(c) == new and len(c) <= 25 for _, c, new in tail)
    cells = [(p, j) for p, c, _ in tail for j in c]
    assert len(cells) == len(set(cells)) and {p for p, _ in cells} <= set(r["plans"])
    first = [p for p, _, _ in tail][:len(r["plans"])]                         # one turn each, cheapest predicted cost first
    low = {p: min(cost[q, k] for q, k in r["pairs"] if q == p) for p in r["plans"]}
    assert r["plans"] == sorted(low, key=lambda p: (low[p], p)) and first == [p for p in r["plans"] if p in first][:len(first)]


def test_d_whole_budget_is_used_when_nothing_runs_out():
    t = toy(4, 2, 400, seed=2, noise=True)
    cost, p95 = preds(t, 2)
    r = AC.aq_r(t, int(.1 * t.P * t.Q), 2, cost, p95)
    assert r["evals"] == int(.1 * t.P * t.Q) == sum(r["steps"][k] for k in ("setup", "representatives", "checking", "reserve"))


# ---------------------------------------------------------------- R3's token-only version, and the scripts
@pytest.mark.parametrize("seed", range(4))
def test_token_version_without_reserve_is_frozen_agentqo(seed):
    t = toy(4, 2, 400, seed=seed, noise=True)
    budget = int(.2 * t.P * t.Q)
    z, f = AC.aq_r_tokens(t, budget, seed, 0.), AM.agentqo(t, budget, seed)
    assert z["rows"] == f["rows"] and z["evals"] == f["evals"] and z["est"] == f["est"] and z["reserve"] == 0
    r = AC.aq_r_tokens(t, budget, seed)
    assert r["evals"] <= budget and r["reserve"] <= int(.25 * budget) and r["evals"] == int(r["seen"].sum())


def test_pick_takes_the_cheapest_plan_that_qualifies():
    t = toy(3, Q=50, seed=0)
    r = {"plans": [5, 1, 3], "seen": np.ones((t.P, t.Q), bool)}
    by = sorted(r["plans"], key=lambda p: t.usd[p])
    assert AC.pick(t, r, lambda p: .8, .8, .02, 7) == (by[0], False)
    assert AC.pick(t, r, lambda p: .9 if p == by[2] else .1, .8, .02, 7) == (by[2], False) and AC.pick(t, r, lambda p: .1, .8, .02, 7) == (7, True)


def test_jobs_and_bounds_run_on_a_toy_table(monkeypatch):
    from agentqo.baselines import tables as T
    from scripts.v2.liu2 import r2, r3
    t = toy(4, Q=400, seed=5, noise=True)
    monkeypatch.setattr(T, "load", lambda s: t)
    pls = ("separate", "shared")
    tr = {k: {(p, q): float(v) for p, w in zip(t.plans, preds(t, 0)[0]) for q, v in zip(pls, w)} for k in ("pp95", "pcost", "p95", "cost")}
    r2._CTX.update(ns={"PLACEMENTS": pls}, m=None, TR={n: {"s": tr} for n in ("latsim_C", "latsim_B")})
    try:
        x = pd.DataFrame(r2.job("s", 0))
    finally:
        r2._CTX.clear()
    assert len(x) == 6 and set(x.method) == set(r2.SEARCH) and (x.evaluations <= x.budget_cells).all()
    for r in x.itertuples(index=False):
        a, b = r2.eb(r), r2.wald(r)
        assert list(a) == list(b) == r.plans.split(";") and all(0 <= v < 1 for v in a.values())
    y = r3.rules(t, int(.1 * t.P * t.Q), 0, t.all_large)
    assert len(y) == 6 and {r["d"] for r in y} == {2, 3, 5} and all(r["pick"] == t.plans[t.all_large] for r in y if r["fallback"])
    m = pd.DataFrame({"test": "X1", "setting": ["a"] * 10 + ["b"] * 10, "meas_p95": [9.] * 10 + [1.2] * 10, "latsim_C_p95": 1.})
    assert r2.margins(m, ["a"], "latsim_C")["a"] == pytest.approx(.2)         # never the deployed setting


def test_scripts_refuse_without_the_tag_and_leave_round_1_settings_alone(monkeypatch):
    from scripts.v2.liu import common as C1
    from scripts.v2.liu2 import common as C2, r1, r2, r3
    monkeypatch.setattr(C2, "TAG", "no-such-tag")
    for s in (r1, r2, r3):
        with pytest.raises(SystemExit, match="REFUSED"):
            s.main()
    assert C1.TAG == "prereg-liu-v1" and C1.OUT.name == "liu" and C2.OUT.name == "liu2"

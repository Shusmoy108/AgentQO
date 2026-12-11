"""AgentQO under a budget, the references, exact Shapley, and the metrics, on toy tables (no recorded result is read)."""
from itertools import product

import numpy as np
import pytest

pytest.importorskip("pandas")
from agentqo.baselines import metrics as M  # noqa: E402
from agentqo.baselines.agentqo_method import Evaluator, agentqo, good_enough, natural_budget, split_confirm  # noqa: E402
from agentqo.baselines.refs import random_search, structural_rows  # noqa: E402
from agentqo.baselines.shapley_exact import shapley, shapley_agents  # noqa: E402
from agentqo.baselines.tables import Table  # noqa: E402


def toy(n=5, T=2, Q=200, seed=0, gains=None, name="hotpot_toy"):
    rng = np.random.default_rng(seed)
    g = np.array(list(product(range(T), repeat=n)), dtype=np.int8)
    gains = np.linspace(0.12, 0.0, n) if gains is None else np.asarray(gains)
    p = 0.4 + (g * gains).sum(1) / (T - 1)
    u = rng.random(Q)
    cost = (1 + 5 * g).sum(1)[:, None] * 1e-4 * np.ones(Q) * (1 + 0.1 * rng.random(Q))
    return Table(name, [f"a{i}" for i in range(n)] if name != "hotpot_toy" else ["planner", "hop_1", "hop_2", "aggregator", "verifier"],
                 ["small", "large", "xl"][:T], ["".join(map(str, x)) for x in g], g, [str(i) for i in range(Q)],
                 (u[None] < p[:, None]).astype(float), cost, cost * 10)


@pytest.mark.parametrize("T,frac", [(2, .01), (2, .05), (2, .1), (2, .3), (3, .05)])
def test_agentqo_budget_and_determinism(T, frac):
    t = toy(T=T)
    E = int(frac * t.P * t.Q)
    a, b = agentqo(t, E, 3), agentqo(t, E, 3)
    assert a == b and a["evals"] <= E and a["rows"]
    assert agentqo(t, E, 4) != a


def test_agentqo_finds_the_front_when_it_can_afford_it():
    t = toy(gains=[.2, .1, 0, 0, 0])
    r = agentqo(t, natural_budget(t), 0)
    assert M.hv_ratio(t, r["rows"]) > 0.97


def test_evaluator_counts_distinct_cells():
    t = toy()
    ev = Evaluator(t, 10)
    ev.run(0, np.arange(6)); ev.run(0, np.arange(8))
    assert ev.spent == 8 and ev.left == 2
    with pytest.raises(RuntimeError):
        ev.run(1, np.arange(3))


def test_good_enough():
    assert good_enough(np.zeros(6000), 0.0134) and not good_enough(np.zeros(25), 0.0134)
    assert not good_enough(np.r_[np.ones(20), np.zeros(80)], 0.0134)


def test_split_confirm_respects_cap_and_tie_breaks():
    t = toy()
    assert split_confirm(t, range(t.P), t.usd.min(), 0) == t.all_small
    assert split_confirm(t, range(1, t.P), 0.0, 0) is None
    assert t.usd[split_confirm(t, range(t.P), np.median(t.usd), 1)] <= np.median(t.usd)


def test_random_and_structural():
    t = toy()
    r = random_search(t, 1000, 0)
    assert r["evals"] == 1000 and 1 <= len(r["rows"]) <= 5
    assert random_search(t, 50, 0)["evals"] == 50
    assert [t.plans[i] for i in structural_rows(t)] == ["00000", "10000", "11000", "11100", "11110", "11111"]


def test_shapley_additive_toy():
    g = np.array([.3, .1, -.05, .2])
    assert np.allclose(shapley(4, lambda m: 0.2 + sum(g[i] for i in range(4) if m >> i & 1)), g)
    v = lambda m: float(m == 3)                       # unanimity game: equal split   # noqa: E731
    assert np.allclose(shapley(2, v), [.5, .5])
    t = toy()
    assert np.isclose(shapley_agents(t).sum(), t.acc[t.all_large] - t.acc[t.all_small])


def test_hv_gd_igd():
    t = toy()
    assert M.hv_ratio(t, range(t.P)) == pytest.approx(1) == M.hv_ratio(t, M.front(t))
    assert M.gd_igd(t, M.front(t)) == (0, 0)
    assert M.hv_ratio(t, []) == 0
    # one point (cost c, accuracy a): area (1 - c / (1.1 cmax)) * a
    r = t.all_small
    want = (1 - t.usd[r] / (1.1 * t.usd.max())) * t.acc[r]
    from agentqo.search.ground_truth import hv2
    assert M.hv_ratio(t, [r]) == pytest.approx(want / hv2(t.acc, t.usd, 1.1 * t.usd.max()))
    gd, igd = M.gd_igd(t, [r])
    assert gd == 0 and igd > 0                         # all_small is the cheapest plan, so it is on the front


def test_constrained_and_regret():
    t = toy()
    c = M.constrained(t, range(t.P), t.acc, 0.01)
    assert c["feasible"] and c["cost_gap"] == 1
    assert M.constrained(t, [], [], 0.01)["pick"] == t.all_large
    t.new_acc = t.acc
    cap = M.cap_usd(t, .5)
    assert M.new_regret(t, M.best_under(t, range(t.P), cap), cap) == 0
    assert M.new_regret(t, None, cap) > 0


def test_uv_topk():
    t = toy()
    assert t.plans[M.uv_topk(t, 2, [0, .3, .3, .1, .5])] == "01001"


def test_bootstrap():
    lo, hi = M.bootstrap(np.full((5, 20), 2.0), n=200)
    assert lo == hi == 2
    lo, hi = M.bootstrap(np.random.default_rng(0).normal(1, .1, (8, 20)), n=500)
    assert lo < 1 < hi

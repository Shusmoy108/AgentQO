"""prereg-liu-v1: unit tests on toy cases only (no real response table, no timed run is opened)."""
import itertools
import json
import math
from collections import Counter

import numpy as np
import pandas as pd
import pytest

import agentqo.baselines.agentqo_method as AM
import agentqo.split_confirm as SC
from agentqo.baselines import agentqo_latency as AL
from agentqo.baselines import agentqo_variants as AV
from agentqo.baselines.tables import Table
from agentqo.latsim import budget as B
from agentqo.latsim.sim import pct, simulate
from scripts.v2.liu import common, d, e2, e4, e6


def toy(n=4, T=2, Q=200, seed=0, noise=False):
    """Additive accuracies and costs with distinct gains; the same problems are hard for every plan unless noise."""
    rng = np.random.default_rng(seed)
    G = np.array(list(itertools.product(range(T), repeat=n)), dtype=np.int8)
    gain, usd = rng.permutation(np.linspace(.02, .16, n * (T - 1))).reshape(n, T - 1), rng.permutation(np.linspace(1, 3.3, n * (T - 1))).reshape(n, T - 1)
    pick = lambda M: np.array([sum(M[i, k - 1] for i, k in enumerate(g) if k) for g in G])  # noqa: E731
    acc, cost = .3 + pick(gain), 1 + pick(usd)
    u = rng.random((len(G), Q)) if noise else np.tile((rng.permutation(Q) + .5) / Q, (len(G), 1))
    names = ["g" + "".join(map(str, g)) for g in G]
    c = (u < acc[:, None]).astype(float)
    return Table("toy", [f"a{i}" for i in range(n)], ["small", "large", "xl"][:T], names, G, [f"q{j}" for j in range(Q)], c,
                 np.tile(1e-3 * cost[:, None], (1, Q)), np.ones_like(c))


# ---------------------------------------------------------------- (i) (iii) AQ-L against frozen AgentQO
@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("n", [3, 4])
def test_i_equal_p95_and_token_cost_gives_frozen_plans(n, seed):
    t = toy(n, seed=seed)
    budget = 3 * AM.natural_budget(t)
    r, q = AM.agentqo(t, budget, seed), AL.aq_l(t, budget, seed, t.usd[:, None], np.ones((t.P, 1)))
    assert sorted(p for p, _ in q["pairs"]) == sorted(r["rows"]) and len(r["rows"]) > 2
    two = AL.aq_l(t, budget, seed, np.repeat(t.usd[:, None], 2, 1), np.ones((t.P, 2)))
    assert sorted({p for p, _ in two["pairs"]}) == sorted(r["rows"])


@pytest.mark.parametrize("T", [2, 3])
@pytest.mark.parametrize("seed", range(5))
def test_iii_budget_accounting_equals_frozen(T, seed, monkeypatch):
    t = toy(3, T, seed=seed, noise=True)
    budget = int(.1 * t.P * t.Q) if T == 3 else int(.5 * t.P * t.Q)
    with AL.recorded() as box:
        frozen = AM.agentqo(t, budget, seed)
    ev, est, perm = AL.setup(t, budget, seed)
    q1 = min(t.Q, int(budget * AM.CONFIG["setup_share"]) // AM.setup_plans(t))
    assert (ev.seen <= box["ev"].seen).all() and ev.spent % q1 == 0          # the setup half: frozen AgentQO's own cells
    assert (perm == np.random.default_rng(seed).permutation(t.Q)).all()
    rng = np.random.default_rng(seed)
    r = AL.aq_l(t, budget, seed, rng.random((t.P, 2)), rng.random((t.P, 2)))
    assert r["evals"] == int(r["seen"].sum()) == sum(r["steps"][k] for k in ("setup", "representatives", "checking")) <= budget
    assert r["steps"]["setup"] == ev.spent and frozen["evals"] == int(box["ev"].seen.sum())
    # the same plans in the same order cost frozen AgentQO and AQ-L exactly the same evaluations
    order = AM.pick(np.c_[t.usd, -est], t.P)
    monkeypatch.setattr(AL, "candidates", lambda *a: ([], [int(i) for i in order]))
    monkeypatch.setattr(AM, "nsga2", lambda card, f, rng, gens: (t.genomes, np.c_[t.usd, -est]))
    monkeypatch.setattr(AM, "good_enough", lambda d, tau: False)
    a, b = AM.agentqo(t, budget, seed), AL.aq_l(t, budget, seed, t.usd[:, None], np.ones((t.P, 1)))
    assert a["evals"] == b["evals"] and a["usd"] == b["usd"]


def test_drop_needs_a_pair_no_dearer_and_no_slower():
    """Cheap and slow, or fast and dear, never prunes: only a pair at least as good on both predictions does."""
    t = toy(3, seed=1)
    acc = t.correct.copy()
    t.correct[:] = acc[0]                                                     # every plan equally accurate
    t.__post_init__()
    n = 3 * AM.natural_budget(t)
    trade = AL.aq_l(t, n, 0, np.arange(t.P)[:, None] * 1., -np.arange(t.P)[:, None] * 1.)
    assert trade["steps"]["dropped"] == 0 and len(trade["pairs"]) == t.P
    dom = AL.aq_l(t, n, 0, np.arange(t.P)[:, None] * 1., np.arange(t.P)[:, None] * 1.)
    assert [p for p, _ in dom["pairs"]] == [0]


def test_candidates_front_plus_quartile_representatives():
    est = np.array([.9, .5, .6, .7])
    cost, p95 = np.array([[4., 4.], [1., 1.], [2., 2.], [3., 3.]]), np.array([[8., 7.], [2., 1.], [4., 3.], [6., 5.]])
    reps, order = AL.candidates(est, cost, p95)
    assert reps == [2 * 1 + 1, 2 * 2 + 1, 2 * 3 + 1, 2 * 0 + 1] and order == [1, 7, 5, 3]


# ---------------------------------------------------------------- (ii) cautious accuracy
def test_ii_lcb_tends_to_the_mean():
    gap = [.7 - AL.lcb(.7, n) for n in (25, 100, 1000, 10 ** 6)]
    assert all(a > b > 0 for a, b in zip(gap, gap[1:])) and gap[-1] < 1e-3
    p = 18.5 / 27
    assert AL.lcb(.7, 25) == pytest.approx(.7 - 1.645 * math.sqrt(p * (1 - p) / 25))
    assert AL.lcb(1.0, 25) < 1 and AL.lcb(0.0, 25) < 0


# ---------------------------------------------------------------- (iv) enumeration
@pytest.mark.parametrize("T", [2, 3])
def test_iv_enum_orders_like_nsga2_when_it_visits_every_plan(T, monkeypatch):
    t = toy(3, T, seed=3, noise=True)
    budget, seen = int(.6 * t.P * t.Q), []
    orig = AM.pick
    monkeypatch.setattr(AM, "pick", lambda F, k: (seen.append(np.asarray(F)[orig(F, k)]), orig(F, k))[1])
    r, n = AV.visited(t, budget, 0)
    e = AV.enum(t, budget, 0)
    assert n == t.P and np.array_equal(seen[0], seen[1])
    assert len(np.unique(seen[0], axis=0)) == t.P                              # no ties, so the plans are in the same order too
    assert r == e == AM.agentqo(t, budget, 0)


# ---------------------------------------------------------------- (v) latsim-B
def token_rows(agents, sources, T, Q, rng, spill=0):
    """h3_calls-like rows. Completion depends on the agent's own tier (plus `spill` per upgraded earlier agent); a prompt is a
    base plus the inserted outputs."""
    own = {(a, k): rng.integers(20, 200, Q) for a in agents for k in range(T)}
    base = {a: rng.integers(100, 300, Q) for a in agents}
    rows, genomes = [], {}
    for g in itertools.product(range(T), repeat=len(agents)):
        plan = "p" + "".join(map(str, g))
        genomes[plan] = "".join(map(str, g))
        c = {a: own[(a, k)] + spill * sum(g[:i]) for i, (a, k) in enumerate(zip(agents, g))}
        for j in range(Q):
            for a, k in zip(agents, g):
                p = base[a][j] + sum(m * c[u][j] for u, m in sources[a].items())
                rows.append((plan, f"q{j}", a, f"m{k}", p, c[a][j]))
    return pd.DataFrame(rows, columns=["plan", "task_id", "node_id", "model", "prompt_tokens", "completion_tokens"]), genomes


PAR = {f"m{k}": {"o": .01, "c": 1e-4 * (k + 1), "a": .004 * (k + 1), "b": 1e-4, "e": 1e-3} for k in range(3)}
AG = ["a", "b", "c"]
SRC = {"a": Counter(), "b": Counter({"a": 1}), "c": Counter({"a": 1, "b": 1})}


def own_problems(rows, plan):
    g = rows[rows.plan == plan]
    return [list(zip(x.model, x.prompt_tokens.astype(float), x.completion_tokens.astype(float))) for _, x in g.groupby("task_id", sort=False)]


@pytest.mark.parametrize("T", [2, 3])
def test_v_latsim_b_equals_latsim_on_the_probe_plans(T):
    rows, genomes = token_rows(AG, SRC, T, 24, np.random.default_rng(0))
    pr = B.make_probes(rows, genomes, AG, SRC)
    betas = {("m1", "m0"): 2., ("m0", "m1"): 1.}
    n = 0
    for plan, g in genomes.items():
        mine = pr.problems([int(c) for c in g], range(24))
        assert mine == own_problems(rows, plan)                    # lengths depend on the own tier only: exact on EVERY plan
        n += sum(c != "0" for c in g) <= 1
        assert simulate(mine, PAR, 8, betas) == simulate(own_problems(rows, plan), PAR, 8, betas)
    assert n == 1 + 3 * (T - 1)


def test_v_when_lengths_spill_over_only_all_small_is_exact_and_nothing_else_is_read():
    """Real outputs change when an earlier agent is upgraded. The registered rule then takes all-small's lengths for the later
    agents: all-small stays exact, an upgraded agent's own call stays exact, and other plans' rows are never read."""
    rows, genomes = token_rows(AG, SRC, 2, 10, np.random.default_rng(1), spill=7)
    pr = B.make_probes(rows, genomes, AG, SRC)
    assert pr.problems([0, 0, 0], range(10)) == own_problems(rows, "p000")
    got, true = pr.problems([1, 0, 0], range(10)), own_problems(rows, "p100")
    small = own_problems(rows, "p000")
    assert all(x[0] == y[0] and x[1][2] == s[1][2] != y[1][2] for x, y, s in zip(got, true, small))
    bad = rows.copy()
    bad.loc[~bad.plan.isin(["p000", "p100", "p010", "p001"]), ["prompt_tokens", "completion_tokens"]] = -10 ** 9
    p2 = B.make_probes(bad, genomes, AG, SRC)
    assert all(pr.problems(g, range(10)) == p2.problems(g, range(10)) for g in itertools.product(range(2), repeat=3))


def test_strict_source_uses_no_timed_problem():
    pr = B.Probes([], [], [f"q{i}" for i in range(200)], {}, {}, {})
    a = B.strict(pr)
    assert len(set(a)) == 64 and min(a) >= 64 and a == B.strict(pr) and B.timed(pr) == list(range(64))


def test_text_sources_are_what_the_prompts_insert():
    m, h, i, c = (B.setting_sources(s) for s in ("math_q15_7", "hotpot_q15_7", "hotpot_iso_q15_7", "complex_q15_7"))
    assert m["step_3"] == Counter(planner=1, step_1=1, step_2=1) and m["aggregator"] == Counter(step_3=1) and m["verifier"] == Counter(aggregator=1)
    assert h["verifier"] == Counter(aggregator=1) and i["verifier"] == Counter(aggregator=1, hop_1=1, hop_2=1)
    assert c["aggregator"] == Counter(step_1_2=1, step_2_2=1) and c["formatter"] == Counter(verifier=1)


# ---------------------------------------------------------------- E2 deployment, E4, E5, E6, E7, D
def test_q_never_uses_the_deployed_setting():
    m = pd.DataFrame({"test": "X1", "setting": ["a"] * 10 + ["b"] * 10, "meas_p95": [9.] * 10 + [1.2] * 10, "latsim_B_p95": 1.})
    q = e2.margins(m, ["a", "b"]).set_index("setting").q
    assert q["a"] == pytest.approx(.2) and q["b"] == pytest.approx(8.)


def test_dep_rule_with_margin():
    from scripts.v2.liu import dep as D
    ns = D.namespace()
    acc = pd.Series({"all_large": .8, "x": .79})
    p95 = {(p, pl): v for p, a, b in (("all_large", 2., 2.), ("x", 1.9, 3.)) for pl, v in (("separate", a), ("shared", b))}
    cost = {(p, pl): v for p, a, b in (("all_large", 5., 5.), ("x", 2., 1.)) for pl, v in (("separate", a), ("shared", b))}
    ns["TR"] = {"s": dict(plans=["all_large", "x"], acc=acc, p95=p95, cost=cost, pp95=p95, pcost=cost, new=acc[:0])}
    rows = pd.DataFrame([{"setting": "s", "seed": 0, "budget": "0.1", "eps": "", "plans": "x"}])
    a = D.ours(ns, "v", rows, lambda r: {"x": .79}).set_index(["d", "c"])
    b = D.ours(ns, "v", rows, lambda r: {"x": .79}, {"s": .1}).set_index(["d", "c"])
    assert a.loc[(3., 1.), "plan"] == "x" and a.loc[(3., 1.), "placement"] == "separate" and a.loc[(1.34, 1.), "plan"] == "x"
    assert b.loc[(3., 1.), "fallback"] and not b.loc[(3., 1.25), "fallback"] and b.loc[(3., 2.), "placement"] == "shared"
    assert ns["TR"]["s"]["pp95"] is p95                                       # the margin is undone after the call


def test_makespan_is_the_simulators_closed_loop():
    from scripts.v2.liu import dep as D
    assert D.makespan([3., 1., 1., 1.], 2) == 3. and D.makespan([1., 1., 5.], 2) == 6.


def test_e4_selection_and_bound():
    G = np.array(list(itertools.product(range(2), repeat=4)))
    c = np.zeros((16, 100))
    c[:, :50], c[15, :80], c[1, :78], c[2, :60] = 1, 1, 1, 1
    usd = np.tile(1. + G.sum(1)[:, None], (1, 100))
    assert e4.select(G, c, usd, .03) == (15, 1) and e4.select(G, c, usd, .01) == (15, None)
    assert e4.test(np.zeros(200), .03) == (0., 0., True) and not e4.test(-np.r_[np.ones(10), np.zeros(90)], .03)[2]


def test_pair_rules_and_frozen_equivalence():
    t = toy(4, seed=2, noise=True)
    g = {"a0": [], "a1": ["a0"], "a2": ["a1"], "a3": ["a2"]}
    budget = int(.6 * t.P * t.Q)
    I = AV.interactions(t)
    f = AV.with_pairs(t, budget, 0, "frozen")
    r = AM.agentqo(t, budget, 0)
    assert f["rows"] == r["rows"] and f["evals"] == r["evals"] and len(f["pairs"]) == 3
    assert AV.with_pairs(t, budget, 0, "adjacent", g=g)["pairs"] == [((2, 1), (3, 1)), ((1, 1), (2, 1)), ((0, 1), (1, 1))]
    o = AV.with_pairs(t, budget, 0, "oracle", I)["pairs"]
    assert min(abs(I[p]) for p in o) >= max(abs(v) for p, v in I.items() if p not in o)
    assert len(set(AV.with_pairs(t, budget, 0, "random")["pairs"])) == 3 and AM.combinations is itertools.combinations
    for s in range(20):                                                       # recorded pairs are keys of I, whatever order AgentQO lists them in
        assert set(AV.with_pairs(t, budget, s, "frozen")["pairs"]) <= set(I)
    x = (0, 1), (1, 1)
    acc = lambda *u: t.acc[t.row([1 if i in u else 0 for i in range(4)])]  # noqa: E731
    assert I[x] == pytest.approx(acc(0, 1) - acc(0) - acc(1) + acc())


def test_tolerance_is_restored_and_reaches_every_step():
    t = toy(4, Q=300, seed=4, noise=True)
    old = AM.CONFIG["tau"]
    with pytest.raises(RuntimeError):
        with AV.tolerance(.05):
            assert AM.CONFIG["tau"] == .05 and SC.passing.__defaults__ == SC.race.__defaults__ == (.05,)
            raise RuntimeError
    assert AM.CONFIG["tau"] == old and SC.passing.__defaults__ == SC.race.__defaults__ == (old,)
    evals = {}
    for tau in (.005, .2):
        with AV.tolerance(tau):
            evals[tau] = AM.agentqo(t, 3 * AM.natural_budget(t), 0)["evals"]
    assert evals[.2] < evals[.005]


def test_overlap_of_a_run():
    c = pd.DataFrame({"model": ["s", "s", "l"], "request_start_s": [0., 5., 3.], "request_end_s": [4., 10., 6.]})
    r = e6.busy(c, "s")
    assert r == {"omega": pytest.approx(.2), "u_small": pytest.approx(.9), "u_other": pytest.approx(.3), "models": 2}
    assert e6.busy(c[c.model == "s"], "s")["omega"] == 0


def test_optimism_and_trace():
    c = np.array([[1., 1, 0, 0], [0., 0, 0, 0]])
    assert d.optimism(c, 0, 1, np.array([0, 1]), np.array([2, 3])) == 1.
    rng = np.random.default_rng(0)
    pr = [[(f"m{k}", float(rng.integers(50, 300)), float(rng.integers(20, 90))) for k in (0, 0, 1)] for _ in range(2)]
    t, lat = d.trace(pr, ["x", "y", "z"], PAR, {("m1", "m0"): 2., ("m0", "m1"): 1.}, 2)
    assert len(t) == 6 and sorted(t.groupby("problem")["finish seen by the workflow (s)"].max()) == pytest.approx(sorted(lat))


def test_every_script_refuses_without_the_tag(monkeypatch):
    from scripts.v2.liu import e1, e3, e5, e7
    monkeypatch.setattr(common, "TAG", "no-such-tag")
    monkeypatch.setattr(common.require_tag, "__defaults__", ("no-such-tag",))
    for m in (d, e1, e2, e3, e4, e5, e6, e7):
        with pytest.raises(SystemExit, match="REFUSED"):
            m.main()


def test_bootstrap_and_percentile_helpers():
    assert np.allclose(common.boot_mean(np.full(30, .2)), .2) and len(common.boot_mean(np.arange(5.))) == 10_000
    assert pct([1, 2, 3], .5) == 2 and json.dumps(common.X1_GLOB)


def test_jobs_run_end_to_end_on_a_toy_table(monkeypatch):
    """The per-seed jobs of E2, E4 and E5 on toy tables: plumbing only."""
    from agentqo.baselines import tables as T
    from scripts.v2.liu import e5
    t = toy(4, Q=200, seed=5, noise=True)
    t.name, t.new_correct = "math_q15_7", t.correct[:, ::-1].copy()
    monkeypatch.setattr(T, "load", lambda s: t)
    monkeypatch.setattr(AV, "adjacent_pairs", lambda *a, **k: [((2, 1), (3, 1)), ((1, 1), (2, 1)), ((0, 1), (1, 1))])
    r = e5.job("math_q15_7", 0)
    assert len(r) == 12 and {x["rule"] for x in r} == set(e5.RULES)
    assert sum(x["rank"] == 1 for x in e5.table_I("math_q15_7")) == 1
    a, b = e4.job("math_q15_7", None), e4.job("math_q15_7", 3)
    assert len(a) == len(b) == 3 and a[0]["nB"] == 200 and b[0]["nA"] == b[0]["nB"] == 100
    pls = ("separate", "shared")
    rng = np.random.default_rng(0)
    tr = {k: {(p, q): float(v) for p in t.plans for q, v in zip(pls, 1 + rng.random(2))} for k in ("pp95", "pcost", "p95", "cost")}
    e2._CTX.update(ns={"TR": {"math_q15_7": tr}, "PLACEMENTS": pls}, m=None)
    reg = pd.DataFrame([{"seed": 0, "budget": b, "plans": ";".join(t.plans[:3]), "est": ".5;.6;.7", "evaluations": 9} for b in e2.BUDGETS])
    monkeypatch.setattr(e2.pd, "read_csv", lambda *a, **k: reg)
    monkeypatch.setattr(e2, "BUDGETS", ("0.1", "0.05"))
    try:
        x = pd.DataFrame(e2.job("math_q15_7", 0))
    finally:
        e2._CTX.clear()
    assert len(x) == 4 and x.hv3_ratio.between(0, 1 + 1e-9).all()
    for _, y in x[x.method == "AQ-L"].iterrows():
        assert len(y.plans.split(";")) == len(y.est.split(";")) == len(y.n.split(";"))
        assert all(0 <= v <= .9 + .2 for f in e2.estimators().values() for v in f(y).values())

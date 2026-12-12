"""Split confirmation (prereg-split-v1): leak, budget, determinism, edge cases, synthetic bias check. Synthetic data only."""
import builtins
import inspect
import io
import itertools
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agentqo.split_confirm as SC  # noqa: E402
import agentqo.split_confirm_score as SS  # noqa: E402
from agentqo.baselines.agentqo_method import good_enough  # noqa: E402
from agentqo.baselines.tables import Table  # noqa: E402

NEW_PATH = re.compile(r"_new\.parquet|/X2(_vmB)?/|/X8/|/X9_vmB/|/X11/")


def synth(n=4, Q=200, Qnew=200, seed=0, p=None):
    """2-tier table: plan accuracy p (default: 0.5 + 0.06 x upgrades, all-large best), cost rises with upgrades."""
    rng = np.random.default_rng(seed)
    G = np.array(list(itertools.product([0, 1], repeat=n)), dtype=np.int8)
    p = np.clip(0.5 + 0.06 * G.sum(1), 0, 1) if p is None else np.asarray(p)
    names = ["+".join(f"a{i}={'large' if k else 'small'}" for i, k in enumerate(g)) for g in G]
    base = 1e-4 * (1 + 4 * G.sum(1))[:, None]
    mk = lambda q: ((rng.random((len(G), q)) < p[:, None]).astype(float), base * rng.uniform(0.8, 1.2, (len(G), q)))  # noqa: E731
    c, u = mk(Q)
    nc, nu = mk(Qnew)
    t = Table("syn", [f"a{i}" for i in range(n)], ["small", "large"], names, G, [f"q{i}" for i in range(Q)], c, u,
              np.ones_like(c))
    return t, {"correct": nc, "cost": nu}, p


# ------------------------------------------------------------------------------------------------ 1. leak
def write_parquets(root: Path, setting="math_syn"):
    t, new, _ = synth(n=6, Q=60, Qnew=40)
    for split, (c, u, tasks) in {"eval": (t.correct, t.cost, t.tasks), "new": (new["correct"], new["cost"],
                                                                            [f"n{i}" for i in range(40)])}.items():
        rows = [(pl, "".join(map(str, g)), tk, split, c[i, j], u[i, j], 1.0)
                for i, (pl, g) in enumerate(zip(t.plans, t.genomes)) for j, tk in enumerate(tasks)]
        pd.DataFrame(rows, columns=["plan", "genome", "task_id", "split", "correct", "cost_usd", "latency_s"]).to_parquet(
            root / f"{setting}_{split}.parquet", index=False)
    return setting


@pytest.fixture
def opened(monkeypatch):
    paths = []
    rp, rt = pd.read_parquet, __import__("pyarrow.parquet", fromlist=["x"]).read_table
    o, io_o = builtins.open, io.open
    monkeypatch.setattr(pd, "read_parquet", lambda f, *a, **k: (paths.append(str(f)), rp(f, *a, **k))[1])
    import pyarrow.parquet as pq
    monkeypatch.setattr(pq, "read_table", lambda f, *a, **k: (paths.append(str(f)), rt(f, *a, **k))[1])
    monkeypatch.setattr(builtins, "open", lambda f, *a, **k: (paths.append(str(f)), o(f, *a, **k))[1])
    monkeypatch.setattr(io, "open", lambda f, *a, **k: (paths.append(str(f)), io_o(f, *a, **k))[1])
    return paths


def test_leak_selection_never_opens_new_problem_files(tmp_path, opened):
    s = write_parquets(tmp_path)
    t = SC.load_eval(s, root=tmp_path)
    assert not hasattr(t, "new_acc")                      # the selection table carries no new-problem data
    for f in (0.1, 0.3):
        SC.aq_full(t, f, 0)
        SC.aq_split(t, f, 0)
    assert any(p.endswith(f"{s}_eval.parquet") for p in opened)
    assert not [p for p in opened if NEW_PATH.search(p)], [p for p in opened if NEW_PATH.search(p)]
    SS.load_new(s, t.plans, root=tmp_path)                # positive control: the recorder does see a new-problem read
    assert any(NEW_PATH.search(p) for p in opened)


def test_leak_selection_module_has_no_path_to_new_data():
    """No import of the scoring module and no string literal naming new-problem data (docstrings aside)."""
    import ast
    tree = ast.parse(inspect.getsource(SC))
    mods = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    mods += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    assert not [m for m in mods if "score" in m]
    docs = {id(b.body[0].value) for b in ast.walk(tree) if isinstance(b, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and b.body and isinstance(b.body[0], ast.Expr) and isinstance(b.body[0].value, ast.Constant)}
    lits = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
    assert not [s for s in lits if re.search(r"_new|\bnew\b|X2|X8|X9_vmB|X11", s)]


# ------------------------------------------------------------------------------------------------ 2. budget
def round_cells(rounds, ref):
    out, prev = 0, 0
    for r in rounds:
        out += (r["problems"] - prev) * (len([x for x in r["plans"] if x["plan"] != ref]) + 1)
        prev = r["problems"]
    return out


@pytest.mark.parametrize("f", [0.05, 0.1, 0.3])
def test_budget_caps(f):
    t, _, _ = synth()
    E = int(f * t.P * t.Q)
    for seed in range(6):
        a = SC.aq_full(t, f, seed)
        assert a["na"] or a["cells_A"] == int(a["seen"].sum()) <= E
        b = SC.aq_split(t, f, seed)
        if b["na"]:
            continue
        assert b["cells_A"] == int(b["seen_A"].sum()) <= int(0.6 * E)
        assert b["cells_B"] == round_cells(b["rounds"], b["ref"]) <= int(0.4 * E)
        assert b["cells_A"] + b["cells_B"] <= E
        assert not set(b["A"]) & set(b["B_order"]) and len(b["A"]) + len(b["B_order"]) == t.Q


# ------------------------------------------------------------------------------------------------ 3. determinism
def test_determinism():
    t, _, _ = synth()
    for seed in (0, 7):
        x, y = SC.aq_split(t, 0.1, seed), SC.aq_split(t, 0.1, seed)
        assert np.array_equal(x["A"], y["A"]) and np.array_equal(x["B_order"], y["B_order"])
        assert x["S"] == y["S"] and x["pick"] == y["pick"] and x["rounds"] == y["rounds"]
        assert SC.aq_full(t, 0.1, seed)["pick"] == SC.aq_full(t, 0.1, seed)["pick"]
    assert not np.array_equal(SC.split(200, 0)[1], SC.split(200, 1)[1])


# ------------------------------------------------------------------------------------------------ 4. edge cases
def test_interval_is_agentqos():
    rng = np.random.default_rng(0)
    for _ in range(200):
        d = rng.integers(-1, 2, rng.integers(25, 120)).astype(float)
        assert (SC.interval(d)[1] <= SC.TAU) == good_enough(d, SC.TAU)
    assert SC.interval(np.zeros(25)) == pytest.approx((-1.96 * 0.5 / 5, 1.96 * 0.5 / 5))


def toy(correct, cost):
    c = np.asarray(correct, float)
    return Table("toy", ["a0"], ["small", "large"], [f"p{i}" for i in range(len(c))], np.arange(len(c))[:, None] % 2,
                 [f"q{j}" for j in range(c.shape[1])], c, np.tile(np.asarray(cost, float)[:, None], (1, c.shape[1])),
                 np.ones_like(c))


def test_nothing_passes_on_A():
    t = toy([[0] * 30, [1] * 30, [0] * 30], [1, 3, 2])       # row 1 is the reference; rows 0 and 2 are far worse
    seen = np.ones((3, 30), bool)
    assert SC.passing(t, seen, [0, 2], 1) == []              # -> AQ-full / shortlist empty -> pick = all-large


def test_k_larger_than_qualifying():
    t = toy([[1] * 30, [1] * 30, [0] * 30, [1] * 30], [1, 4, 2, 3])
    seen = np.ones((4, 30), bool)
    assert SC.passing(t, seen, [0, 2, 3], 1)[: SC.K] == [0, 3]


def test_all_large_cheapest_qualifying_stops_and_picks_it():
    rng = np.random.default_rng(1)
    c = (rng.random((3, 100)) < 0.7).astype(float)
    key = lambda p, used: ({1: 0.5, 2: 0.9}[p], p)  # noqa: E731   all-large (row 1) cheapest
    r = SC.race(c, key, [1, 2], 1, np.arange(100), 4, 10 ** 6)
    assert r["pick"] == 1 and r["stop"] == "early stop" and len(r["rounds"]) == 1


def test_race_exhausts_B():
    rng = np.random.default_rng(2)
    ref = (rng.random(89) < 0.7).astype(float)
    c = np.vstack([ref, ref, ref[::-1]])                     # plan 2: same accuracy, other problems -> wide interval
    key = lambda p, used: ({0: 0.1, 2: 0.2}.get(p, 0.9), p)  # noqa: E731
    R = SC.rounds_max(89, 10 ** 6, 2)
    assert R == 4
    r = SC.race(c, key, [2, 0], 1, np.arange(89), R, 10 ** 6)
    assert r["stop"] == "B exhausted" and len(r["used"]) == 89 and r["rounds"][-1]["problems"] == 89


def test_R_zero_and_cap():
    assert SC.rounds_max(200, 256, 5) == 0
    t, _, _ = synth()
    b = SC.aq_split(t, 0.01, 0)
    assert b["na"] or b["R"] > 0 or (b["pick"] == b["ref"] and b["cells_B"] == 0)


# ------------------------------------------------------------------------------------------------ 5. synthetic bias
def test_bias_sanity_selection_bias_on_A_not_on_B():
    """Many near-tied plans just below all-large: the shortlist chosen on A looks better on A than it is (bias_A > 0);
    the untouched half B is unbiased (bias_B ~ 0)."""
    n = 4
    G = np.array(list(itertools.product([0, 1], repeat=n)))
    p = np.where(G.sum(1) == n, 0.70, 0.70 - 0.03 + 0.004 * G.sum(1))   # all near-tied, all below all-large
    dA, dB, units = [], [], []
    for seed in range(40):
        t, new, _ = synth(n=n, Q=200, Qnew=2000, seed=seed, p=p)
        b = SC.aq_split(t, 0.3, seed)
        if b["na"]:
            continue
        tA = SC.sub(t, b["A"])
        Bcols = b["B_order"]
        for pl in b["S"]:
            if pl == b["ref"]:
                continue
            d = SS.deltas(tA.correct, b["seen_A"], pl, b["ref"], new["correct"])
            dA.append(d["d_sel"] - d["d_new"])
            dB.append((t.correct[pl, Bcols] - t.correct[b["ref"], Bcols]).mean() - d["d_new"])
            units.append(seed)
    assert len(units) >= 30
    mA, loA, hiA = SS.cluster_ci(np.array(dA), np.array(units), 2000)
    mB, loB, hiB = SS.cluster_ci(np.array(dB), np.array(units), 2000)
    print("BIAS", len(units), "A", round(mA, 4), round(loA, 4), round(hiA, 4), "B", round(mB, 4), round(loB, 4), round(hiB, 4))
    assert loA > 0, (mA, loA, hiA)
    assert loB <= 0 <= hiB and abs(mB) < 0.6 * mA, (mB, loB, hiB, mA)


def test_score_rules():
    new = {"correct": np.array([[1, 1, 0, 0], [1, 1, 1, 1], [1, 1, 1, 0]], float), "cost": np.array([[1.0] * 4, [3.0] * 4, [2.0] * 4])}
    s = SS.score(new, pick=2, ref=1, small=0)
    assert s["failure"] and s["extra_cost_share"] == pytest.approx(0.5) and s["gap_to_ref"] == pytest.approx(-0.25)
    assert not SS.score(new, pick=1, ref=1, small=0)["failure"]


def test_race_stops_when_every_plan_is_dropped():
    ref = np.ones(200)
    c = np.vstack([ref, np.zeros(200)])                      # plan 1 is far worse: dropped in round 1
    r = SC.race(c, lambda p, used: (p, p), [1], 0, np.arange(200), 8, 10 ** 6)
    assert r["stop"] == "all dropped" and len(r["rounds"]) == 1 and r["cells"] == 2 * 25 and r["pick"] == 0

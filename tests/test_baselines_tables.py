"""STEP 0 replay tables: completeness, accuracy against h3_plans.csv, cost against P6, latency never filled in."""
import sys
from pathlib import Path

import numpy as np
import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("pyarrow")
from agentqo.baselines import tables as T  # noqa: E402

pytestmark = pytest.mark.skipif(not (T.TABLES / "math_q15_7.parquet").exists(), reason="replay tables not built")


@pytest.mark.parametrize("s", T.SETTINGS)
def test_complete_and_accurate(s):
    df = pd.read_parquet(T.TABLES / f"{s}.parquet")
    assert not df.duplicated(["plan", "task_id", "split"]).any()
    assert not df.isna().any().any()
    ev, _, new = T.SETTINGS[s]
    for split, d in (("eval", ev), ("new", new)):
        x = df[df.split == split]
        if d is None:
            assert x.empty
            continue
        assert len(x) == x.plan.nunique() * x.task_id.nunique()        # every (plan, task) exactly once
        want = pd.read_csv(T.V2 / d / "h3_plans.csv").set_index("plan").accuracy
        got = x.groupby("plan").correct.mean()
        assert set(want.index) == set(got.index)
        assert np.allclose(got, want[got.index], atol=1e-9)
    assert not set(df[df.split == "eval"].task_id) & set(df[df.split == "new"].task_id)


@pytest.mark.parametrize("s", T.SETTINGS)
def test_cost_matches_p6(s):
    c = T.cost_check(s, pd.read_parquet(T.TABLES / f"{s}.parquet"))
    assert c["within_1pct"], c


@pytest.mark.parametrize("s", ["hotpot_iso_q15_7", "math_tiers", "complex_q15_7"])
def test_load(s):
    t = T.load(s)
    assert t.P == len(t.tiers) ** t.n
    assert t.plans[t.all_small] == "all_small" and t.plans[t.all_large] in ("all_large", "+".join(f"{a}=large" for a in t.agents))
    assert t.usd.argmin() == t.all_small


def test_latency_flags():
    n = 0
    for f in T.TABLES.glob("*_latency.parquet"):
        d = pd.read_parquet(f)
        assert not d.duplicated(["plan", "placement", "k"]).any()
        assert ((d.flag == "measured") == d.measured_p95.notna()).all()
        n += ((d.k == 16) & d.measured_p95.notna()).sum()
    assert n == 938                                                     # the X1 K=16 measurements


def test_graphs_match_workflows():
    sys.path.insert(0, str(Path(T.ROOT)))
    from scripts.run_real_pipeline import WORKFLOWS
    for k in ("math", "hotpot", "complex"):
        assert {n: list(x.inputs) for n, x in WORKFLOWS[k][1]().nodes.items()} == T.GRAPHS[k]


def test_critical_path():
    g = {"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"]}
    assert T.critical_path(g, {"a": 1.0, "b": 5.0, "c": 2.0, "d": 1.0}) == 7.0

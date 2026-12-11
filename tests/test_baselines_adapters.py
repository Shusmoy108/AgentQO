"""Adapter fidelity: on a toy table with a known best plan, each original finds it, and every value an adapter hands to
the original equals the table value. Each check runs in that baseline's own environment (skipped if it is missing)."""
import json
import os
import subprocess
from itertools import product
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pandas")
from agentqo.baselines.tables import Table, export_matrices  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "third_party" / ".venvs"
AGENTS = ["planner", "hop_1", "hop_2", "aggregator", "verifier"][:3]


def toy() -> Table:
    """acc = 0.3 + 0.5 a0 + 0.05 a1 - 0.1 a2 on 40 problems. Best accuracy: a0+a1 large ("110"); cheapest plan within 1%
    of all_large: only a0 large ("100"); exhaustive front: 000, 100, 110."""
    g = np.array(list(product([0, 1], repeat=3)), dtype=np.int8)
    Q = 40
    acc = 0.3 + 0.5 * g[:, 0] + 0.05 * g[:, 1] - 0.1 * g[:, 2]
    correct = (np.arange(Q)[None, :] < np.round(acc * Q)[:, None]).astype(float)
    cost = ((1 + 9 * g) * 1e-4).sum(1)[:, None] * (1 + 0.01 * np.arange(Q))[None, :]
    return Table("toy", AGENTS, ["small", "large"], ["".join(map(str, x)) for x in g], g, [str(i) for i in range(Q)],
                 correct, cost, cost * 1000)


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    t = toy()
    d = export_matrices(t, tmp_path_factory.mktemp("toy") / "toy")
    np.save(d / "agent_cost_usd.npy", np.repeat(t.cost[:, :, None] / 3, 3, axis=2))
    return t, d


def run(venv, code, cwd=None):
    py = V / venv / "bin" / "python"
    if not py.exists():
        pytest.skip(f"{venv} environment not built")
    env = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1")
    p = subprocess.run([str(py), "-c", code], cwd=cwd or ROOT, env=env, capture_output=True, text=True, timeout=1800)
    assert p.returncode == 0, p.stderr[-3000:]
    return json.loads(p.stdout.strip().splitlines()[-1])


def raw(venv, module, args, tmp):
    out = tmp / f"{module}.csv"
    py = V / venv / "bin" / "python"
    if not py.exists():
        pytest.skip(f"{venv} environment not built")
    env = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1")
    p = subprocess.run([str(py), "-m", f"agentqo.baselines.adapters.{module}", *map(str, args), "--out", str(out)],
                       cwd=tmp, env=env, capture_output=True, text=True, timeout=1800)
    assert p.returncode == 0, p.stderr[-3000:]
    import csv
    return list(csv.DictReader(out.open()))


def test_agentopt_values_and_cc_gittins(data, tmp_path):
    t, d = data
    got = run("agentopt", f"""
import json, sys; sys.path.insert(0, 'third_party/agentopt')
from experiments.combined_objective.offline_radial_gittins import load_scope
m, q, tab = load_scope('{d}')
print(json.dumps([[[tab[a][i].score, tab[a][i].cost] for i in q] for a in m]))""")
    assert np.array_equal(np.array(got)[:, :, 0], t.correct) and np.array_equal(np.array(got)[:, :, 1], t.cost)
    rows = raw("agentopt", "agentopt", [d, "cc_gittins", 0], tmp_path)
    natural = next(r for r in rows if r["budget"] == "natural")["plans"].split(";")
    assert {"000", "100", "110"} <= set(natural)


def test_scope_values_and_scope_finds_cheapest_feasible(data, tmp_path):
    t, d = data
    got = run("scope", f"""
import json
from agentqo.baselines.adapters.scope import ReplayBenchmark, SMALL
b = ReplayBenchmark(__import__('pathlib').Path('{d}'))
out = []
for g in {t.genomes.tolist()}:
    cfg = {{a: (SMALL if k == 0 else 'large') for a, k in zip(b.agents, g)}}
    r = b.evaluate(cfg, list(range(40)))
    out.append([[x['performance_score'], sum(x['input_prices'].values()) + sum(x['output_prices'].values())] for x in r])
print(json.dumps(out))""")
    got = np.array(got)
    assert np.array_equal(got[:, :, 0], t.correct) and np.allclose(got[:, :, 1], t.cost, rtol=1e-12)
    rows = raw("scope", "scope", [d, "SCOPEOptimizer", 0, "--eps", 0.01], tmp_path)
    natural = next(r for r in rows if r["budget"] == "natural" and "ref_free" not in r["method"])
    assert natural["plans"].split(";")[-1] == "100"


def test_llmselector_values_and_finds_best(data, tmp_path):
    t, d = data
    got = run("llmselector", f"""
import json
from agentqo.baselines.adapters.llmselector import ReplaySystem
s = ReplaySystem(__import__('pathlib').Path('{d}'))
class A: pass
out = []
for g in {t.genomes.tolist()}:
    a = A(); a.model_list = [['small', 'large'][k] for k in g]; s.allocator = a
    out.append([float(s.generate(q)) for q in range(40)])
print(json.dumps(out))""")
    assert np.array_equal(np.array(got), t.correct)
    rows = raw("llmselector", "llmselector", [d, 0], tmp_path)
    assert next(r for r in rows if r["budget"] == "natural")["plans"] == "110"


def test_malbo_values_and_front(data, tmp_path):
    t, d = data
    got = run("malbo", f"""
import json, numpy as np
from agentqo.baselines.adapters.malbo import ReplayEvaluator
e = ReplayEvaluator(__import__('pathlib').Path('{d}'))
out = []
for g in {t.genomes.tolist()}:
    x = np.concatenate([e.llm_data[e.llm_names.index(['small', 'large'][k])] for k in g])[None]
    out.append(e.evaluate_agent_system(x)[0].tolist())
print(json.dumps(out))""", cwd=ROOT / "third_party" / "MALBO")
    got = np.array(got)
    assert np.allclose(got[:, 0], t.correct.mean(1)) and np.allclose(-got[:, 1], t.cost.sum(1))
    rows = raw("malbo", "malbo", [d, 0], tmp_path)
    assert {"000", "100", "110"} <= set(next(r for r in rows if r["budget"] == "natural")["plans"].split(";"))


def test_atlas_composition():
    got = run("atlas", """
import json, pandas as pd
from agentqo.baselines.adapters.atlas import estimate
p = pd.DataFrame([dict(role=r, tier=t, p99_s=v) for r, t, v in [('planner','small',1.0),('hop_1','small',2.0),('hop_2','large',4.0),
     ('__llm__','small',0.5),('__llm__','large',3.0)]])
lin = estimate(['planner','hop_1','hop_2','aggregator'], ['small','small','large','large'], p, 'p99_s')
ag = ['planner','researcher_1','step_1_1','step_1_2','researcher_2','step_2_1','step_2_2','aggregator','verifier','formatter']
cx = estimate(ag, ['small','large','small','small','small','small','small','small','small','small'], p, 'p99_s')
print(json.dumps([lin, cx]))""")
    assert got[0] == pytest.approx(1000 * (1 + 2 + 4 + 3))                 # stage rows, then the model's pooled row
    assert got[1] == pytest.approx(1000 * (1 + max(3 + .5 + .5, .5 * 3) + .5 * 3))  # planner + slowest branch + chain


def test_reproduction_harness(tmp_path):
    """repro_summary: averages CC-Gittins seeds against the paper within 0.01 and reads SCOPE's RESULT line."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("rs", ROOT / "scripts" / "baselines" / "repro_summary.py")
    rs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rs)
    for seed, (p, r) in enumerate([(0.96, 0.97), (0.97, 0.99)]):
        for b in ("stackoverflow", "hotpotqa"):
            d = tmp_path / f"seed-{seed}" / "exact_axes" / b
            d.mkdir(parents=True)
            targets = [{"target_cost_fraction": f, "pareto_precision": p, "pareto_recall": r} for f in (0.1, 0.3)]
            (d / "result.json").write_text(json.dumps({"plotting": {"targets": targets}}))
    out = {(x["benchmark"], x["cost"]): x for x in rs.ccg(tmp_path)}
    assert out[("stackoverflow", 0.1)]["pass"] and out[("stackoverflow", 0.1)]["runs"] == 2   # mean 0.965/0.98
    assert not out[("hotpotqa", 0.1)]["pass"]                                                  # recall 0.98 vs 0.58
    f = tmp_path / "log.txt"
    f.write_text('noise\nRESULT {"identical_in_order": 10}\n')
    assert rs.result_line(f) == {"identical_in_order": 10}
    f.write_text("still running\n")
    assert "not finished" in rs.result_line(f)["status"]

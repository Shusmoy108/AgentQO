"""Best truly feasible cost (full-Q eval from their cache, scope_repro's rule) of published SCOPE trajectories. Read-only.

    cd third_party/SCOPE_osf/x && PYTHONPATH=../../SCOPE ../../.venvs/scope/bin/python ../../../scripts/baselines/scope_score_published.py workspace/SCOPEOptimizer++_text-to-sql_42.json
"""
import json, sys, types
stub = types.ModuleType("src.benchmarks.unidm.unidm_benchmark")
stub.UniDMDataTransformationBenchmark = stub.UniDMDataImputationBenchmark = None
sys.modules[stub.__name__] = stub
from src.benchmarks.din_sql.DINSQLBenchmark import DINSQLBenchmark
from src.cli import batch_experiments as be
from run import WORKFLOW_CONFIGS
def no_calls(self, *a, **k): raise RuntimeError("NOT IN CACHE")
DINSQLBenchmark._evaluate_queries = no_calls
cfg = dict(WORKFLOW_CONFIGS["text-to-sql"])
bench = be._build_benchmark("text-to-sql", cfg["dataset"], cfg["concurrent_tasks"])
Q = list(range(len(bench.test_data)))
def ca(c):
    r = bench.evaluate(c, index=Q)
    return sum(sum(x["input_prices"].values()) + sum(x["output_prices"].values()) for x in r) / len(r), sum(x["performance_score"] for x in r) / len(r)
ref_c, ref_s = ca({a: "gpt-5.2" for a in ["schema_linking", "classification", "execution", "debug"]})
thr = ref_s * 0.99
print("reference", ref_c, ref_s, "threshold", thr)
for f in sys.argv[1:]:
    recs = json.load(open(f))["recommendations"]
    feas, miss = [], 0
    for r in recs:
        try: k, s = ca(r["config"])
        except RuntimeError: miss += 1; continue
        if s >= thr: feas.append((k, s, r["timestep"]))
    print(f, "recs", len(recs), "not_in_cache", miss, "best_feasible", min(feas) if feas else None, "final", ca(recs[-1]["config"]) if miss == 0 else "?")

"""SCOPE reproduction check: their text-to-sql RQ1 run from their released cache, against their released snapshots.

    cd third_party/SCOPE_osf/x && PYTHONPATH=../../SCOPE ../../.venvs/scope/bin/python ../../../scripts/baselines/scope_repro.py SCOPEOptimizer 42

Nothing in their source is edited. Two things are done from outside:
* run.py cannot be imported: batch_experiments imports src.benchmarks.unidm.unidm_benchmark, which imports
  src.workflows.UniDM, and that package is missing from the pinned commit. text-to-sql does not use it, so the module is
  replaced by an empty stand-in before the import.
* an evaluation that is not in their cache raises instead of calling a model.
"""
import json
import sys
import types

stub = types.ModuleType("src.benchmarks.unidm.unidm_benchmark")
stub.UniDMDataTransformationBenchmark = stub.UniDMDataImputationBenchmark = None
sys.modules[stub.__name__] = stub

from src.benchmarks.din_sql.DINSQLBenchmark import DINSQLBenchmark  # noqa: E402
from src.cli import batch_experiments as be  # noqa: E402
from run import WORKFLOW_CONFIGS  # noqa: E402


def no_model_calls(self, model_config, query_indices, *_):
    raise RuntimeError(f"NOT IN CACHE: {model_config} {len(query_indices)} queries")


DINSQLBenchmark._evaluate_queries = no_model_calls
opt_name, seed = sys.argv[1], int(sys.argv[2])
cfg = dict(WORKFLOW_CONFIGS["text-to-sql"])
bench = be._build_benchmark("text-to-sql", cfg["dataset"], cfg["concurrent_tasks"])
opt = be._build_optimizer_instance(opt_name, bench, seed, cfg["budget"], "text-to-sql", cfg["dataset"], "gpt-5.2", 100)
opt.select_threshold(reference_model="gpt-5.2", eps=0.01)
status = "finished"
try:
    opt.optimize()
except RuntimeError as e:
    status = str(e)
got = [(r.timestep, r.config) for r in opt.recommendations]
# Logging only (fairness log 56): the full ordered recommendation list, for a position-by-position comparison.
json.dump({"optimizer": opt_name, "seed": seed, "status": status, "recommendations": [{"timestep": int(t), "config": c} for t, c in got]},
          open(f"../../.repro/{opt_name}_text-to-sql_{seed}.recommendations.json", "w"), indent=1)   # cwd: SCOPE_osf/x
pub = [(r["timestep"], r["config"]) for r in json.load(open(f"workspace/{opt_name}_text-to-sql_{seed}.json"))["recommendations"]]
same = sum(1 for a, b in zip(got, pub) if a == b)
score = lambda c: bench.evaluate(c, index=list(range(len(bench.test_data))))  # noqa: E731


def cost_acc(c):
    r = score(c)
    return sum(sum(x["input_prices"].values()) + sum(x["output_prices"].values()) for x in r) / len(r), sum(
        x["performance_score"] for x in r) / len(r)


def best(recs):
    out = []
    for _, c in recs:
        try:
            k, s = cost_acc(c)
        except RuntimeError:
            continue
        if s >= opt.threshold:
            out.append(k)
    return min(out) if out else None


print("RESULT", json.dumps({"optimizer": opt_name, "seed": seed, "status": status, "recs_got": len(got), "recs_published": len(pub),
                            "identical_in_order": same, "best_feasible_cost_got": best(got),
                            "best_feasible_cost_published": best(pub), "threshold": opt.threshold}))

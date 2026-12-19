"""SCOPE-LLM-optimizer's optimizers on one replay table. Runs in third_party/.venvs/scope with PYTHONPATH=third_party/SCOPE.

ReplayBenchmark is a SCOPE benchmark (their BaseBenchmark interface) whose evaluate() returns the table's values.
Optimizers are built by their own run.py builder (_build_optimizer_instance) with its defaults for a workflow that is
neither text-to-sql nor dt; the threshold comes from their select_threshold(reference all_large, eps).

    python -m agentqo.baselines.adapters.scope DATA_DIR OPTIMIZER SEED [SEED ...] --out raw.csv

Each (eps, seed) runs once to its natural stop (dollar budget infinite). Their budget is only a stopping test, so the
answer at a budget of E evaluations is the recommendations made while the distinct plan x problem cells evaluated,
the reference's Q included, were <= E. The rows "[ref_free]" do the same without charging the reference.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "third_party" / "SCOPE"))
# run.py's batch module imports a UniDM benchmark whose workflow package is missing from the pinned commit; not used here.
_stub = types.ModuleType("src.benchmarks.unidm.unidm_benchmark")
_stub.UniDMDataTransformationBenchmark = _stub.UniDMDataImputationBenchmark = None
sys.modules[_stub.__name__] = _stub

from src.benchmarks.BaseBenchmark import BaseBenchmark  # noqa: E402
from src.cli import batch_experiments as be  # noqa: E402
from agentqo.baselines import evallog  # noqa: E402  (logging only, when AGENTQO_EVAL_LOG is set: fairness log 200)

BUDGETS = (0.01, 0.05, 0.10, 0.30)
EPS = (0.01, 0.02, 0.05)
OPTIMIZERS = ("SCOPEOptimizer", "SCOPEOptimizer--", "BayesianOptimizer", "ConfigOptimizer", "SafeOptimizer",
              "RandomSearcher", "LLMSelectorOptimizer", "AbacusOptimizer")
# SCOPE's scope++ calibration model is hard-coded; the small tier is shown under that name (see the fairness log).
SMALL = "gemini-2.5-flash-lite"


def _matrix(path: Path) -> np.ndarray:
    return np.loadtxt(path, delimiter=",", skiprows=1, usecols=None, dtype=str)[:, 1:].astype(float)


class ReplayBenchmark(BaseBenchmark):
    def __init__(self, data: Path):
        super().__init__(None)
        meta = json.loads((data / "metadata.json").read_text())
        self.agents = meta["agents"]
        self.models = [SMALL] + meta["tiers"][1:]
        self.plans = list(meta["plans"].values())
        self.acc = _matrix(data / "accuracy_matrix.csv")
        self.lat = _matrix(data / "latency_matrix_seconds.csv")
        self.agent_cost = np.load(data / "agent_cost_usd.npy")
        self.test_data = list(range(self.acc.shape[1]))
        names = [n for n in meta["plans"]]          # 'planner=small + ...' in row order
        self.row = {tuple(p.split("=")[1] for p in n.split(" + ")): i for i, n in enumerate(names)}
        self.calls = []                             # (row, query) in order

    def get_model_configurations(self):
        return {"agent_names": list(self.agents), "supported_models": list(self.models)}

    def get_num_queries(self):
        return len(self.test_data)

    def row_of(self, config) -> int:
        tiers = ["small" if config[a] == SMALL else config[a] for a in self.agents]
        return self.row[tuple(tiers)]

    def evaluate(self, model_config, index=None):
        r = self.row_of(model_config)
        out = []
        for q in index:
            q = int(q)
            self.calls.append((r, q))
            out.append({"performance_score": float(self.acc[r, q]),
                        "input_prices": {a: float(self.agent_cost[r, q, k]) for k, a in enumerate(self.agents)},
                        "output_prices": {a: 0.0 for a in self.agents},
                        "processing_time": float(self.lat[r, q])})
        return out


def build(name: str, bench: ReplayBenchmark, seed: int, setting: str):
    opt = be._build_optimizer_instance(name, bench, seed, math.inf, "replay", setting, "large", 100)
    if name.startswith("SCOPEOptimizer"):
        # Their fixed Phase-1 anchors are two cheap models of their space, not present here (see the fairness log).
        opt.baseline0_model_name = opt.baseline1_model_name = "large"
    return opt


def run(data: Path, name: str, seed: int, eps: float):
    bench = ReplayBenchmark(data)
    setting = json.loads((data / "metadata.json").read_text())["setting"]
    P, Q = bench.acc.shape
    cwd = os.getcwd()
    os.chdir(tempfile.mkdtemp(prefix="scope_"))
    try:
        opt = build(name, bench, seed, setting)
        opt.select_threshold(reference_model="large", eps=eps)
        n_ref = len(bench.calls)
        stop = "natural"
        try:
            opt.optimize()
        except ZeroDivisionError as e:          # recorded, not hidden
            stop = f"error: ZeroDivisionError {e}"
        except RuntimeError as e:               # SCOPEOptimizer's own end state when every plan is fully evaluated
            if "nothing left to choose" not in str(e):
                raise
            stop = f"natural: {e}"
    finally:
        os.chdir(cwd)
    # DEP2 log, in the order cells are charged below: the reference's cells, then every history record
    for r, q in bench.calls[:n_ref]:
        evallog.add(f"s{seed}_e{eps}", bench.plans[r], q, "scope:reference")
    for h in opt.history:
        evallog.add(f"s{seed}_e{eps}", bench.plans[bench.row_of(h.config)], int(h.query), "scope:history")
    # charged cells (and their USD) after each history record; the reference's cells come first
    cost = bench.agent_cost.sum(2)
    ref_cells = set(bench.calls[:n_ref])
    recs = [(r.timestep, bench.row_of(r.config)) for r in opt.recommendations]
    for tag, seen in (("", set(ref_cells)), ("[ref_free]", set())):
        base = len(seen)
        usd = sum(cost[c] for c in seen)
        counts = []
        for h in opt.history:
            cell = (bench.row_of(h.config), int(h.query))
            if cell not in seen and (tag == "" or cell not in ref_cells):
                seen.add(cell)
                usd += cost[cell]
            counts.append((h.timestep, len(seen), usd))
        end = (math.inf, counts[-1][1] if counts else base, counts[-1][2] if counts else usd)
        for f in BUDGETS:
            E = int(math.floor(f * P * Q))
            if base > E:
                yield name + tag, f, 0, 0.0, [], "nothing_within_budget"
                continue
            stop_t, used, spent = end   # the first record that would exceed E stops the run before it
            prev = (base, sum(cost[c] for c in ref_cells) if tag == "" else 0.0)
            for t, c, u in counts:
                if c > E:
                    stop_t, (used, spent) = t, prev
                    break
                prev = (c, u)
            yield name + tag, f, used, spent, [r for t, r in recs if t < stop_t], "budget"
        yield name + tag, "natural", end[1], end[2], [r for _, r in recs], stop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("optimizer", choices=OPTIMIZERS)
    ap.add_argument("seeds", type=int, nargs="+")
    ap.add_argument("--eps", type=float, nargs="+", default=list(EPS))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.data = a.data.resolve()
    a.out = a.out.resolve()
    bench = ReplayBenchmark(a.data)
    setting = json.loads((a.data / "metadata.json").read_text())["setting"]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["method", "setting", "seed", "budget", "eps", "evaluations", "usd_spent", "plans", "stop"])
        for eps in a.eps:
            for seed in a.seeds:
                for name, b, used, usd, rows, stop in run(a.data, a.optimizer, seed, eps):
                    w.writerow(["scope:" + name, setting, seed, b, eps, used, repr(float(usd)),
                                ";".join(bench.plans[r] for r in rows), stop])   # every recommendation, in order
                    fh.flush()
    evallog.write()


if __name__ == "__main__":
    main()

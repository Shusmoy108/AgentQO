"""LLMSelector's official optimizer (OptimizerLLMDiagnoser, alpha = 0: no diagnoser) on one replay table.

Label: "LLMSelector (official code, no diagnoser)". Runs in third_party/.venvs/llmselector.
ReplaySystem has the compound-AI-system interface the optimizer uses (get_pipeline, setup_ABC, generate); generate(query)
returns the recorded correctness of the plan the optimizer's allocator holds, and ReplayMetric scores it. Training data =
every eval problem. The optimizer runs to its own stop (max_budget default); seed via its set_seed().

    python -m agentqo.baselines.adapters.llmselector DATA_DIR SEED [SEED ...] --out raw.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "third_party" / "LLMSELECTOR" / "llmselector"))
from llmselector.compoundai.optimizer import OptimizerLLMDiagnoser  # noqa: E402
from agentqo.baselines import evallog  # noqa: E402  (logging only, when AGENTQO_EVAL_LOG is set: fairness log 200)

BUDGETS = (0.01, 0.05, 0.10, 0.30)


class ReplaySystem:
    def __init__(self, data: Path):
        meta = json.loads((data / "metadata.json").read_text())
        self.agents, self.tiers, self.plans = meta["agents"], meta["tiers"], list(meta["plans"].values())
        self.row = {tuple(p.split("=")[1] for p in n.split(" + ")): i for i, n in enumerate(meta["plans"])}
        self.acc = np.loadtxt(data / "accuracy_matrix.csv", delimiter=",", skiprows=1, dtype=str)[:, 1:].astype(float)
        self.cost = np.loadtxt(data / "cost_matrix_usd.csv", delimiter=",", skiprows=1, dtype=str)[:, 1:].astype(float)
        self.seen = {}                          # (row, query) -> order of first evaluation
        self.allocator = None

    def get_pipeline(self):                     # entry 0 is the query, then one module per agent (their convention)
        return [None] + self.agents

    def setup_ABC(self, allocator, backtracker, critic):
        self.allocator = allocator

    def generate(self, query, metric="", ans=""):
        r = self.row[tuple(self.allocator.model_list)]
        self.seen.setdefault((r, int(query)), len(self.seen))
        return str(self.acc[r, int(query)])


class ReplayMetric:
    def get_score(self, answer, true_answer):
        return float(answer)

    def get_name(self):
        return "replay"


def run(data: Path, seed: int):
    sys_ = ReplaySystem(data)
    P, Q = sys_.acc.shape
    opt = OptimizerLLMDiagnoser(model_list=list(sys_.tiers), alpha=0)
    opt.set_seed(seed)
    marks = []                                  # distinct cells after each completed iteration
    orig = opt.update_model

    def update_model(*a, **k):                  # observation only: count cells when an iteration returns
        out = orig(*a, **k)
        marks.append(len(sys_.seen))
        return out
    opt.update_model = update_model
    train = pd.DataFrame({"query": list(range(Q)), "true_answer": [""] * Q})
    trace = opt.optimize(train, ReplayMetric(), sys_)["allocation_trace"]
    # trace[0] is the random start (no evaluation); trace[i] is the allocation after iteration i
    rows = [sys_.row[tuple(a)] for a in trace]
    cells = [0] + marks
    order = sorted(sys_.seen, key=sys_.seen.get)
    for r, q in order:                          # DEP2 log: distinct cells in the order of their first evaluation
        evallog.add(f"s{seed}", sys_.plans[r], q, "llmselector:generate")
    for r, c in zip(rows, cells):               # DEP2 log: its allocation after each iteration; col = cells evaluated then
        evallog.add(f"s{seed}", sys_.plans[r], c, "llmselector:allocation")

    def usd(n):
        return float(sum(sys_.cost[c] for c in order[:n]))
    for f in BUDGETS:
        E = int(math.floor(f * P * Q))
        i = max(j for j, c in enumerate(cells) if c <= E)
        yield f, cells[i], usd(cells[i]), rows[i], "budget" if i < len(rows) - 1 else "natural_stop_within_budget"
    yield "natural", cells[-1], usd(cells[-1]), rows[-1], f"converged after {len(trace) - 1} iterations"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("seeds", type=int, nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    meta = json.loads((a.data / "metadata.json").read_text())
    plans = list(meta["plans"].values())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["method", "setting", "seed", "budget", "eps", "evaluations", "usd_spent", "plans", "stop"])
        for seed in a.seeds:
            for b, n, usd, r, stop in run(a.data, seed):
                w.writerow(["llmselector:official_no_diagnoser", meta["setting"], seed, b, "", n, repr(usd), plans[r], stop])
                fh.flush()
    evallog.write()


if __name__ == "__main__":
    main()

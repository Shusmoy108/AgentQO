"""MALBO's BoTorch optimizer (botorch_optimization.BoTorchOptimizer, qLogEHVI) on one replay table.

Runs in third_party/.venvs/malbo with cwd third_party/MALBO. ReplayEvaluator follows the evaluator interface of
multi_agent_architectures/simulated (llm_data, llm_names, feature_names, n_agents, agent_roles, evaluate_agent_system):
each slot's continuous point is projected to the nearest pool option with their find_closest_llm_index, and the
plan's recorded accuracy (0-1) and minus its USD over all eval problems are returned, like their GAIA evaluator.
Pool = the tiers; features = the tiers' input and output USD per million tokens (configs/v2_prices.yaml), normalised
by their load_llm_data. Settings from config.yaml: n_initial 16, n_iterations 15, batch 1; initial design "balanced";
reference point (-0.1 accuracy, -1.1 x the costliest plan's USD) as in config.go3slots.yaml's rule.

    python -m agentqo.baselines.adapters.malbo DATA_DIR SEED [SEED ...] --out raw.csv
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
import torch
import yaml

ROOT = Path(__file__).resolve().parents[3]
MALBO = ROOT / "third_party" / "MALBO"
sys.path.insert(0, str(MALBO))
from botorch_optimization import BoTorchOptimizer  # noqa: E402
from data_processor_v2 import find_closest_llm_index, load_llm_data  # noqa: E402
from agentqo.baselines import evallog  # noqa: E402  (logging only, when AGENTQO_EVAL_LOG is set: fairness log 200)

BUDGETS = (0.01, 0.05, 0.10, 0.30)
CFG = yaml.safe_load((MALBO / "config.yaml").read_text())["optimization"]


class ReplayEvaluator:
    def __init__(self, data: Path):
        meta = json.loads((data / "metadata.json").read_text())
        self.agent_roles, tiers = meta["agents"], meta["tiers"]
        self.n_agents, self.plans = len(self.agent_roles), list(meta["plans"].values())
        self.row = {tuple(p.split("=")[1] for p in n.split(" + ")): i for i, n in enumerate(meta["plans"])}
        acc = np.loadtxt(data / "accuracy_matrix.csv", delimiter=",", skiprows=1, dtype=str)[:, 1:].astype(float)
        cost = np.loadtxt(data / "cost_matrix_usd.csv", delimiter=",", skiprows=1, dtype=str)[:, 1:].astype(float)
        self.acc, self.usd, self.Q = acc.mean(1), cost.sum(1), acc.shape[1]
        rate = yaml.safe_load((ROOT / "configs" / "v2_prices.yaml").read_text())["api_usd_per_million"]
        df = pd.DataFrame({"Modello": tiers, "Costo_Input_1M": [rate[t]["input"] for t in tiers],
                           "Costo_Output_1M": [rate[t]["output"] for t in tiers]})
        self.llm_data, self.llm_names, self.feature_names = load_llm_data(None, ["Costo_Input_1M", "Costo_Output_1M"], df=df)
        self.record_extra, self._last_option_per_slot = {}, None
        self.evaluated = []                     # plan rows in evaluation order

    def evaluate_agent_system(self, X_flat):
        out = np.zeros((X_flat.shape[0], 2))
        for i, x in enumerate(X_flat):
            idx = find_closest_llm_index(x.reshape(self.n_agents, -1), self.llm_data)
            r = self.row[tuple(self.llm_names[k] for k in idx)]
            self.evaluated.append(r)
            self._last_option_per_slot = {s: self.llm_names[k] for s, k in zip(self.agent_roles, idx)}
            out[i] = self.acc[r], -self.usd[r]
        return out


def run(data: Path, seed: int):
    ev = ReplayEvaluator(data)
    P = len(ev.plans)
    d = ev.n_agents * len(ev.feature_names)
    bounds = torch.tensor([[0.0] * d, [1.0] * d], dtype=torch.double)
    ref = torch.tensor([-0.1, -1.1 * ev.usd.max()], dtype=torch.double)
    opt = BoTorchOptimizer(ev, bounds=bounds, ref_point=ref, output_dir=None, seed=seed, initial_design="balanced")
    opt.optimize(n_initial=CFG["n_initial"], n_iterations=CFG["n_iterations"], q=CFG["batch_size"])
    for r in ev.evaluated:                      # DEP2 log: each evaluated plan is scored on every eval problem
        for q in range(ev.Q):
            evallog.add(f"s{seed}", ev.plans[r], q, "malbo:evaluate_agent_system")

    def answer(k):                              # first k evaluations: distinct cells, USD, observed Pareto set
        rows = list(dict.fromkeys(ev.evaluated[:k]))
        y = np.array([[ev.acc[r], ev.usd[r]] for r in rows])
        keep = [i for i in range(len(rows)) if not any((y[j, 0] >= y[i, 0]) and (y[j, 1] <= y[i, 1]) and
                                                       ((y[j, 0] > y[i, 0]) or (y[j, 1] < y[i, 1])) for j in range(len(rows)))]
        return len(rows) * ev.Q, float(sum(ev.usd[r] for r in rows)), [rows[i] for i in keep]
    for f in BUDGETS:
        E = int(math.floor(f * P * ev.Q))
        k = 0
        while k < len(ev.evaluated) and answer(k + 1)[0] <= E:
            k += 1
        yield (f, *answer(k), "budget") if k else (f, 0, 0.0, [], "nothing_within_budget")
    yield ("natural", *answer(len(ev.evaluated)), f"{len(ev.evaluated)} evaluations (n_initial + n_iterations)")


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
            for b, n, usd, rows, stop in run(a.data, seed):
                w.writerow(["malbo:botorch_qlogehvi", meta["setting"], seed, b, "", n, repr(usd), ";".join(plans[r] for r in rows), stop])
                fh.flush()
    evallog.write()


if __name__ == "__main__":
    main()

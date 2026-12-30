"""latsim-B and latsim-S (prereg/liu_review_v1.md, E1): per-call token counts taken only from the n+1 probe plans a budgeted
method runs (all-small and every single upgrade), never from the plan being predicted. latsim itself is not changed.

Agent v at tier t uses the tokens of the probe plan in which only v is at tier t (all-small when t is small):
  completion tokens: v's own in that probe;
  prompt tokens: v's own in that probe, minus the completion tokens (in that probe) of every agent whose output text is
  inserted in v's prompt, plus those agents' completion tokens under the plan being predicted.
The rule holds because the workflow code inserts upstream outputs verbatim (agentqo/tasks/prompts.py: _text, _results_block,
build_prompt). Which agents are inserted is read from build_prompt itself (text_sources), not from the graph: a math or
HotpotQA step also gets the planner's plan and every earlier step, and the isolated HotpotQA verifier also gets the hops.
latsim-S: the same, but timed problem x takes every token count from the non-timed problem j(x).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Mapping, Sequence, Tuple

import numpy as np
import pandas as pd

from agentqo.latsim.predict import N_PROBLEMS, SETTINGS

TIERS = ("small", "large", "xl")


def text_sources(workflow, dataset: str) -> Dict[str, Counter]:
    """node -> Counter(node whose output is inserted verbatim in its prompt: how many times), found by building every
    prompt with a unique marker as each earlier node's output."""
    from agentqo.tasks.prompts import build_prompt
    mark = {n: f"<<OUTPUT OF {n}>>" for n in workflow.topological_order}
    out, results = {}, {}
    task = SimpleNamespace(metadata={"dataset": dataset, "problem": "Question: Q\nP"})
    for n in workflow.topological_order:
        text = build_prompt(workflow.nodes[n], {}, {"workflow": workflow, "results": dict(results), "task": task})
        out[n] = Counter({u: text.count(m) for u, m in mark.items() if m in text})
        results[n] = SimpleNamespace(output=mark[n])
    return out


def setting_sources(setting: str) -> Dict[str, Counter]:
    from agentqo.latsim.baselines import workflow_of
    from scripts.run_real_pipeline import WORKFLOWS
    wf = workflow_of(setting)
    return text_sources(WORKFLOWS[wf][1](), "hotpotqa" if wf.startswith("hotpot") else "gsm8k")


@dataclass
class Probes:
    """Tokens of the n+1 (2n+1 on three tiers) probe plans. Arrays are indexed by position in `tasks`."""
    agents: List[str]                                   # genome order
    order: List[str]                                    # call order (the executor's)
    tasks: List[str]                                    # h3_calls order; the first N_PROBLEMS are the timed ones
    model: Dict[Tuple[str, int], str]                   # (agent, tier) -> model
    prompt: Dict[Tuple[str, int, str], np.ndarray]      # (upgraded agent or "", tier, node) -> prompt tokens
    compl: Dict[Tuple[str, int, str], np.ndarray]
    sources: Dict[str, Counter] = field(default_factory=dict)

    def _probe(self, v: str, t: int) -> Tuple[str, int]:
        return (v, t) if t else ("", 0)

    def own_completion(self, v: str, t: int) -> np.ndarray:
        return self.compl[(*self._probe(v, t), v)]

    def calls(self, genome: Sequence[int]) -> List[Tuple[str, str, np.ndarray, np.ndarray]]:
        """[(node, model, prompt tokens, completion tokens)] in call order for the plan `genome`, over every task."""
        tier = dict(zip(self.agents, (int(g) for g in genome)))
        out = []
        for v in self.order:
            k = self._probe(v, tier[v])
            p = self.prompt[(*k, v)].copy()
            for u, m in self.sources[v].items():
                p += m * (self.own_completion(u, tier[u]) - self.compl[(*k, u)])
            out.append((v, self.model[(v, tier[v])], np.maximum(p, 1.0), self.compl[(*k, v)]))
        return out

    def problems(self, genome: Sequence[int], cols: Sequence[int]) -> List[list]:
        """latsim's input for the problems at positions `cols`: per problem [(model, prompt, completion)]."""
        cs = self.calls(genome)
        return [[(m, float(p[j]), float(c[j])) for _, m, p, c in cs] for j in cols]


def make_probes(calls: pd.DataFrame, genomes: Mapping[str, str], agents: List[str], sources) -> Probes:
    """calls: h3_calls rows (plan, task_id, node_id, model, prompt_tokens, completion_tokens), file order; genomes: plan ->
    tier string in `agents` order. Rows of plans that are not probes are dropped here and never used."""
    probe = {p: next(((a, int(c)) for a, c in zip(agents, g) if c != "0"), ("", 0))
             for p, g in genomes.items() if sum(c != "0" for c in g) <= 1}
    tasks = list(dict.fromkeys(calls.task_id))
    calls = calls[calls.plan.isin(probe)]
    want = {("", 0)} | {(a, t) for a in agents for t in range(1, 1 + max(int(c) for g in genomes.values() for c in g))}
    assert set(probe.values()) == want, "a probe plan is missing"
    order = list(calls[calls.plan == calls.plan.iloc[0]].drop_duplicates("node_id").node_id)
    assert sorted(order) == sorted(agents)
    prompt, compl, model = {}, {}, {}
    for (plan, node), g in calls.groupby(["plan", "node_id"], sort=False):
        a, t = probe[plan]
        g = g.set_index("task_id").loc[tasks]
        assert len(g) == len(tasks) and g.model.nunique() == 1, (plan, node)
        prompt[(a, t, node)], compl[(a, t, node)] = g.prompt_tokens.to_numpy(float), g.completion_tokens.to_numpy(float)
        if node == a or (a == "" and t == 0):
            model[(node, t)] = g.model.iloc[0]
    return Probes(agents, order, tasks, model, prompt, compl, {v: Counter(sources[v]) for v in agents})


def genomes_of(setting: str) -> Dict[str, str]:
    from agentqo.baselines import tables as T
    d = pd.read_parquet(T.TABLES / f"{setting}.parquet", columns=["plan", "genome"]).drop_duplicates("plan")
    return dict(zip(d.plan, d.genome))


def load_probes(setting: str) -> Probes:
    from agentqo.baselines import tables as T
    f = T.V2 / SETTINGS[setting] / "plans" / "h3_calls.csv"
    calls = pd.read_csv(f if f.exists() else Path(str(f) + ".gz"), dtype={"task_id": str},
                        usecols=["plan", "task_id", "node_id", "model", "prompt_tokens", "completion_tokens"])
    return make_probes(calls, genomes_of(setting), list(T.graph(setting)), setting_sources(setting))


def timed(pr: Probes, n: int = N_PROBLEMS) -> List[int]:
    """latsim-B: the timed problems themselves (the first 64 of h3_calls)."""
    return list(range(n))


def strict(pr: Probes, n: int = N_PROBLEMS, seed: int = 0) -> List[int]:
    """latsim-S: j(x) for each timed problem x, from a fixed random permutation (seed 0) of the non-timed problems."""
    rest = np.arange(n, len(pr.tasks))
    assert len(rest) >= n, "fewer non-timed than timed problems"
    return [int(j) for j in np.random.default_rng(seed).permutation(rest)[:n]]


def as_load_plans(pr: Probes, genomes: Mapping[str, str], cols: Sequence[int]):
    """The same tokens in the shape of h3cfair.load_plans (plan -> task -> [(node, model, P, C)], task order), for
    analytic-B. Task ids stay those of the timed problems, so its measured P5 cells are looked up as before."""
    ids = pr.tasks[:len(cols)]
    plans: Dict[str, Dict[str, list]] = defaultdict(dict)
    for plan, g in genomes.items():
        cs = pr.calls([int(c) for c in g])
        for t, j in zip(ids, cols):
            plans[plan][t] = [(v, m, float(p[j]), float(c[j])) for v, m, p, c in cs]
    return plans, ids

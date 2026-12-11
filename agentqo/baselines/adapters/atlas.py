"""Atlas's latency estimate (HB2 estimator a): its per-stage profile composition, evaluated by its own planner.

Runs in third_party/.venvs/atlas. Only the latency model is used (not the hardware-tier MILP search: our placements are
fixed). For each plan the workflow is given to atlas.compiler.milp_optimizer_v2.plan_max_accuracy with one variant per
stage (the plan's tier) and one tier, profiles built by atlas.compiler.profiles.build_plan_parameters (stage row first,
then the model's pooled "__llm__" row) from results/v2/B/tables/isolated_profiles.parquet. Linear workflows are one
LinearSegment; complex_q15_7's two parallel branches are a RoutingSegment (router = planner; latency = router + slowest
branch) followed by a LinearSegment. The latency SLO is set to the composed value, which forces every stage latency to
its profile; the solver must find the plan feasible and its predicted_latency_ms is the estimate.

    python -m agentqo.baselines.adapters.atlas --out results/v2/B/raw/atlas/latency_estimates.csv
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "third_party" / "Atlas"))
from atlas.compiler.milp_optimizer_v2 import (LinearSegment, PlanSLO, RoutingSegment, StageSpec, TierSpec,  # noqa: E402
                                              WorkflowSpec, plan_max_accuracy)
from atlas.compiler.profiles import LLM_KEY, StageProfile, build_plan_parameters  # noqa: E402

TIER = "gpu"
BRANCHES = {"b1": ["researcher_1", "step_1_1", "step_1_2"], "b2": ["researcher_2", "step_2_1", "step_2_2"]}


def segments(agents):
    if "researcher_1" in agents:
        return [RoutingSegment(router_stage="planner", branches=BRANCHES),
                LinearSegment(stages=["aggregator", "verifier", "formatter"])]
    return [LinearSegment(stages=list(agents))]


def composed(segs, lat):
    out = 0.0
    for s in segs:
        out += (lat[s.router_stage] + max(sum(lat[x] for x in b) for b in s.branches.values())
                if isinstance(s, RoutingSegment) else sum(lat[x] for x in s.stages))
    return out


def estimate(agents, tiers, prof, q):
    """Atlas latency (ms) of the plan giving agent i the tier tiers[i], from the q-th percentile profile."""
    wf = WorkflowSpec(stages=[StageSpec(a, [t]) for a, t in zip(agents, tiers)], segments=segments(agents))
    table = {}
    for _, r in prof.iterrows():                 # throughput and memory never bind: only latency matters here
        table[(LLM_KEY if r.role == "__llm__" else r.role, r.tier, TIER)] = StageProfile(1000 * r[q], 1e9, 0.0)
    params = build_plan_parameters(wf, {tuple(tiers): 1.0}, table, {TIER: TierSpec(TIER, 1e12, 0.0)},
                                   routing_fraction={(tiers[0], b): 1.0 for b in BRANCHES})
    lat = {a: params.latency_p99_ms[(a, t, TIER)] for a, t in zip(agents, tiers)}
    slo = composed(wf.segments, lat)
    sol = plan_max_accuracy(wf, params, PlanSLO(latency_ms=slo * (1 + 1e-9), cost_budget=1e9, throughput_rps=0.0), y_max=1)
    assert sol.feasible and abs(sol.predicted_latency_ms - slo) <= 1e-6 * slo, (sol.status, sol.predicted_latency_ms, slo)
    return sol.predicted_latency_ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    prof = pd.read_parquet(ROOT / "results/v2/B/tables/isolated_profiles.parquet")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["setting", "plan", "atlas_p99_s", "atlas_p95_s"])
        for s, p in prof.groupby("setting"):
            t = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet", columns=["plan", "genome"]).drop_duplicates("plan")
            meta = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}_latency.parquet", columns=["plan"]).plan.unique()
            agents = __import__("json").loads((ROOT / f"third_party/.work/matrices/{s}/metadata.json").read_text())["agents"]
            names = ["small", "large", "xl"]
            for plan, g in zip(t.plan, t.genome):
                if plan not in meta:
                    continue
                tiers = [names[int(c)] for c in g]
                w.writerow([s, plan, estimate(agents, tiers, p, "p99_s") / 1000, estimate(agents, tiers, p, "p95_s") / 1000])


if __name__ == "__main__":
    main()

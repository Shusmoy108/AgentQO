#!/bin/bash
# Provenance rows 18-19 (fairness log 157): the reproduction checks not yet run on the node, with reproduction_checks.sh's
# own commands (copied unchanged; only R = third_party/.repro_node), then the summary and the baseline test suite behind
# the fidelity table. Already on the node: CC-Gittins two-direction (.repro_node/ccg/g0, 20 seeds), LLMSelector
# quickstart, SCOPE RandomSearcher 42, SCOPEOptimizer 42/44/46 (fairness log 93, 99), ConfigOptimizer (115).
set -euo pipefail
cd ~/AgentQO
source scripts/baselines/node_env.sh
R=$PWD/third_party/.repro_node; V=$PWD/third_party/.venvs; mkdir -p "$R/ccg"
for d in "$R/ccg/ca_mathqa" "$R/ccg/ca_mathqa_again" "$R/MALBO" "$R/Atlas"; do [ ! -e "$d" ] || { echo "exists: $d"; exit 1; }; done
echo "START $(date -u +%FT%TZ) commit=$(git rev-parse HEAD) host=$(hostname)"
(cd third_party/agentopt && "$V/agentopt/bin/python" -m experiments.combined_objective.run_cost_aware_pareto --benchmark mathqa \
   --seed 42 43 44 --budget-fraction 0.10 --outdir "$R/ccg/ca_mathqa" && "$V/agentopt/bin/python" -m experiments.combined_objective.run_cost_aware_pareto \
   --benchmark mathqa --seed 42 --methods copsi cohv_ucb --budget-fraction 0.10 --outdir "$R/ccg/ca_mathqa_again") > "$R/ccg/ca.log" 2>&1
echo "cost-aware done $(date -u +%FT%TZ)"
cp -R third_party/MALBO "$R/MALBO"
(cd "$R/MALBO" && "$V/malbo/bin/python" run_multi_agent_optimization.py --config config.smoke_sim.yaml) > "$R/malbo.log" 2>&1
echo "malbo done $(date -u +%FT%TZ)"
cp -R third_party/Atlas "$R/Atlas"
(cd "$R/Atlas" && PATH="$V/atlas/bin:$PATH" QUICK=1 ./reproduce.sh) > "$R/atlas.log" 2>&1 || echo "Atlas reproduce.sh exit $?" >> "$R/atlas.log"
(cd third_party/Atlas && PYTHONPATH=. "$V/atlas/bin/python" examples/run_atlas.py --latency-ms 500 --load-rps 2 --budget 1.0) > "$R/atlas_example.log" 2>&1
echo "atlas done $(date -u +%FT%TZ)"
third_party/.venvs/main/bin/python scripts/baselines/repro_summary.py "$R" > "$R/repro_summary.json"
PYTHONPATH=$PWD third_party/.venvs/main/bin/python -m pytest -q tests/test_baselines_tables.py tests/test_baselines_core.py \
   tests/test_baselines_adapters.py > "$R/pytest_baselines.txt" 2>&1 || echo "pytest exit $?" >> "$R/pytest_baselines.txt"
echo "NODE_REPRO EXIT 0 $(date -u +%FT%TZ)"

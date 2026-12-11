#!/usr/bin/env bash
# STEP 2: each original reproduces its own published result first. CPU only, no API keys. Logs: third_party/.repro/.
# Then: third_party/.venvs/main/bin/python scripts/baselines/repro_summary.py   (prints the numbers in reproduction_checks.md)
set -euo pipefail
cd "$(dirname "$0")/../.."
R=$PWD/third_party/.repro; V=$PWD/third_party/.venvs; mkdir -p "$R"

# CC-Gittins: the paper runner, 20 seeds, Stack Overflow and HotpotQA (paper sec. 5.2, Table 3)
(cd third_party/agentopt && seq 42 61 | xargs -P 4 -I{} "$V/agentopt/bin/python" -m experiments.combined_objective.run_two_direction_ablation \
   --benchmarks stackoverflow hotpotqa --seed {} --outdir "$R/ccg/g0/seed-{}" > "$R/ccg/g0.log" 2>&1)
# agentopt README, "Cost-aware Pareto baselines" (no published numbers): run, then repeat two methods to check determinism
(cd third_party/agentopt && "$V/agentopt/bin/python" -m experiments.combined_objective.run_cost_aware_pareto --benchmark mathqa \
   --seed 42 43 44 --budget-fraction 0.10 --outdir "$R/ccg/ca_mathqa" && "$V/agentopt/bin/python" -m experiments.combined_objective.run_cost_aware_pareto \
   --benchmark mathqa --seed 42 --methods copsi cohv_ucb --budget-fraction 0.10 --outdir "$R/ccg/ca_mathqa_again") > "$R/ccg/ca.log" 2>&1

# SCOPE: text-to-sql RQ1 from the OSF data (extracted in third_party/SCOPE_osf/x), seed 42, against their snapshots.
# Single-threaded, like the batch (run_baselines.py), so the check covers the numerics that produce our numbers.
for o in RandomSearcher SCOPEOptimizer; do
  (cd third_party/SCOPE_osf/x && PYTHONPATH=../../SCOPE OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
     VECLIB_MAXIMUM_THREADS=1 "$V/scope/bin/python" ../../../scripts/baselines/scope_repro.py $o 42) > "$R/scope_$o.42.txt" 2>&1
done

# LLMSelector: README quickstart on a copy of the released cache
mkdir -p "$R/llmselector" && cp "$R/llmselector/db_livecodebench.sqlite" "$R/llmselector/run.sqlite"
"$V/llmselector/bin/python" scripts/baselines/llmselector_quickstart.py "$R/llmselector/run.sqlite" > "$R/llmselector/out.txt" 2>&1

# MALBO: its simulated smoke config, on a copy (it writes outputs/)
rm -rf "$R/MALBO" && cp -R third_party/MALBO "$R/MALBO"
(cd "$R/MALBO" && "$V/malbo/bin/python" run_multi_agent_optimization.py --config config.smoke_sim.yaml) > "$R/malbo.log" 2>&1

# Atlas: its own reproduce script (QUICK) on a copy; it exits 1 when its byte-exact check fails, so do not stop here
rm -rf "$R/Atlas" && cp -R third_party/Atlas "$R/Atlas"
(cd "$R/Atlas" && PATH="$V/atlas/bin:$PATH" QUICK=1 ./reproduce.sh) > "$R/atlas.log" 2>&1 || echo "Atlas reproduce.sh exit $?" >> "$R/atlas.log"
(cd third_party/Atlas && PYTHONPATH=. "$V/atlas/bin/python" examples/run_atlas.py --latency-ms 500 --load-rps 2 --budget 1.0) > "$R/atlas_example.log" 2>&1

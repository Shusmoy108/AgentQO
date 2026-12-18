#!/bin/bash
# Fairness log 154: regenerate the replay tables, latency tables, profiles, cost check, matrices and the Atlas latency
# estimates on the node, in the separate clean checkout ~/aq_analysis (current commit, unedited), and compare them byte
# for byte with the copies the node jobs used (~/AgentQO). Report: ~/AgentQO/results/v2/B/node_inputs/compare.txt.
# Usage (node): scripts/baselines/node_inputs.sh COMMIT
set -euo pipefail
C=${1:?commit}
A=~/aq_analysis; R=~/AgentQO; V=$R/third_party/.venvs; OUT=$R/results/v2/B/node_inputs
mkdir -p "$OUT"
cd "$A"
git fetch -q origin baselines-icml   # before node_env.sh, which closes the network for model APIs
git checkout -q "$C"
source $R/scripts/baselines/node_env.sh
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "aq_analysis not clean"; exit 1; }
# the Mac-made copies placed here on 2026-12-17 move aside (copies only; the originals stay in ~/AgentQO and on the Mac)
S=$A/third_party/.work/copies_before_154; mkdir -p "$S"
[ -d results/v2/B/raw/atlas ] && [ ! -e "$S/atlas" ] && mv results/v2/B/raw/atlas "$S/atlas"
[ -d third_party/.work/matrices ] && [ ! -e "$S/matrices" ] && mv third_party/.work/matrices "$S/matrices"
export PYTHONPATH=$A PYTHONHASHSEED=0
echo "START $(date -u +%FT%TZ) commit=$(git rev-parse HEAD) host=$(hostname)" > "$OUT/run.log"
$V/main/bin/python -m agentqo.baselines.tables >> "$OUT/run.log" 2>&1
[ -e third_party/Atlas ] || ln -s $R/third_party/Atlas third_party/Atlas   # pinned third-party code, read only
mkdir -p results/v2/B/raw/atlas
$V/atlas/bin/python -m agentqo.baselines.adapters.atlas --out results/v2/B/raw/atlas/latency_estimates.csv >> "$OUT/run.log" 2>&1
echo "END $(date -u +%FT%TZ)" >> "$OUT/run.log"
{
  echo "# node-made (~/aq_analysis @ $C) vs the copies the node jobs used (~/AgentQO)"
  echo "tables (git status in aq_analysis; empty = all 30 tracked files byte-identical to the commit):"
  git status --porcelain results/v2/B/tables
  n=0; d=0
  for f in $(cd $R/third_party/.work/matrices && find . -type f | sort); do
    n=$((n+1)); cmp -s "$R/third_party/.work/matrices/$f" "third_party/.work/matrices/$f" || { d=$((d+1)); echo "matrix DIFFERS: $f"; }
  done
  echo "matrices: $n files, $d differ; node-made count $(find third_party/.work/matrices -type f | wc -l)"
  cmp -s $R/results/v2/B/raw/atlas/latency_estimates.csv results/v2/B/raw/atlas/latency_estimates.csv \
    && echo "atlas: identical" || echo "atlas: DIFFERS"
} > "$OUT/compare.txt"
cat "$OUT/compare.txt"

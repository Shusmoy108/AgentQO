#!/bin/bash
# Phase (e) on the node (fairness log 152, 157): split confirmation (HS1, HS1-B, E6), run-to-run check, item 3 scoring
# and S4b, from node rows only. Mac-made outputs move to third_party/.work/superseded/mac_registered/ (same path; never
# deleted or overwritten); old node intermediates to superseded/merged_before_node_rerun/. Starts only if entry 154 found
# the node-made tables, matrices and Atlas estimates byte-identical to the copies in use.
set -euo pipefail
cd ~/AgentQO
source scripts/baselines/node_env.sh
P=third_party/.venvs/main/bin/python; M=third_party/.work/superseded/mac_registered
C=results/v2/B/node_inputs/compare.txt
[ "$(grep -c "^matrix DIFFERS" $C)" = "$(grep -c "^matrix DIFFERS: .*/result.json$" $C)" ] && grep -q "^atlas: identical" $C && [ "$(sed -n '/^tables/,/^matrices/p' $C | grep -cv '^tables\|^matrix\|^matrices')" = 0 ] \
  || { echo "entry 154 inputs not identical: stop"; exit 1; }
mv_mac() { for p in "$@"; do [ -e "$p" ] || continue; d=$M/$p; [ ! -e "$d" ] || { echo "exists: $d"; exit 1; }
           mkdir -p "$(dirname "$d")"; mv "$p" "$d"; done; }
export PYTHONPATH=$PWD PYTHONHASHSEED=0
echo "START $(date -u +%FT%TZ) commit=$(git rev-parse HEAD) host=$(hostname)"
# (1) split confirmation and the run-to-run check
S=results/split_confirmation
mv_mac $S/tables $S/raw_parts $S/raw $S/summary.md $S/run.log $S/exploratory/run_to_run.csv
$P scripts/split_confirmation/derive_tables.py
$P -m pytest -q tests/test_split_confirm.py
$P scripts/split_confirmation/run.py > $S/run.log 2>&1
$P scripts/split_confirmation/summarize.py
$P scripts/split_confirmation/run_to_run.py
echo "split done $(date -u +%FT%TZ)"
# (2) item 3 scoring (frozen b058263dc; same script): merged 10% rows rebuilt from the node raw_parts
N=third_party/.work/superseded/merged_before_node_rerun; mkdir -p $N
for d in results/v2/B/raw/*_*/; do case $d in */agentqo/|*/ref_*/|*/atlas/) continue;; esac
  b=$(basename "$d"); [ ! -e "$N/$b" ] || { echo "exists: $N/$b"; exit 1; }; mv "$d" "$N/$b"; done
$P -c "import sys; sys.path.insert(0, 'scripts/baselines'); import analyze; analyze.merge_parts()"
mv_mac $S/exploratory/baseline_curse.csv $S/exploratory/baseline_curse.md
$P scripts/split_confirmation/baseline_curse.py
echo "item 3 done $(date -u +%FT%TZ)"
# (3) S4b (its own worktree at 5572a92e, created by s4b.py; gate first)
mv_mac results/search/s4b
$P scripts/search/s4b.py repro --workers 2 && $P scripts/search/s4b.py run --workers 2
echo "PHASE_E EXIT 0 $(date -u +%FT%TZ)"

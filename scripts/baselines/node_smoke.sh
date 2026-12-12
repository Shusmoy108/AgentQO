#!/usr/bin/env bash
# node_smoke.sh  Step 4 on the Chameleon node: the same tests and reproduction checks that passed on the Mac, offline and
# single-threaded (node_env.sh). Every output goes to results/v2/B/node_checks/ and third_party/.repro_node/; no Mac file
# (copied to the node) is overwritten. Summary: results/v2/B/node_checks/summary.txt.
set -uo pipefail
cd "$(dirname "$0")/../.."
source scripts/baselines/node_env.sh
O=results/v2/B/node_checks; R=$PWD/third_party/.repro_node; V=$PWD/third_party/.venvs; mkdir -p "$O" "$R/ccg" "$R/llmselector"
S=$O/summary.txt; : > "$S"
say() { echo "$*" | tee -a "$S"; }
say "host $(hostname) | $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs) | $(free -g | awk '/Mem:/{print $2}') GiB | commit $(git rev-parse HEAD) | $(date -Is)"

# 1. repo tests (Mac: 286 passed, 1 skipped, 1 known false positive in tests/test_v2_driver.py, fairness log 47)
"$V/main/bin/python" -m pytest -q tests/ > "$O/pytest_repo.txt" 2>&1; say "repo tests: $(tail -1 "$O/pytest_repo.txt")"
grep -E '^FAILED' "$O/pytest_repo.txt" | tee -a "$S"
# 2. agentopt's own tests (Mac: 432 passed)
(cd third_party/agentopt && "$V/agentopt/bin/python" -m pytest -q -p no:cacheprovider) > "$O/pytest_agentopt.txt" 2>&1
say "agentopt tests: $(tail -1 "$O/pytest_agentopt.txt")"
# 3. CC-Gittins paper runner, seeds 42-61 (Mac: within 0.01 of the paper)
(cd third_party/agentopt && seq 42 61 | xargs -P 20 -I{} env PYTHONDONTWRITEBYTECODE=1 "$V/agentopt/bin/python" -m experiments.combined_objective.run_two_direction_ablation \
   --benchmarks stackoverflow hotpotqa --seed {} --outdir "$R/ccg/g0/seed-{}") > "$R/ccg/g0.log" 2>&1
"$V/main/bin/python" scripts/baselines/repro_summary.py "$R" > "$O/repro_ccg.json" 2>&1
say "CC-Gittins: $("$V/main/bin/python" -c "import json,sys;d=json.load(open(sys.argv[1]))['cc_gittins'];print('PASS' if all(x['pass'] for x in d) else 'FAIL', [(x['benchmark'],x['cost'],x['precision'],x['recall'],x['paper']) for x in d])" "$O/repro_ccg.json")"
# 4. SCOPE RandomSearcher, seed 42 (Mac: 10 of 10 identical in order). Its script writes ../../.repro/: keep the Mac copy.
M=third_party/.repro/RandomSearcher_text-to-sql_42.recommendations.json
cp -p "$M" "$R/mac_RandomSearcher_text-to-sql_42.recommendations.json"
(cd third_party/SCOPE_osf/x && PYTHONPATH=../../SCOPE "$V/scope/bin/python" ../../../scripts/baselines/scope_repro.py RandomSearcher 42) > "$R/scope_RandomSearcher.42.txt" 2>&1
mv "$M" "$R/RandomSearcher_text-to-sql_42.recommendations.json"; cp -p "$R/mac_RandomSearcher_text-to-sql_42.recommendations.json" "$M"
say "SCOPE RandomSearcher: $(grep '^RESULT' "$R/scope_RandomSearcher.42.txt") | node recs == Mac recs: $(cmp -s "$M" "$R/RandomSearcher_text-to-sql_42.recommendations.json" && echo identical || echo DIFFER)"
# 5. LLMSelector quickstart on a copy of the released cache (Mac: Mean_Score 0.954167); a cache miss would hit the blocked API
cp third_party/.repro/llmselector/db_livecodebench.sqlite "$R/llmselector/run.sqlite"
"$V/llmselector/bin/python" scripts/baselines/llmselector_quickstart.py "$R/llmselector/run.sqlite" > "$R/llmselector/out.txt" 2>&1
say "LLMSelector: $(grep -A1 '^RESULT' "$R/llmselector/out.txt" | tr '\n' ' ')"
# 6. cc_gittins_3d SECONDARY wrapper identity test (fairness log 85; Mac: PASS 6/6); needs the Mac raw_parts on the node
cp -p results/v2/B/secondary_identity_check.md "$O/mac_secondary_identity_check.md"
"$V/main/bin/python" scripts/baselines/secondary_identity_check.py > "$O/secondary_identity_check.log" 2>&1
mv results/v2/B/secondary_identity_check.md "$O/secondary_identity_check.md"; git checkout -- results/v2/B/secondary_identity_check.md
say "cc_gittins_3d identity: $(grep '^RESULT' "$O/secondary_identity_check.md")"
# 7. offline: an API call must fail loudly
"$V/main/bin/python" -c "import urllib.request as u; u.urlopen('https://api.openai.com/v1/models', timeout=5)" > "$O/api_block.txt" 2>&1 \
  && say "API call: NOT BLOCKED" || say "API call: blocked ($(tail -1 "$O/api_block.txt" | cut -c1-90))"

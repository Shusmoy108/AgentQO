#!/usr/bin/env bash
# Regenerate every table, raw result, metric, figure and summary of results/v2/B from the recorded v2 results.
# CPU only, no API keys. Full run: about 6 hours on 11 cores (the baseline batch dominates); see results/v2/B/README.md.
#   FROM_RAW=1 scripts/baselines/make_all.sh   # only the metrics, figures and summary, from results/v2/B/raw (~1 min)
# By default the baseline batch resumes: finished jobs in third_party/.work/raw_parts are skipped, _jobs.csv is appended.
#   CONFIRM_CLEAN=yes scripts/baselines/make_all.sh --clean   # delete raw_parts and _jobs.csv first (a from-scratch rerun)
set -euo pipefail
CLEAN=0
for arg in "$@"; do
  case "$arg" in
    --clean) CLEAN=1 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done
if [ "$CLEAN" = 1 ] && [ "${CONFIRM_CLEAN:-}" != yes ]; then
  echo "--clean deletes every finished baseline job; set CONFIRM_CLEAN=yes to confirm" >&2; exit 2
fi
cd "$(dirname "$0")/../.."
PY=third_party/.venvs/main/bin/python
export PYTHONPATH=$PWD OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONHASHSEED=0
if [ "${FROM_RAW:-0}" != 1 ]; then
  scripts/baselines/fetch_third_party.sh
  [ -x "$PY" ] || scripts/baselines/setup_envs.sh
  $PY -m agentqo.baselines.tables                       # replay tables, latency tables, profiles, cost check, matrices
  third_party/.venvs/atlas/bin/python -m agentqo.baselines.adapters.atlas --out results/v2/B/raw/atlas/latency_estimates.csv
  $PY scripts/baselines/run_ours.py                     # AgentQO (frozen) and the fixed references
  if [ "$CLEAN" = 1 ]; then rm -rf third_party/.work/raw_parts && rm -f results/v2/B/raw/_jobs.csv; fi
  $PY scripts/baselines/run_baselines.py --jobs "${JOBS:-11}"   # every baseline, 20 seeds, 1 h cap per job; skips finished jobs
  $PY scripts/split_confirmation/derive_tables.py      # split confirmation (prereg-split-v1): eval-only / new-only tables
  $PY -m pytest -q tests/test_split_confirm.py
  $PY scripts/split_confirmation/run.py                # both arms, 9 settings x 20 seeds x 4 budgets; skips finished jobs
fi
$PY scripts/baselines/analyze.py                        # metrics, HB1-HB4, figures, summary.md
$PY scripts/split_confirmation/summarize.py            # results/split_confirmation/summary.md from raw/
$PY scripts/split_confirmation/run_to_run.py           # exploratory: same-problem replicate agreement (confound check)
$PY -m pytest -q tests/test_baselines_tables.py tests/test_baselines_core.py tests/test_baselines_adapters.py

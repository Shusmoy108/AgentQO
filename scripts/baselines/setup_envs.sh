#!/usr/bin/env bash
# One virtual environment per baseline whose requirements conflict; pip freeze goes to results/v2/B/envs/.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PYTHON:-python3.12}
V=third_party/.venvs; O=results/v2/B/envs; mkdir -p "$V" "$O"
mk() {  # name, then pip args
  local n="$1"; shift
  [ -x "$V/$n/bin/python" ] || "$PY" -m venv "$V/$n"
  "$V/$n/bin/pip" install -q --disable-pip-version-check "$@"
  { "$V/$n/bin/python" --version; "$V/$n/bin/pip" freeze --disable-pip-version-check; } > "$O/$n.txt"
  echo "ok $n"
}
common="pyyaml pyarrow scipy"
mk main     numpy pandas pyarrow scipy matplotlib pyyaml pytest -r requirements.txt
mk scope    -r third_party/SCOPE/requirements.txt "GPy==1.13.2" "safeopt==0.16" $common   # the two lines their requirements say to uncomment for SafeOptimizer
mk agentopt -e 'third_party/agentopt[dev,bayesian]' $common
mk llmselector -e third_party/LLMSELECTOR/llmselector google-genai $common
mk malbo    -r third_party/MALBO/requirements.txt "botorch==0.15.1" $common
mk atlas    -r third_party/Atlas/requirements.txt pyarrow

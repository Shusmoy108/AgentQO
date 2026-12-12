#!/usr/bin/env bash
# node_build_envs.sh  Rebuild every Mac venv on the Chameleon node with the same Python (3.12.1) and the same package
# versions (results/v2/B/env/mac_<venv>.txt, the Mac's live pip freeze). Exact pins, --no-deps, so nothing else is resolved.
# Only differences: the -e lines point at this checkout's third_party/, and torch comes from the CPU-only index
# (torch==X+cpu; the PyPI Linux wheel is the CUDA build). Writes results/v2/B/env/node_<venv>.txt and pip check output.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=$("$HOME/.local/bin/uv" python find 3.12.1)
E=results/v2/B/env; V=third_party/.venvs; mkdir -p "$V"
for n in ${@:-main agentopt llmselector malbo scope atlas}; do
  req=$(mktemp)
  tail -n +2 "$E/mac_$n.txt" | sed -E \
    -e "s#^-e git\+https://github.com/AgentOptimizer/agentopt-research.git@[0-9a-f]+\#egg=.*#-e $PWD/third_party/agentopt#" \
    -e "s#^-e git\+https://github.com/LLMSELECTOR/LLMSELECTOR.git@[0-9a-f]+\#egg=.*#-e $PWD/third_party/LLMSELECTOR/llmselector#" \
    -e 's#^torch==([0-9.]+)$#torch==\1+cpu#' > "$req"
  [ -x "$V/$n/bin/python" ] || "$PY" -m venv "$V/$n"
  "$V/$n/bin/python" -m pip install -q --disable-pip-version-check --no-deps \
      --extra-index-url https://download.pytorch.org/whl/cpu -r "$req"
  { "$V/$n/bin/python" -c 'import sys,platform;print("python",sys.version.split()[0],platform.platform())'
    "$V/$n/bin/python" -m pip freeze --disable-pip-version-check; } > "$E/node_$n.txt"
  "$V/$n/bin/python" -m pip check --disable-pip-version-check > "$E/node_${n}_pipcheck.txt" 2>&1 || true
  echo "ok $n: $(diff <(tail -n +2 "$E/mac_$n.txt") <(tail -n +2 "$E/node_$n.txt") | grep -c '^[<>]') freeze lines differ; pip check: $(tail -1 "$E/node_${n}_pipcheck.txt")"
  rm -f "$req"
done

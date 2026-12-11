#!/usr/bin/env bash
# Clone every baseline's original repo at its pinned commit and verify the full hash.
# Third-party code stays in third_party/ (gitignored): several repos have no license.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p third_party
fetch() {  # name url sha
  local d="third_party/$1"
  if [ ! -d "$d/.git" ]; then
    git init -q "$d"
    git -C "$d" remote add origin "$2"
  fi
  if [ "$(git -C "$d" rev-parse -q --verify HEAD 2>/dev/null || true)" != "$3" ]; then
    git -C "$d" fetch -q --depth 1 origin "$3"
    git -C "$d" checkout -q --detach "$3"
  fi
  local got; got="$(git -C "$d" rev-parse HEAD)"
  [ "$got" = "$3" ] || { echo "HASH MISMATCH $1: got $got, want $3" >&2; exit 1; }
  # Paths that differ only by case (AgentCAP ships two .xlsx) overwrite each other on macOS; not an edit.
  local collide; collide="$(git -C "$d" ls-files | tr 'A-Z' 'a-z' | sort | uniq -d)"
  git -C "$d" status --porcelain --untracked-files=no | cut -c4- | while read -r f; do
    grep -qxF "$(echo "$f" | tr 'A-Z' 'a-z')" <<<"$collide" || { echo "MODIFIED SOURCE in $d: $f" >&2; exit 1; }
  done
  echo "ok  $1  $got"
}
fetch SCOPE       https://github.com/waetr/SCOPE-LLM-optimizer.git      2b8bfb6924b52e9ba784e6f5c1b06b8348ddcc2b
fetch agentopt    https://github.com/AgentOptimizer/agentopt-research.git 9be395d59558c9612e7707010b6600134ca345c4
fetch LLMSELECTOR https://github.com/LLMSELECTOR/LLMSELECTOR.git        29e22f35b800c085b0fc6f520f03f8060739c5c0
fetch MALBO       https://github.com/AntonioSabbatellaUni/LLM-Multi-Agent-Optimization-Framework.git 45b3aac8c7dab703dcd576a92a46332ddb6b9a1d
fetch AgentCAP    https://github.com/Auto-CAP/AgentCAP.git              0a79332f3ed15d39aa82dd7b27b935ec346d5661
fetch Atlas       https://github.com/polaris-slo-cloud/Atlas.git        897252dd99bd926829f44e3dffd775af93f67d5c
fetch palimpzest  https://github.com/mitdbg/palimpzest.git              807ed301c4d2457ef304647e6095184556bd1e83

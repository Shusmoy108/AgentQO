#!/bin/bash
# Final node handoff (fairness log 173): after the running sync_from_node.sh (and its backup) ends: replace sync, then the
# coverage fix (node-only files copied; job-log conflicts per the PI rule), then one verified backup.
# Usage: final_handoff.sh PID_TO_WAIT_FOR
set -uo pipefail
cd "$(dirname "$0")/../.."
while kill -0 "$1" 2>/dev/null; do sleep 30; done
echo "$(date '+%F %T') waited for $1; last backup: $(tail -1 third_party/.work/transfer/backup.log)"
bash scripts/baselines/sync_replace.sh || { echo "STOP: replace sync failed"; exit 1; }
# node-only files: every node file outside code environments with no Mac copy (and no node_logs/ counterpart)
T=third_party/.work/transfer/coverage_list_$(date +%Y%m%dT%H%M%S); mkdir -p "$T"
# old node: cc@129.114.109.226 (lease ended Dec 21)
ssh -4 -i ~/.ssh/agentqo-user.pem -n cc@129.114.109.73 'cd AgentQO && find . \( -path ./.git -o -path ./.provhome -o -path ./third_party/.venvs -o -path ./third_party/.work/prov -o -path ./third_party/.work/aq680_wt -o -path ./third_party/.work/s4b_wt -o -path ./third_party/AgentCAP -o -path ./third_party/Atlas -o -path ./third_party/LLMSELECTOR -o -path ./third_party/MALBO -o -path ./third_party/SCOPE -o -path ./third_party/SCOPE_osf -o -path ./third_party/agentopt -o -path ./third_party/palimpzest -o -name __pycache__ -o -name .pytest_cache \) -prune -o -type f -printf "%P\n"' \
  | grep -vE '^third_party/\.repro_node/scope(_cfg)?/[^/]+/(s46/)?x/' | sort > "$T/node_files.txt" || { echo "STOP: node listing failed"; exit 1; }
while IFS= read -r p; do
  [ -e "$p" ] || [ -e "third_party/.work/node_logs/${p#third_party/.work/}" ] || echo "$p"
done < "$T/node_files.txt" > "$T/missing.txt"
echo "$(date '+%F %T') node files $(wc -l < "$T/node_files.txt"), missing on the Mac $(wc -l < "$T/missing.txt"); $T"
bash scripts/baselines/node_coverage_fix.sh "$T/missing.txt" || { echo "STOP: coverage fix failed"; exit 1; }
bash scripts/baselines/backup.sh >> third_party/.work/transfer/backup.log 2>&1
echo "$(date '+%F %T') HANDOFF EXIT $?; $(tail -1 third_party/.work/transfer/backup.log)"

#!/bin/bash
# Fairness log 173: (a) copy node files that have no Mac copy; (b) job logs in raw_parts/ that differ: the node log goes in
# place, the Mac log moves to superseded/mac_registered/ (PI rule, entry 171). Every copied file is sha256-verified.
# Usage: node_coverage_fix.sh MISSING_LIST   (paths relative to the repo, one per line, none present on the Mac)
set -euo pipefail
cd "$(dirname "$0")/../.."
# old node: cc@129.114.109.226 (lease ended Dec 21)
N=${NODE:-cc@129.114.109.73}; SSH="ssh -4 -i $HOME/.ssh/agentqo-user.pem"
T=third_party/.work/transfer/coverage_$(date +%Y%m%dT%H%M%S); mkdir -p "$T"; : > "$T/moved.txt"
aside() {
  local d=third_party/.work/superseded/mac_registered/${1#third_party/.work/}
  [ ! -e "$d" ] || d="$d.mac_$(date +%Y%m%dT%H%M%S)"
  mkdir -p "$(dirname "$d")"; mv "$1" "$d"; echo "$1 -> $d" >> "$T/moved.txt"
}
# (a) missing files
while read -r p; do if [ -e "$p" ]; then echo "STOP: $p exists on the Mac"; exit 1; fi; done < "$1"
$SSH "$N" 'cd AgentQO && xargs -r -d "\n" sha256sum' < "$1" > "$T/missing.sha256"
# (b) job logs: node sha256 of every raw_parts log, compared with the Mac's
$SSH -n "$N" 'cd AgentQO && find third_party/.work/raw_parts -name "*.log" | sort | xargs -r -d "\n" sha256sum' > "$T/logs.sha256"
: > "$T/conflicts.txt"
while read -r h f; do
  [ -e "$f" ] || continue          # a node log with no Mac file: copied below like (a)
  [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$h" ] || echo "$f" >> "$T/conflicts.txt"
done < "$T/logs.sha256"
awk '{print $2}' "$T/logs.sha256" | while read -r f; do [ -e "$f" ] || echo "$f"; done > "$T/logs_missing.txt"
while read -r f; do aside "$f"; done < "$T/conflicts.txt"
cat <(awk '{print $2}' "$T/missing.sha256") "$T/conflicts.txt" "$T/logs_missing.txt" | sort -u > "$T/copy.list"
rsync -a --files-from="$T/copy.list" -e "$SSH" "$N:AgentQO/" .
cat "$T/missing.sha256" "$T/logs.sha256" | sort -u -k2 | awk 'NR==FNR{w[$0]; next} ($2 in w){print $1"  "$2}' "$T/copy.list" - > "$T/copied.sha256"
ok=yes; shasum -a 256 -c "$T/copied.sha256" > "$T/verify.txt" || ok=NO
echo "$(date '+%F %T') coverage fix: missing copied $(wc -l < "$T/missing.sha256"), log conflicts $(wc -l < "$T/conflicts.txt") (Mac logs moved aside $(wc -l < "$T/moved.txt" 2>/dev/null || echo 0)), node logs new $(wc -l < "$T/logs_missing.txt"), copied $(wc -l < "$T/copy.list"), verified $(grep -c ': OK$' "$T/verify.txt")/$(wc -l < "$T/copied.sha256"), checksums ok=$ok; $T" \
  | tee -a third_party/.work/transfer/sync.log

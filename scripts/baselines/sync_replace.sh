#!/bin/bash
# Node outputs that REPLACE Mac files (fairness log 148, 157): for every file under the node's replace trees, the Mac
# copy is checked by sha256: missing -> copied; same -> kept; different -> the Mac file moves to
# third_party/.work/superseded/mac_registered/<path> (aside(); never deleted or overwritten) and the node file is copied.
# Every copied file is verified against the node's sha256. Run on the Mac after sync_from_node.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."
# old node: cc@129.114.109.226 (lease ended Dec 21)
N=${NODE:-cc@129.114.109.73}; SSH="ssh -4 -i $HOME/.ssh/agentqo-user.pem"
T=third_party/.work/transfer/replace_$(date +%Y%m%dT%H%M%S); mkdir -p "$T"
TREES="results/split_confirmation results/search/s4b results/v2/B/node_inputs results/v2/B/provenance results/v2/B/node_rerun
 results/v2/B/compute results/v2/B/metrics results/v2/B/hb results/v2/B/figures results/v2/B/summary.md results/v2/B/sensitivity_literal_cap
 third_party/.repro_node third_party/.work/superseded third_party/.work/agentqo_peak results/v2/interaction
 third_party/.work/hb_20261217.log third_party/.work/hb_env_20261217.txt results/v2/B/paper_audit_checks.txt results/v2/n1_n3 results/v2/review results/v2/P6 results/v2/deploy results/v2/deploy2"
TREES=$(echo $TREES)  # one line: a newline inside the remote command would end the find early
# SCOPE repro run folders hold a copy of the input archive third_party/SCOPE_osf/x (byte-identical, fairness log 170)
INPUT_COPIES='^third_party/\.repro_node/scope(_cfg)?/[^/]+/(s46/)?x/'
# PI rule (fairness log 171): the Mac file moves to superseded/mac_registered/<path> (third_party/.work/ dropped from the
# path), with the suffix .mac_<time> if that path is taken; never deleted or overwritten. Each move goes to $T/moved.txt.
aside() {
  local d; case $1 in third_party/.work/*) d=third_party/.work/superseded/mac_registered/${1#third_party/.work/};;
    *) d=third_party/.work/superseded/mac_registered/$1;; esac
  [ ! -e "$d" ] || d="$d.mac_$(date +%Y%m%dT%H%M%S)"
  mkdir -p "$(dirname "$d")"; mv "$1" "$d"; echo "$1 -> $d" >> "$T/moved.txt"
}
MERGED='results/v2/B/raw/(agentopt|scope|malbo|llmselector)_[^/]*/[^/]*\.csv'
$SSH -n "$N" "cd AgentQO && { find $TREES -type f 2>/dev/null; find results/v2/B/raw -type f -name '*.csv' | grep -E '$MERGED'; } \
  | grep -v '/\.git/' | grep -vE '$INPUT_COPIES' | sort | xargs -r -d '\n' sha256sum" > "$T/node.sha256"
: > "$T/copy.list"; moved=0; same=0
while read -r h f; do
  if [ -e "$f" ]; then
    if [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$h" ]; then same=$((same + 1)); continue; fi
    aside "$f"; moved=$((moved + 1))
  fi
  echo "$f" >> "$T/copy.list"
done < "$T/node.sha256"
$SSH "$N" "cd AgentQO && tr '\\n' '\\0' | xargs -0 -r stat -c %s" < "$T/copy.list" | python3 scripts/baselines/space_guard.py . --sizes "sync $T" || exit 1   # fairness log 212
rsync -a --files-from="$T/copy.list" -e "$SSH" "$N:AgentQO/" .
awk 'NR==FNR{w[$0]; next} ($2 in w){print $1"  "$2}' "$T/copy.list" "$T/node.sha256" > "$T/copied.sha256"
ok=yes; [ -s "$T/copied.sha256" ] && { shasum -a 256 -c "$T/copied.sha256" > "$T/verify.txt" || ok=NO; }
echo "$(date '+%F %T') replace sync: node files $(wc -l < "$T/node.sha256"), same $same, copied $(wc -l < "$T/copy.list") (Mac copies moved aside $moved), checksums ok=$ok; $T" \
  | tee -a third_party/.work/transfer/sync.log

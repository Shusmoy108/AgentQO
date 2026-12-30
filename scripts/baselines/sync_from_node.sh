#!/bin/bash
# sync_from_node.sh  Copy finished node outputs to this Mac and verify them (run from the Mac; the node holds no
# credentials and never pushes). Every 6 hours and at every milestone (fairness log 89). Then backup.sh if the SSK is mounted.
#  - results: raw_parts/**/*.csv, exploratory_cap4h/**/*.csv (fairness log 103), raw_parts_secondary/**/*.csv, equivalence/**/*.csv (node, rep1, rep2; never .part),
#    the node's SCOPE reproduction recommendations (.repro_node/scope/*.recommendations.json)
#    copied only where the Mac has no file (skip-existing). A file present on both with different bytes is a CONFLICT:
#    the node file goes in place and the Mac file moves to superseded/mac_registered/ (PI rule, fairness log 171).
#  - _jobs.csv, _jobs_secondary.csv, _jobs_host.csv: a snapshot taken on the node after the manifest replaces the Mac's copy
#    only if the Mac's is a prefix of it; checked against the snapshot's sha256.
#  - node logs (run_baselines, governor, equivalence, every job's .log and .killed) -> third_party/.work/node_logs/ (never
#    next to the Mac's own job logs).
# Every copied file is checked with shasum -a 256 -c against a manifest made on the node.
set -euo pipefail
cd "$(dirname "$0")/../.."
# old node: cc@129.114.109.226 (lease ended Dec 21)
N=${NODE:-cc@129.114.109.73}; SSH="ssh -4 -i $HOME/.ssh/agentqo-user.pem"
T=third_party/.work/transfer/sync_$(date +%Y%m%dT%H%M%S); mkdir -p "$T" third_party/.work/node_logs
# audit of output files against their job logs before copying (fairness log 108): files that do not count -> quarantine
$SSH -n "$N" 'cd AgentQO && python3 scripts/baselines/audit_outputs.py --apply' > "$T/audit.txt" 2>&1 || echo "AUDIT FAILED (see $T/audit.txt)"
$SSH "$N" 'cd AgentQO && { find third_party/.work/raw_parts third_party/.work/raw_parts_secondary third_party/.work/exploratory_cap4h results/v2/B/equivalence third_party/.work/agentqo_peak third_party/.work/confirm_alone results/v2/B/confirm_alone \
    results/v2/B/raw/agentqo results/v2/B/raw/ref_random_search results/v2/B/raw/ref_structural results/v2/B/raw/ref_all_small \
    results/v2/B/raw/ref_all_large results/v2/B/node_rerun third_party/.work/superseded/mac_registered \
    -type f -name "*.csv" 2>/dev/null; find third_party/.repro_node/scope third_party/.repro_node/scope_cfg -name "*.recommendations.json" 2>/dev/null;
    find results/split_confirmation/exploratory/baseline_cells -name "*.json" 2>/dev/null;
    find results/v2/liu results/v2/liu2 results/v2/liu3 -mindepth 2 -type f 2>/dev/null; } | sort |
    xargs -d "\n" sha256sum' > "$T/node.sha256"
# job logs grow while jobs run: snapshot them AFTER the manifest (so every listed file has its row), copy the snapshot
$SSH -n "$N" 'cd AgentQO && S=third_party/.work/sync_snap && mkdir -p $S/raw $S/exploratory_cap4h &&
    cp -p results/v2/B/raw/_jobs*.csv $S/raw/ && { cp -p results/v2/B/exploratory_cap4h/_jobs*.csv $S/exploratory_cap4h/ 2>/dev/null; true; } &&
    sha256sum $S/raw/_jobs*.csv $(ls $S/exploratory_cap4h/_jobs*.csv 2>/dev/null)' > "$T/snap.sha256"
conflicts=0; : > "$T/copy.list"
# PI rule (fairness log 171): on a conflict the node file goes in place and the Mac file moves to
# superseded/mac_registered/<path> (suffix .mac_<time> if taken; never deleted); every move is listed in $T/moved.txt.
aside() {
  local d; case $1 in third_party/.work/*) d=third_party/.work/superseded/mac_registered/${1#third_party/.work/};;
    *) d=third_party/.work/superseded/mac_registered/$1;; esac
  [ ! -e "$d" ] || d="$d.mac_$(date +%Y%m%dT%H%M%S)"
  mkdir -p "$(dirname "$d")"; mv "$1" "$d"; echo "CONFLICT $2: $1 -> $d" | tee -a "$T/moved.txt"; conflicts=$((conflicts + 1))
}
# Node reruns (fairness log 148): a Mac file the node replaced moves to superseded/mac_registered/ on the Mac too (same
# path), only if its sha256 equals the node's moved copy; never deleted. The loop below then copies the node's new file.
$SSH -n "$N" 'cd AgentQO/third_party/.work/superseded/mac_registered 2>/dev/null && find . -type f | sed "s|^\./||" | sort | xargs -r -d "\n" sha256sum' > "$T/macreg.sha256" || true
moved=0
while read -r h p; do
  case $p in results/*) src=$p;; *) src=third_party/.work/$p;; esac
  dst=third_party/.work/superseded/mac_registered/$p
  if [ -e "$dst" ] || [ ! -e "$src" ]; then continue; fi
  if [ "$(shasum -a 256 "$src" | cut -d' ' -f1)" = "$h" ]; then mkdir -p "$(dirname "$dst")"; mv "$src" "$dst"; moved=$((moved + 1))
  else aside "$src" "(Mac file differs from the node's moved copy)"; fi
done < "$T/macreg.sha256"
while read -r h f; do
  case $f in
    *)
      if [ ! -e "$f" ]; then echo "$f" >> "$T/copy.list"
      elif [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" != "$h" ]; then aside "$f" "(differs)"; echo "$f" >> "$T/copy.list"; fi;;
  esac
done < "$T/node.sha256"
$SSH "$N" "cd AgentQO && tr '\\n' '\\0' | xargs -0 -r stat -c %s" < "$T/copy.list" | python3 scripts/baselines/space_guard.py . --sizes "sync $T" || exit 1   # fairness log 212
rsync -a --files-from="$T/copy.list" -e "$SSH" "$N:AgentQO/" .
snap_ok=yes; : > "$T/snap_verify.txt"
while read -r h f; do   # third_party/.work/sync_snap/<raw|exploratory_cap4h>/_jobs*.csv -> results/v2/B/<...>/
  d=results/v2/B/${f#third_party/.work/sync_snap/}
  if [ -f "$d" ] && ! $SSH -n "$N" "head -c $(stat -f %z "$d") AgentQO/$f" | cmp -s - "$d"; then
    aside "$d" "(not a prefix)"; fi
  mkdir -p "$(dirname "$d")"; rsync -a -e "$SSH" "$N:AgentQO/$f" "$d"
  if [ "$(shasum -a 256 "$d" | cut -d' ' -f1)" = "$h" ]; then echo "$d: OK" >> "$T/snap_verify.txt"; else echo "$d: FAILED" >> "$T/snap_verify.txt"; snap_ok=NO; fi
done < "$T/snap.sha256"
$SSH "$N" 'cd AgentQO/third_party/.work && find run_baselines*.log governor.log equivalence*.log determinism*.log raw_parts raw_parts_secondary exploratory_cap4h agentqo_peak confirm_alone -name "*.log" -o -name "*.killed" 2>/dev/null | tar cf - -T -' | tar xf - -C third_party/.work/node_logs || true
$SSH "$N" 'cd AgentQO/third_party/.repro_node && tar cf - scope/*.txt scope_cfg/*.txt 2>/dev/null' | tar xf - -C third_party/.work/node_logs || true
$SSH "$N" 'cd AgentQO && find results/split_confirmation/exploratory/baseline_cells third_party/.work/baseline_record*.log -name "*.log" -o -name "*.killed" 2>/dev/null | tar cf - -T -' | tar xf - -C third_party/.work/node_logs || true
python3 scripts/baselines/audit_outputs.py --apply > "$T/audit_mac.txt" 2>&1 || echo "MAC AUDIT FAILED"   # same rule on the Mac copies
awk 'NR==FNR{w[$0]; next} ($2 in w){print $1"  "$2}' "$T/copy.list" "$T/node.sha256" > "$T/copied.sha256"
if [ -s "$T/copied.sha256" ]; then shasum -a 256 -c "$T/copied.sha256" > "$T/verify.txt" && ok=yes || ok=NO; else : > "$T/verify.txt"; ok=yes; fi
[ "$snap_ok" = yes ] || ok=NO
echo "$(date '+%F %T') audit: node $(grep -c "^NOT COUNTED" "$T/audit.txt") / Mac $(grep -c "^NOT COUNTED" "$T/audit_mac.txt") not counted; copied $(wc -l < "$T/copy.list") files, checksums ok=$ok ($(grep -c ': OK$' "$T/verify.txt")/$(wc -l < "$T/copied.sha256"); job logs $(grep -c ': OK$' "$T/snap_verify.txt")/$(wc -l < "$T/snap.sha256")), conflicts=$conflicts, Mac rows moved to mac_registered $moved; $T" | tee -a third_party/.work/transfer/sync.log
memfree=$(memory_pressure 2>/dev/null | awk '/free percentage/{gsub("%","",$NF); print $NF+0}'); press=$(sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null)
if [ "$ok" = yes ] && [ "${NO_BACKUP:-0}" != 1 ] && [ -d /Volumes/Shusmoy ]; then
  if [ "${memfree:-0}" -gt 30 ] && [ "${press:-0}" = 1 ]; then taskpolicy -b nice -n 15 scripts/baselines/backup.sh
  else echo "$(date '+%F %T') backup SKIPPED: Mac free memory ${memfree:-?}%, pressure level ${press:-?} (needs > 30% and normal = 1); retry at the next sync" | tee -a third_party/.work/transfer/sync.log; fi
fi
# at least one complete, verified backup every 24 h (PI rule): newest backup folder with a MANIFEST.sha256, not marked INCOMPLETE
last=$(ls -td /Volumes/Shusmoy/AgentQO/baselines_backup_* 2>/dev/null | grep -v INCOMPLETE | while read -r b; do [ -f "$b/MANIFEST.sha256" ] && { echo "$b"; break; }; done)
age=$(( ( $(date +%s) - $(stat -f %m "${last:-/nonexistent}" 2>/dev/null || echo 0) ) / 3600 ))
[ "$age" -ge 24 ] && echo "- BACKUP WARNING $(date '+%F %T'): no complete verified backup for ${age} h (last: ${last:-none})." | tee -a STATUS.md
exit 0

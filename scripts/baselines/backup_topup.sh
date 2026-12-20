#!/bin/bash
# Final close-out (fairness log 211): bring an existing verified backup up to date after sync_replace.sh, in place,
# because the SSK has room for only one more backup. Same source list as backup.sh; rsync -rtc (checksums) copies only new or
# changed files (no extended attributes, so no ._ files); nothing in the backup is deleted. Then a new manifest over
# the whole folder, shasum -c, and a source vs backup file count.  Usage: backup_topup.sh /Volumes/Shusmoy/AgentQO/baselines_backup_TS
set -euo pipefail
cd /Users/shusmoychowdhury/AgentQO
B=$1; [ -f "$B/MANIFEST.sha256" ] || { echo "$(date +%T) TOPUP SKIPPED: $B has no manifest"; exit 1; }
SRC="third_party/.work/raw_parts third_party/.work/run_baselines.log third_party/.repro results/v2/B"
for d in third_party/.work/quarantine third_party/.work/superseded third_party/.work/raw_parts_secondary third_party/.work/exploratory_cap4h \
  third_party/.work/node_logs third_party/.work/agentqo_peak third_party/.work/confirm_alone third_party/.work/node_only_closeout_20261219 \
  third_party/.repro_node results/search results/split_confirmation results/latsim results/v2/review results/v2/P6 results/v2/n1_n3 \
  results/v2/deploy results/v2/deploy2 results/v2/interaction results/v2_dry_a13 results/v2_q4 results/v2_t20_logs results/v2_t20_zips \
  results/v2_t20b results/v2_t20b_logs results/v2_t20b_zips results/v2_t20c results/v2_t20c_logs results/v2_t20c_zips results/provenance.md; do
  [ -e $d ] && SRC="$SRC $d"; done
rsync -rtRc $SRC "$B/"   # -R keeps each path relative to the repo, as backup.sh lays it out
(cd "$B" && find . -type f ! -name '._*' ! -name .DS_Store ! -name MANIFEST.sha256 -print0 | sort -z | xargs -0 shasum -a 256 > MANIFEST.sha256 && shasum -a 256 -c MANIFEST.sha256 > /dev/null)
src=$(find $SRC -type f ! -name '._*' ! -name .DS_Store | wc -l); bk=$(wc -l < "$B/MANIFEST.sha256")
echo "$(date +%T) VERIFIED $B $bk files (top-up after replace sync; source $src files)"

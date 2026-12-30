#!/bin/bash
# Checksummed backup of the baseline work to the SSK drive (same contents as the manual backups). -X: no extended
# attributes, so the exFAT drive gets no ._ files.
set -euo pipefail
cd /Users/shusmoychowdhury/AgentQO
# never write into /Volumes on the boot disk when the drive is not mounted
mount | grep -q " on /Volumes/Shusmoy " || { echo "$(date +%T) SKIPPED: /Volumes/Shusmoy is not mounted"; exit 1; }
TS=$(date +%Y%m%dT%H%M%S); B=/Volumes/Shusmoy/AgentQO/baselines_backup_$TS
bash scripts/baselines/backup_sources.sh | python3 scripts/baselines/space_guard.py /Volumes/Shusmoy --paths "backup $TS" || exit 1   # fairness log 212
mkdir -p "$B/third_party/.work" "$B/results/v2"
cp -RX third_party/.work/raw_parts "$B/third_party/.work/"; cp -X third_party/.work/run_baselines.log "$B/third_party/.work/"
cp -RX third_party/.repro "$B/third_party/"; cp -RX results/v2/B "$B/results/v2/"
[ -d third_party/.work/quarantine ] && cp -RX third_party/.work/quarantine "$B/third_party/.work/"
[ -d third_party/.work/superseded ] && cp -RX third_party/.work/superseded "$B/third_party/.work/"
for d in third_party/.work/raw_parts_secondary third_party/.work/exploratory_cap4h third_party/.work/node_logs third_party/.work/agentqo_peak third_party/.work/confirm_alone third_party/.work/node_only_closeout_20261219; do [ -d $d ] && cp -RX $d "$B/third_party/.work/"; done
[ -d third_party/.repro_node ] && cp -RX third_party/.repro_node "$B/third_party/"
# node-only rule (fairness log 157): every result tree the node reruns replace, whole
for d in results/search results/split_confirmation results/latsim; do [ -d $d ] && cp -RX $d "$B/results/"; done
# node review/analysis trees synced since 2026-12-18 (fairness log 194): they were missing from the backup
for d in results/v2/review results/v2/P6 results/v2/n1_n3 results/v2/deploy results/v2/deploy2 results/v2/interaction results/v2/liu results/v2/liu2 results/v2/liu3; do [ -d $d ] && cp -RX $d "$B/results/v2/"; done
# results trees on the node that no backup held (fairness log 196)
for d in results/v2_dry_a13 results/v2_q4 results/v2_t20_logs results/v2_t20_zips results/v2_t20b results/v2_t20b_logs results/v2_t20b_zips results/v2_t20c results/v2_t20c_logs results/v2_t20c_zips; do [ -d $d ] && cp -RX $d "$B/results/"; done
cp -X results/provenance.md "$B/results/"
# files can change while the batch runs: checksum the copy, then verify the copy against it
(cd "$B" && find . -type f ! -name '._*' ! -name .DS_Store ! -name MANIFEST.sha256 -print0 | sort -z | xargs -0 shasum -a 256 > MANIFEST.sha256 && shasum -a 256 -c MANIFEST.sha256 > /dev/null)
echo "$(date +%T) VERIFIED $B $(wc -l < "$B/MANIFEST.sha256") files"

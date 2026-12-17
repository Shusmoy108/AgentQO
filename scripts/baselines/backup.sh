#!/bin/bash
# Checksummed backup of the baseline work to the SSK drive (same contents as the manual backups). -X: no extended
# attributes, so the exFAT drive gets no ._ files.
set -euo pipefail
cd /Users/shusmoychowdhury/AgentQO
# never write into /Volumes on the boot disk when the drive is not mounted
mount | grep -q " on /Volumes/Shusmoy " || { echo "$(date +%T) SKIPPED: /Volumes/Shusmoy is not mounted"; exit 1; }
TS=$(date +%Y%m%dT%H%M%S); B=/Volumes/Shusmoy/AgentQO/baselines_backup_$TS
mkdir -p "$B/third_party/.work" "$B/results/v2"
cp -RX third_party/.work/raw_parts "$B/third_party/.work/"; cp -X third_party/.work/run_baselines.log "$B/third_party/.work/"
cp -RX third_party/.repro "$B/third_party/"; cp -RX results/v2/B "$B/results/v2/"
[ -d third_party/.work/quarantine ] && cp -RX third_party/.work/quarantine "$B/third_party/.work/"
[ -d third_party/.work/superseded ] && cp -RX third_party/.work/superseded "$B/third_party/.work/"
for d in third_party/.work/raw_parts_secondary third_party/.work/exploratory_cap4h third_party/.work/node_logs third_party/.work/agentqo_peak third_party/.work/confirm_alone; do [ -d $d ] && cp -RX $d "$B/third_party/.work/"; done
[ -d third_party/.repro_node ] && cp -RX third_party/.repro_node "$B/third_party/"
[ -d results/search/s4b ] && mkdir -p "$B/results/search" && cp -RX results/search/s4b "$B/results/search/"
[ -d results/split_confirmation/exploratory/baseline_cells ] && mkdir -p "$B/results/split_confirmation/exploratory" && cp -RX results/split_confirmation/exploratory/baseline_cells "$B/results/split_confirmation/exploratory/"
# files can change while the batch runs: checksum the copy, then verify the copy against it
(cd "$B" && find . -type f ! -name '._*' ! -name .DS_Store ! -name MANIFEST.sha256 -print0 | sort -z | xargs -0 shasum -a 256 > MANIFEST.sha256 && shasum -a 256 -c MANIFEST.sha256 > /dev/null)
echo "$(date +%T) VERIFIED $B $(wc -l < "$B/MANIFEST.sha256") files"

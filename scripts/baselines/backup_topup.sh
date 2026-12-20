#!/bin/bash
# Final close-out (fairness log 211): bring an existing verified backup up to date after sync_replace.sh, in place,
# because the SSK has room for only one more backup. Same source list as backup.sh; rsync -rtc (checksums) copies only new or
# changed files (no extended attributes, so no ._ files); nothing in the backup is deleted. Then a new manifest over
# the whole folder, shasum -c, and a source vs backup file count.  Usage: backup_topup.sh /Volumes/Shusmoy/AgentQO/baselines_backup_TS
set -euo pipefail
cd /Users/shusmoychowdhury/AgentQO
B=$1; [ -f "$B/MANIFEST.sha256" ] || { echo "$(date +%T) TOPUP SKIPPED: $B has no manifest"; exit 1; }
SRC=$(bash scripts/baselines/backup_sources.sh | tr '\n' ' ')
rsync -rtRcn -v $SRC "$B/" 2>/dev/null | grep -v '^Transfer starting\|^sent \|^total size\|^$\|/$' | python3 scripts/baselines/space_guard.py /Volumes/Shusmoy --paths "topup $B" || exit 1   # fairness log 212
rsync -rtRc $SRC "$B/"   # -R keeps each path relative to the repo, as backup.sh lays it out
(cd "$B" && find . -type f ! -name '._*' ! -name .DS_Store ! -name MANIFEST.sha256 -print0 | sort -z | xargs -0 shasum -a 256 > MANIFEST.sha256 && shasum -a 256 -c MANIFEST.sha256 > /dev/null)
src=$(find $SRC -type f ! -name '._*' ! -name .DS_Store | wc -l); bk=$(wc -l < "$B/MANIFEST.sha256")
echo "$(date +%T) VERIFIED $B $bk files (top-up after replace sync; source $src files)"

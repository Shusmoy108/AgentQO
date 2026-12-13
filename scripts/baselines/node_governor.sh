#!/bin/bash
# node_governor.sh  Memory governor for the Chameleon node (Linux; PI rules 2026-12-12, fairness log 89). One check every
# 30 s, one line per check in third_party/.work/governor.log. Free = MemAvailable / MemTotal (no swap on the node).
#  free < GOV_HOLD (20%)                 -> hold new batch starts (third_party/.work/governor_hold) until free >= 20%
#  free < GOV_KILL (10%)                 -> kill the newest exploratory recorder job, else the newest batch job: "memory-killed (pressure), rerun later"
#  one job's RSS > GOV_JOB_PCT (85%) of RAM -> kill it: "memory-killed: above 85% of node RAM"
# A killed job leaves no CSV, so the next runner pass reruns it (reason logged first). Every action goes to the fairness
# log and STATUS.md on the node (copied to the Mac with the results). Never SIGSTOP: SIGTERM, then SIGKILL after 10 s.
cd "$(dirname "$0")/../.."
W=third_party/.work; HOLD=$W/governor_hold; FLOG=results/v2/B/fairness_log.md
GOV_HOLD=${GOV_HOLD:-20}; GOV_KILL=${GOV_KILL:-10}; GOV_JOB_PCT=${GOV_JOB_PCT:-85}
TOTAL_KB=$(awk '/^MemTotal:/{print $2}' /proc/meminfo); JOB_KB=$((TOTAL_KB * GOV_JOB_PCT / 100))
now() { date '+%F %T'; }
note() {
  local n; n=$(awk -F'|' '/^\| [0-9]+ \|/{n=$2+0} END{print n+1}' "$FLOG")
  echo "| $n | $(now) ($(hostname)): node memory governor (scripts/baselines/node_governor.sh): $1. | Memory rules (fairness log 89). | nobody |" >> "$FLOG"
  echo "- GOVERNOR $(now) ($(hostname)): $1." >> STATUS.md
  echo "$(now) ACTION $1" >> $W/governor.log
}
free_pct() { awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{print int(100*a/t)}' /proc/meminfo; }
jobs_newest_first() { ps -eo pid=,etimes=,rss=,args= | awk '/agentqo\.baselines\.adapters|baseline_record\.py/ && /--out/ && !/awk/ {print $2, $1, $3, $NF}' | sort -n; }
# exploratory recorder jobs (fairness log 119) go first under pressure, newest first; then the batch, newest first
kill_order() { jobs_newest_first | grep baseline_cells; jobs_newest_first | grep -v baseline_cells; }
kill_job() {  # pid out status free
  local key=${2%.part}; echo "$3" > "$key.killed"
  kill -TERM "$1" 2>/dev/null; sleep 10; kill -KILL "$1" 2>/dev/null
  note "killed ${2#*raw_parts*/} (pid $1) at free=$4%: \"$3\""
}
while true; do
  f=$(free_pct); line="$(now) free=${f}% hold=$([ -f $HOLD ] && echo on || echo off) jobs=$(jobs_newest_first | grep -c .)"
  while read -r e p rss o; do
    [ -z "$p" ] && continue
    [ "$rss" -gt $((4 * 1024 * 1024)) ] && line+=" | ${o#*raw_parts*/} $((rss / 1048576))GB"
    [ "$rss" -gt "$JOB_KB" ] && kill_job "$p" "$o" "memory-killed: above ${GOV_JOB_PCT}% of node RAM ($((rss / 1048576)) GB)" "$f"
  done <<< "$(jobs_newest_first)"
  echo "$line" >> $W/governor.log
  if [ "$f" -lt "$GOV_KILL" ]; then
    touch $HOLD
    read -r e p rss o <<< "$(kill_order | head -1)"
    [ -n "$p" ] && kill_job "$p" "$o" "memory-killed (pressure), rerun later" "$f"
  elif [ "$f" -lt "$GOV_HOLD" ]; then
    [ -f $HOLD ] || echo "$(now) hold on (free=${f}%)" >> $W/governor.log; touch $HOLD
  elif [ -f $HOLD ]; then
    rm -f $HOLD; echo "$(now) hold released" >> $W/governor.log
  fi
  sleep 30
done

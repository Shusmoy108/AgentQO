#!/bin/bash
# governor.sh  Memory governor; one check every 60 s, one line per check in third_party/.work/governor.log.
# Thresholds (fairness log 76; env overrides): GOV_HOLD=40 (free % below which nothing new starts: governor_hold),
# GOV_KILL=20 (free % below which it acts), GOV_LIMIT_MB=6144 (per-job footprint limit).
#  free < GOV_HOLD or pressure warn      -> hold new batch starts until free >= GOV_HOLD and pressure normal
#  free < GOV_KILL or pressure critical  -> kill the newest batch job ("memory-killed (pressure), rerun later")
#  a batch job above GOV_LIMIT_MB        -> kill it ("memory-killed, needs big machine"); pair -> _big_machine_queue.txt
#  the SCOPE seed-42 rerun is stopped only when memory is critical and no batch job is left to kill, or when it itself
#  exceeds GOV_LIMIT_MB (with GOV_SCOPE_WITH_ANY=1 it is also stopped whenever the governor kills anything: the setting
#  used while the SCOPE rerun ran alone, fairness log 76).
# Free = kern.memorystatus_level (what memory_pressure prints); footprint = phys_footprint (includes compressed memory).
# Every action is appended to the fairness log and to STATUS.md. Never SIGSTOP: SIGTERM, then SIGKILL after 10 s.
cd "$(dirname "$0")/../.."
W=third_party/.work; HOLD=$W/governor_hold; BIG=results/v2/B/raw/_big_machine_queue.txt; FLOG=results/v2/B/fairness_log.md
GOV_HOLD=${GOV_HOLD:-40}; GOV_KILL=${GOV_KILL:-20}; LIMIT_MB=${GOV_LIMIT_MB:-6144}
now() { date '+%F %T'; }
note() {   # $1 what happened. Fairness-log row + STATUS.md line (committed by the next session; never pushed from here)
  local n; n=$(awk -F'|' '/^\| [0-9]+ \|/{n=$2+0} END{print n+1}' "$FLOG")
  echo "| $n | $(now): memory governor (scripts/baselines/governor.sh): $1. | Memory limits (fairness log 75, 76). | nobody |" >> "$FLOG"
  echo "- GOVERNOR $(now): $1." >> STATUS.md
  echo "$(now) ACTION $1" >> $W/governor.log
}
secs() { awk -F'[-:]' '{s=0; m=1; for(i=NF;i>0;i--){s+=$i*m; m=(i==NF||i==NF-1)?m*60:(i==NF-2?m*24:m)} print s}' <<< "$1"; }
fp_mb() { footprint -p "$1" 2>/dev/null | awk '/phys_footprint:/{v=$2; u=$3; print int(u=="GB"?v*1024:(u=="MB"?v:v/1024)); exit}'; }
stop_pid() { kill -TERM -- "$1" 2>/dev/null; sleep 10; kill -KILL -- "$1" 2>/dev/null; }
batch_jobs() { ps -Ao pid=,etime=,command= | awk '/agentqo\.baselines\.adapters/ && /--out/ {print $1, $2, $NF}' |
               while read -r p e o; do echo "$(secs "$e") $p $o"; done | sort -n; }   # newest first
scope_pgid() { local p; p=$(pgrep -f '^[^ ]*[Pp]ython[^ ]* .*scope_repro.py SCOPEOptimizer' | head -1); [ -n "$p" ] && ps -o pgid= -p "$p" | tr -d ' '; }
stop_scope() {   # $1 why
  local g; g=$(scope_pgid); [ -z "$g" ] && return
  stop_pid "-$g"; note "stopped the SCOPE seed-42 rerun (process group $g) because $1; it restarts from scratch later"
}
kill_job() {  # pid part status free
  local key=${2%.part} rel=${2#*raw_parts/}; echo "$3" > "$key.killed"; stop_pid "$1"
  note "killed ${rel%.part} (pid $1) at free=$4%: \"$3\""
}
while true; do
  lvl=$(sysctl -n kern.memorystatus_level); pr=$(sysctl -n kern.memorystatus_vm_pressure_level)  # 1 normal, 2 warn, 4 critical
  acted=""; line="$(now) free=${lvl}% pressure=$pr hold=$([ -f $HOLD ] && echo on || echo off)"
  while read -r e p o; do
    [ -z "$p" ] && continue
    mb=$(fp_mb "$p"); line+=" | ${o#*raw_parts/} ${mb:-?}MB"
    if [ -n "$mb" ] && [ "$mb" -gt "$LIMIT_MB" ]; then
      rel=${o#*raw_parts/}; IFS=/ read -r fam m s _ <<< "$rel"
      kill_job "$p" "$o" "memory-killed, needs big machine" "$lvl"; [ "${GOV_SCOPE_WITH_ANY:-0}" = 1 ] && acted="a job above ${LIMIT_MB} MB"
      grep -q "^$fam:$m:$s " "$BIG" 2>/dev/null || echo "$fam:$m:$s  # $(now) ${mb} MB on ${rel%.part}" >> "$BIG"
    fi
  done <<< "$(batch_jobs)"
  g=$(scope_pgid); if [ -n "$g" ]; then smb=$(fp_mb "$(pgrep -f '^[^ ]*[Pp]ython[^ ]* .*scope_repro.py SCOPEOptimizer' | head -1)"); line+=" | scope ${smb:-?}MB"
    [ -n "$smb" ] && [ "$smb" -gt "$LIMIT_MB" ] && acted="the SCOPE rerun itself reached ${smb} MB"; fi
  echo "$line" >> $W/governor.log
  if [ "$lvl" -lt "$GOV_KILL" ] || [ "$pr" -ge 4 ]; then
    touch $HOLD
    read -r e p o <<< "$(batch_jobs | head -1)"
    if [ -n "$p" ]; then
      kill_job "$p" "$o" "memory-killed (pressure), rerun later" "$lvl"
      [ "${GOV_SCOPE_WITH_ANY:-0}" = 1 ] && acted="memory was critical (free=${lvl}%, pressure=$pr)"
    else
      acted="memory was critical (free=${lvl}%, pressure=$pr) with no batch job left"
    fi
  elif [ "$lvl" -lt "$GOV_HOLD" ] || [ "$pr" -ge 2 ]; then
    [ -f $HOLD ] || echo "$(now) hold on (free=${lvl}%, pressure=$pr)" >> $W/governor.log; touch $HOLD
  elif [ -f $HOLD ]; then
    rm -f $HOLD; echo "$(now) hold released" >> $W/governor.log
  fi
  [ -n "$acted" ] && stop_scope "$acted"
  sleep 60
done

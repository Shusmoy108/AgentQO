#!/bin/bash
# governor.sh  Memory governor for the baseline batch; one check every 60 s, one line per check in third_party/.work/governor.log.
#  free < 30% or pressure warn     -> hold new starts (third_party/.work/governor_hold) until free > 40% and pressure normal
#  free < 15% or pressure critical -> kill the most recently started batch job ("memory-killed (pressure), rerun later")
#  any batch job footprint > 16 GiB -> kill it ("memory-killed, rerun alone"); its (method, setting) goes to _run_alone.txt
#  the SCOPE rerun is killed only when memory is critical and no batch job is left
# Free = kern.memorystatus_level (what memory_pressure prints); footprint = phys_footprint (includes compressed memory).
# Every kill is appended to the fairness log. Never SIGSTOP: SIGTERM, then SIGKILL after 10 s.
cd "$(dirname "$0")/../.."
W=third_party/.work; HOLD=$W/governor_hold; ALONE=results/v2/B/raw/_run_alone.txt; FLOG=results/v2/B/fairness_log.md
LIMIT_MB=${GOV_LIMIT_MB:-16384}
now() { date '+%F %T'; }
flog() {   # one fairness-log row per kill
  local n; n=$(awk -F'|' '/^\| [0-9]+ \|/{n=$2+0} END{print n+1}' "$FLOG")
  echo "| $n | $(now): memory governor (scripts/baselines/governor.sh) killed $1. | $2 | nobody |" >> "$FLOG"
}
secs() { awk -F'[-:]' '{s=0; m=1; for(i=NF;i>0;i--){s+=$i*m; m=(i==NF||i==NF-1)?m*60:(i==NF-2?m*24:m)} print s}' <<< "$1"; }
fp_mb() { footprint -p "$1" 2>/dev/null | awk '/phys_footprint:/{v=$2; u=$3; print int(u=="GB"?v*1024:(u=="MB"?v:v/1024)); exit}'; }
stop_pid() { kill -TERM "$1" 2>/dev/null; sleep 10; kill -KILL "$1" 2>/dev/null; }
kill_job() {  # pid part reason
  local key=${2%.part}; echo "$3" > "$key.killed"; stop_pid "$1"
  echo "$(now) KILLED pid $1 ${key#*raw_parts/} : $3" >> $W/governor.log
}
while true; do
  lvl=$(sysctl -n kern.memorystatus_level); pr=$(sysctl -n kern.memorystatus_vm_pressure_level)  # 1 normal, 2 warn, 4 critical
  # batch jobs: pid, elapsed, --out path; newest first
  jobs=$(ps -Ao pid=,etime=,command= | awk '/agentqo\.baselines\.adapters/ && /--out/ {print $1, $2, $NF}' |
         while read -r p e o; do echo "$(secs "$e") $p $o"; done | sort -n)
  line="$(now) free=${lvl}% pressure=$pr hold=$([ -f $HOLD ] && echo on || echo off)"
  while read -r e p o; do
    [ -z "$p" ] && continue
    mb=$(fp_mb "$p"); line+=" | ${o#*raw_parts/} ${mb:-?}MB"
    if [ -n "$mb" ] && [ "$mb" -gt "$LIMIT_MB" ]; then
      rel=${o#*raw_parts/}; IFS=/ read -r fam m s _ <<< "$rel"
      kill_job "$p" "$o" "memory-killed, rerun alone"
      grep -qx "$fam:$m:$s.*" "$ALONE" 2>/dev/null || echo "$fam:$m:$s  # $(now) ${mb} MB on ${rel%.part}" >> "$ALONE"
      flog "$rel (pid $p) at ${mb} MB footprint, above the 16 GiB per-job limit; marked \"memory-killed, rerun alone\", and $fam:$m:$s is deferred to the run-alone queue (results/v2/B/raw/_run_alone.txt: night mode, one job, nothing else running)" \
           "No baseline is handicapped by sharing memory; its result comes from the run-alone queue."
    fi
  done <<< "$jobs"
  echo "$line" >> $W/governor.log
  if [ "$lvl" -lt 15 ] || [ "$pr" -ge 4 ]; then
    touch $HOLD
    newest=$(ps -Ao pid=,etime=,command= | awk '/agentqo\.baselines\.adapters/ && /--out/ {print $1, $2, $NF}' |
             while read -r p e o; do echo "$(secs "$e") $p $o"; done | sort -n | head -1)
    if [ -n "$newest" ]; then
      read -r e p o <<< "$newest"
      kill_job "$p" "$o" "memory-killed (pressure), rerun later"
      flog "${o#*raw_parts/} (pid $p), the most recently started batch job, at free=${lvl}% pressure=$pr; marked \"memory-killed (pressure), rerun later\" (rerun from scratch, same seed, by the next resume with skip-existing)" \
           "Memory critical; the job is rerun whole, never patched."
    else
      sp=$(pgrep -f 'scope_repro.py SCOPEOptimizer' | head -1)
      if [ -n "$sp" ]; then
        pg=$(ps -o pgid= -p "$sp" | tr -d ' ')   # the whole detached group (caffeinate wrapper and python)
        stop_pid "-$pg"; echo "$(now) KILLED process group $pg SCOPE seed-42 rerun (critical, no batch job left)" >> $W/governor.log
        flog "the SCOPE seed-42 reproduction rerun (pid $sp) at free=${lvl}% pressure=$pr with no batch job left; it restarts from scratch later" "Memory critical."
      fi
    fi
  elif [ "$lvl" -lt 30 ] || [ "$pr" -ge 2 ]; then
    touch $HOLD
  elif [ -f $HOLD ] && [ "$lvl" -gt 40 ] && [ "$pr" -eq 1 ]; then
    rm -f $HOLD; echo "$(now) hold released" >> $W/governor.log
  fi
  sleep 60
done

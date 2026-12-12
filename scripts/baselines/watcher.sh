#!/bin/bash
# watcher.sh  One status line every 10 minutes to third_party/.work/watch.log (read it with tail; never stream it).
cd "$(dirname "$0")/../.."
W=third_party/.work
while true; do
  run=$(ps -Ao command= | awk '/agentqo\.baselines\.adapters/ && /--out/ {sub(/.*raw_parts\//,"",$NF); sub(/\.part$/,"",$NF); print $NF}' | tr '\n' ' ')
  echo "$(date '+%F %T') mode=$(cat $W/mode 2>/dev/null) hold=$([ -f $W/governor_hold ] && echo on || echo off)" \
       "free=$(sysctl -n kern.memorystatus_level)% pressure=$(sysctl -n kern.memorystatus_vm_pressure_level)" \
       "swap=$(sysctl -n vm.swapusage | awk '{print $6}') ok=$(grep -c ',ok,' results/v2/B/raw/_jobs.csv)" \
       "scope=$(grep -o 'Iter [0-9]*' third_party/.repro/scope_SCOPEOptimizer.42.rerun.txt 2>/dev/null | tail -1)" \
       "running: ${run:-none}" >> $W/watch.log
  sleep 600
done

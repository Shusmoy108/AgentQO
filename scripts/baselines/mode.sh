#!/bin/bash
# mode.sh day|night|pause|stop|status   day = batch 2 jobs (default), night = 6, pause = start nothing new (running jobs
# finish), stop = kill the batch, SCOPE rerun, governor and watcher cleanly (SIGTERM to each process group, SIGKILL after
# 15 s; never SIGSTOP). The backup loop then makes its last backup and exits. PIDs: third_party/.work/pids ("name pid").
cd "$(dirname "$0")/../.."
W=third_party/.work
case ${1:-status} in
  day|night|pause) echo "$1" > $W/mode; echo "$(date '+%F %T') mode $1" >> $W/mode.log; echo "mode $1";;
  stop)
    echo stop > $W/mode; echo "$(date '+%F %T') mode stop" >> $W/mode.log
    pids=$(awk '$1!="backup"{print $2}' $W/pids)
    for p in $pids; do kill -TERM -- "-$p" 2>/dev/null; done; sleep 15
    for p in $pids; do kill -KILL -- "-$p" 2>/dev/null; done
    rm -f $W/governor_hold
    echo "stopped: $pids. Before resuming: back up, then quarantine third_party/.work/raw_parts/**/*.part (RUNNING.md).";;
  status)
    echo "mode $(cat $W/mode 2>/dev/null || echo day), hold $([ -f $W/governor_hold ] && echo on || echo off)"
    while read -r n p; do echo "$n $p $(kill -0 "$p" 2>/dev/null && echo alive || echo gone)"; done < $W/pids
    tail -1 $W/watch.log 2>/dev/null;;
  *) echo "usage: mode.sh day|night|pause|stop|status"; exit 2;;
esac

#!/bin/bash
# backup_loop.sh PID  While PID (the batch) runs, a verified backup (backup.sh) every 8 hours; one more after it ends.
cd "$(dirname "$0")"
pid=$1; n=0
while kill -0 "$pid" 2>/dev/null; do
  sleep 600; n=$((n + 1))
  if [ $n -ge 48 ]; then ./backup.sh || true; n=0; fi
done
./backup.sh || true
echo "$(date +%T) batch $pid ended; loop done"

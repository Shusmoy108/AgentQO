#!/bin/bash
# node_alone_end.sh  End of the complex_q15_7 alone phase (fairness log 134). Waits for the alone runner (tmux "alone") to
# end; every qnehvi complex_q15_7 seed without a filed output is rerun once, alone (second pass, AGENTQO_FINAL_ATTEMPT=1:
# a second memory kill files its completed budgets as "did not complete: needs more than 187 GB"); the first attempt's
# .part/.log/.killed move to quarantine/alone_kill_first/ (never deleted). Then the solo flag is removed, which restores
# the governor's normal rules. Launch with nohup:  nohup scripts/baselines/node_alone_end.sh >/dev/null 2>&1 &
cd "$(dirname "$0")/../.."
W=third_party/.work; L=$W/alone_end.log; Q=$W/quarantine/alone_kill_first
log() { echo "$(date '+%F %T') $*" >> $L; }
while tmux has -t alone 2>/dev/null; do sleep 60; done
log "alone pass ended"
need=0
for k in $(seq 0 19); do
  [ $k = 0 ] && d=$W/raw_parts/agentopt/qnehvi/complex_q15_7 || d=$W/raw_parts_secondary/agentopt/qnehvi/complex_q15_7
  [ -f $d/s$k.csv ] || [ -f $W/raw_parts_secondary/agentopt/qnehvi/complex_q15_7/s$k.csv ] && continue   # a capped s0 files to SECONDARY (fairness log 137)
  need=1; mkdir -p $Q
  for x in part log killed; do [ -f $d/s$k.$x ] && mv $d/s$k.$x $Q/s$k.$x; done
  log "qnehvi s$k has no output: first attempt moved to $Q; rerun once"
done
if [ $need = 1 ]; then
  while tmux ls -F '#S' 2>/dev/null | grep -vx gov | grep -q . || pgrep -f "agentqo[.]baselines[.]adapters" >/dev/null; do sleep 60; done
  tmux new -d -s alone2 'cd ~/AgentQO && source scripts/baselines/node_env.sh && AGENTQO_FINAL_ATTEMPT=1 third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --secondary --queue-only --families agentopt --only agentopt:qnehvi --settings complex_q15_7 --jobs 1 >> third_party/.work/run_baselines_alone2.log 2>&1'
  log "rerun pass started (tmux alone2)"; sleep 30
  while tmux has -t alone2 2>/dev/null; do sleep 60; done
  log "rerun pass ended"
fi
rm -f $W/solo_phase; log "solo flag removed: governor back to its normal rules"

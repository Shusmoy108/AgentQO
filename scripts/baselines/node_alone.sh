#!/bin/bash
# node_alone.sh  Start the complex_q15_7 qNEHVI jobs, one at a time, ONLY on an empty node (fairness log 84, 128).
# Waits until no runner session but the governor exists and no job process runs; then starts the runner (tmux "alone").
# Launch with nohup (not inside tmux: its own session would count as busy), and only after rule 107 for the
# cc_gittins_3d and 729-table qNEHVI pairs is applied (a rerun it flags must finish first):
#   nohup scripts/baselines/node_alone.sh >/dev/null 2>&1 &
cd "$(dirname "$0")/../.."
busy() {
  tmux ls -F '#S' 2>/dev/null | grep -vx gov | grep -q . && return 0
  pgrep -f "agentqo[.]baselines[.]adapters|baseline_record[.]py|scope_repro[.]py" >/dev/null
}
while busy; do sleep 60; done
echo "$(date '+%F %T') node empty: starting the alone phase" >> third_party/.work/alone_start.log
tmux new -d -s alone 'cd ~/AgentQO && source scripts/baselines/node_env.sh && third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --secondary --queue-only --families agentopt --only agentopt:qnehvi agentopt:qnehvi_3d agentopt:cost_aware_qnehvi --settings complex_q15_7 --jobs 1 >> third_party/.work/run_baselines_alone.log 2>&1'

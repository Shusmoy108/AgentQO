#!/bin/bash
# Every path backup.sh copies, one per line, existing ones only (used by the space guard and by backup_topup.sh).
cd /Users/shusmoychowdhury/AgentQO
for d in third_party/.work/raw_parts third_party/.work/run_baselines.log third_party/.repro results/v2/B \
  third_party/.work/quarantine third_party/.work/superseded third_party/.work/raw_parts_secondary third_party/.work/exploratory_cap4h \
  third_party/.work/node_logs third_party/.work/agentqo_peak third_party/.work/confirm_alone third_party/.work/node_only_closeout_20261219 \
  third_party/.repro_node results/search results/split_confirmation results/latsim results/v2/review results/v2/P6 results/v2/n1_n3 \
  results/v2/deploy results/v2/deploy2 results/v2/interaction results/v2/liu results/v2/liu2 results/v2/liu3 results/v2_dry_a13 results/v2_q4 results/v2_t20_logs results/v2_t20_zips \
  results/v2_t20b results/v2_t20b_logs results/v2_t20b_zips results/v2_t20c results/v2_t20c_logs results/v2_t20c_zips results/provenance.md; do
  [ -e $d ] && echo $d; done; exit 0

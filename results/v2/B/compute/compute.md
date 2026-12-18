# Compute and errors per method (registered batch; descriptive)

errors.csv and compute.md.
  - final status per job: last _jobs.csv row (PRIMARY) and last _jobs_secondary.csv row (SECONDARY)
  - host: last _jobs_host.csv row; jobs without one ran before host rows existed (their runner log says where)
  - CPU seconds: the runner logs' "cpu X" (Mac third_party/.work/run_baselines*.log, node node_logs/run_baselines*.log), last
    line per job, node_rerun*.log (the node reruns of Mac jobs) read last; jobs from the wall-clock era have none
  - peak memory: exact "# PEAK_RSS_GB" (VmHWM) lines in job logs where present; else the governor's 30-s RSS samples
    (node_logs/governor.log; integer GiB, lower bound; the governor logs a job only above 4 GiB, so an empty
    value means never above 4 GiB on the node, or a job that ran on the Mac)
  - errors: every superseded row (a status later replaced by a rerun) and every final status other than ok / time cap /
    skipped after seed 0 hit the cap


## Per method

| family | method | primary_jobs | ok | time_cap | skipped_after_cap | other | secondary_jobs | hosts | cpu_s_total | cpu_s_jobs_with_value | cpu_s_max | peak_gb_exact_max | peak_gb_exact_jobs | peak_gb_sampled_max | peak_gb_sampled_jobs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agentopt | ape_k | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 222124.7 | 340 | 3600.0 | 0.3 | 21 |  | 0 |
| agentopt | ape_k_3d | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 223092.2 | 340 | 3600.0 | 0.4 | 21 |  | 0 |
| agentopt | cc_gittins | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 15284.1 | 340 | 221.2 | 0.7 | 240 |  | 0 |
| agentopt | cc_gittins_3d | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 236504.8 | 340 | 3603.3 | 1.7 | 278 | 133.0 | 120 |
| agentopt | cohv_ucb | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 6043.2 | 340 | 98.9 | 0.4 | 11 |  | 0 |
| agentopt | copsi | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 4304.8 | 340 | 94.4 | 0.4 | 4 |  | 0 |
| agentopt | cost_aware_qnehvi | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 275066.6 | 340 | 3600.3 | 3.4 | 18 | 6.0 | 74 |
| agentopt | ege_sh | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 3719.5 | 340 | 57.3 | 0.4 | 7 |  | 0 |
| agentopt | ege_sh_3d | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 64585.1 | 340 | 1908.3 | 0.7 | 15 |  | 0 |
| agentopt | ege_sr | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 9142.1 | 340 | 179.0 | 0.4 | 11 |  | 0 |
| agentopt | ege_sr_3d | 340 | 320 | 1 | 19 | 0 | 20 | agentqo-test 340 | 166214.4 | 340 | 3600.0 | 0.6 | 6 |  | 0 |
| agentopt | qnehvi | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 275590.1 | 340 | 3603.4 | 146.2 | 18 | 145.0 | 120 |
| agentopt | qnehvi_3d | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 263066.7 | 340 | 3602.7 | 73.8 | 20 | 71.0 | 120 |
| agentopt | random_configurations | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 1191.9 | 340 | 6.4 | 0.4 | 31 |  | 0 |
| agentopt | random_configurations_3d | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 2492.1 | 340 | 41.6 | 0.5 | 89 |  | 0 |
| agentopt | random_questions | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 1241.5 | 340 | 6.1 | 0.3 | 44 |  | 0 |
| agentopt | random_questions_3d | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 2197.6 | 340 | 24.1 | 0.5 | 83 |  | 0 |
| llmselector | official_no_diagnoser | 17 | 17 | 0 | 0 | 0 | 0 | agentqo-test 17 | 2216.3 | 17 | 189.5 | 0.4 | 17 |  | 0 |
| malbo | botorch_qlogehvi | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 61757.8 | 340 | 402.2 |  | 0 |  | 0 |
| scope | AbacusOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 6728.1 | 1020 | 22.2 | 0.3 | 9 |  | 0 |
| scope | BayesianOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 27858.0 | 1020 | 62.4 | 0.6 | 23 |  | 0 |
| scope | ConfigOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 8771.8 | 1020 | 11.5 |  | 0 |  | 0 |
| scope | LLMSelectorOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 7736.7 | 1020 | 8.5 |  | 0 |  | 0 |
| scope | RandomSearcher | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 5561.8 | 1020 | 7.2 | 0.4 | 27 |  | 0 |
| scope | SCOPEOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 253191.1 | 1020 | 412.5 |  | 0 |  | 0 |
| scope | SCOPEOptimizer-- | 9 | 9 | 0 | 0 | 0 | 0 | (no host row) 9 | 0.0 | 0 |  |  | 0 |  | 0 |
| scope | SafeOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 5885.4 | 1020 | 7.4 | 0.4 | 12 |  | 0 |

## Superseded or non-final rows (results/v2/B/compute/errors.csv)

Each row: a job status later replaced by a rerun (cause in the fairness log at that time), grouped by status.

| status | final_status | rows |
|---|---|---|
| ok | ok | 3062 |
| skipped after seed 0 hit the cap | skipped after seed 0 hit the cap | 307 |
| exit 1 | ok | 15 |
| time cap | skipped after seed 0 hit the cap | 6 |
| cpu cap under background QoS, confirm alone | time cap | 6 |
| time cap | time cap | 3 |
| cpu cap under background QoS, confirm alone | ok | 2 |
| memory-killed (pressure), rerun later | ok | 1 |
| cpu cap under background QoS, confirm alone | skipped after seed 0 hit the cap | 1 |

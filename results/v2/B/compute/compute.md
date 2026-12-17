# Compute and errors per method (registered batch; descriptive)

errors.csv and compute.md.
  - final status per job: last _jobs.csv row (PRIMARY) and last _jobs_secondary.csv row (SECONDARY)
  - host: last _jobs_host.csv row; jobs without one ran before host rows existed (their runner log says where)
  - CPU seconds: the runner logs' "cpu X" (Mac third_party/.work/run_baselines*.log, node node_logs/run_baselines*.log), last
    line per job; jobs from the wall-clock era have none
  - peak memory: exact "# PEAK_RSS_GB" (VmHWM) lines in job logs where present; else the governor's 30-s RSS samples
    (node_logs/governor.log; integer GiB, lower bound; the governor logs a job only above 4 GiB, so an empty
    value means never above 4 GiB on the node, or a job that ran on the Mac)
  - errors: every superseded row (a status later replaced by a rerun) and every final status other than ok / time cap /
    skipped after seed 0 hit the cap


## Per method

| family | method | primary_jobs | ok | time_cap | skipped_after_cap | other | secondary_jobs | hosts | cpu_s_total | cpu_s_jobs_with_value | cpu_s_max | peak_gb_exact_max | peak_gb_exact_jobs | peak_gb_sampled_max | peak_gb_sampled_jobs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agentopt | ape_k | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 312; (no host row) 28 | 221554.2 | 312 | 3600.0 |  | 0 |  | 0 |
| agentopt | ape_k_3d | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 312; (no host row) 28 | 226033.0 | 313 | 3608.8 |  | 0 |  | 0 |
| agentopt | cc_gittins | 340 | 340 | 0 | 0 | 0 | 0 | (no host row) 340 | 0.0 | 0 |  |  | 0 |  | 0 |
| agentopt | cc_gittins_3d | 340 | 280 | 3 | 57 | 0 | 60 | (no host row) 280; agentqo-test 60 | 215885.0 | 60 | 3603.3 |  | 0 | 133.0 | 120 |
| agentopt | cohv_ucb | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 308; (no host row) 32 | 5870.3 | 310 | 127.0 |  | 0 |  | 0 |
| agentopt | copsi | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 308; (no host row) 32 | 4208.9 | 310 | 106.3 |  | 0 |  | 0 |
| agentopt | cost_aware_qnehvi | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 275066.6 | 340 | 3600.3 | 3.4 | 18 | 6.0 | 74 |
| agentopt | ege_sh | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 308; (no host row) 32 | 3585.4 | 310 | 63.3 |  | 0 |  | 0 |
| agentopt | ege_sh_3d | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 309; (no host row) 31 | 63852.1 | 310 | 1908.3 |  | 0 |  | 0 |
| agentopt | ege_sr | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 308; (no host row) 32 | 8912.4 | 310 | 185.0 |  | 0 |  | 0 |
| agentopt | ege_sr_3d | 340 | 320 | 1 | 19 | 0 | 20 | agentqo-test 310; (no host row) 30 | 161920.4 | 310 | 3600.0 |  | 0 |  | 0 |
| agentopt | qnehvi | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 275590.1 | 340 | 3603.4 | 146.2 | 18 | 145.0 | 120 |
| agentopt | qnehvi_3d | 340 | 280 | 3 | 57 | 0 | 60 | agentqo-test 340 | 263066.7 | 340 | 3602.7 | 73.8 | 20 | 71.0 | 120 |
| agentopt | random_configurations | 340 | 340 | 0 | 0 | 0 | 0 | (no host row) 340 | 0.0 | 0 |  |  | 0 |  | 0 |
| agentopt | random_configurations_3d | 340 | 340 | 0 | 0 | 0 | 0 | (no host row) 340 | 0.0 | 0 |  |  | 0 |  | 0 |
| agentopt | random_questions | 340 | 340 | 0 | 0 | 0 | 0 | (no host row) 340 | 0.0 | 0 |  |  | 0 |  | 0 |
| agentopt | random_questions_3d | 340 | 340 | 0 | 0 | 0 | 0 | (no host row) 340 | 0.0 | 0 |  |  | 0 |  | 0 |
| llmselector | official_no_diagnoser | 17 | 17 | 0 | 0 | 0 | 0 | (no host row) 17 | 0.0 | 0 |  |  | 0 |  | 0 |
| malbo | botorch_qlogehvi | 340 | 340 | 0 | 0 | 0 | 0 | agentqo-test 340 | 61757.8 | 340 | 402.2 |  | 0 |  | 0 |
| scope | AbacusOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 975; (no host row) 45 | 6455.0 | 975 | 22.2 |  | 0 |  | 0 |
| scope | BayesianOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 975; (no host row) 45 | 26761.3 | 975 | 62.4 |  | 0 |  | 0 |
| scope | ConfigOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 8771.8 | 1020 | 11.5 |  | 0 |  | 0 |
| scope | LLMSelectorOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 975; (no host row) 45 | 7392.5 | 975 | 8.4 |  | 0 |  | 0 |
| scope | RandomSearcher | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 975; (no host row) 45 | 5317.1 | 975 | 7.2 |  | 0 |  | 0 |
| scope | SCOPEOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 1020 | 253191.1 | 1020 | 412.5 |  | 0 |  | 0 |
| scope | SCOPEOptimizer-- | 9 | 9 | 0 | 0 | 0 | 0 | (no host row) 9 | 0.0 | 0 |  |  | 0 |  | 0 |
| scope | SafeOptimizer | 1020 | 1020 | 0 | 0 | 0 | 0 | agentqo-test 975; (no host row) 45 | 5634.5 | 975 | 7.4 |  | 0 |  | 0 |

## Superseded or non-final rows (results/v2/B/compute/errors.csv)

Each row: a job status later replaced by a rerun (cause in the fairness log at that time), grouped by status.

| status | final_status | rows |
|---|---|---|
| ok | ok | 595 |
| skipped after seed 0 hit the cap | skipped after seed 0 hit the cap | 307 |
| exit 1 | ok | 15 |
| cpu cap under background QoS, confirm alone | time cap | 6 |
| time cap | skipped after seed 0 hit the cap | 6 |
| time cap | time cap | 3 |
| cpu cap under background QoS, confirm alone | ok | 2 |
| cpu cap under background QoS, confirm alone | skipped after seed 0 hit the cap | 1 |
| memory-killed (pressure), rerun later | ok | 1 |

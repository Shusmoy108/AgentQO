# Registered rows produced on the Mac, and the node-rerun plan (fairness log 146-148)


    python scripts/baselines/node_rerun_plan.py      # writes results/v2/B/node_rerun/plan.csv and count.md

A Mac-run job: its final _jobs.csv row has no node host row (_jobs_host.csv, host agentqo-test). Mac CPU seconds: the Mac
runner log's "cpu X" for that job, else its wall seconds from _jobs.csv (>= CPU; the wall-clock era logged no CPU).
Tier (entry 147): short (< 600 s) up to 48 at a time; long (>= 600 s) at most 8. Phase (entry 147): a = entry 144's
sample, b = other jobs on the three large tables, d = everything else (c = AgentQO, counted separately).
Node time estimate: Mac seconds x node/Mac speed ratio, measured on the jobs of entry 88's sample run on both machines.


Mac-run batch jobs (final status, no node host row): 2467 of 13286; statuses: ok 2467

Node/Mac CPU ratio (median over 30 jobs of entry 88's sample): 1.72


## Per method

family,method,mac_jobs,ok,mac_s_total,cpu_logged,long_jobs
agentopt,ape_k,28,28,339.5,0,0
agentopt,ape_k_3d,28,28,395.8,0,0
agentopt,cc_gittins,340,340,9310.0,0,0
agentopt,cc_gittins_3d,280,280,12063.1,0,0
agentopt,cohv_ucb,32,32,420.2,2,0
agentopt,copsi,32,32,287.8,2,0
agentopt,ege_sh,32,32,225.6,2,0
agentopt,ege_sh_3d,31,31,2507.9,1,1
agentopt,ege_sr,32,32,508.2,2,0
agentopt,ege_sr_3d,30,30,3620.6,0,2
agentopt,random_configurations,340,340,855.5,0,0
agentopt,random_configurations_3d,340,340,1630.4,0,0
agentopt,random_questions,340,340,820.2,0,0
agentopt,random_questions_3d,340,340,1446.3,0,0
llmselector,official_no_diagnoser,17,17,1504.9,0,0
scope,AbacusOptimizer,45,45,217.6,0,0
scope,BayesianOptimizer,45,45,611.2,0,0
scope,LLMSelectorOptimizer,45,45,267.4,0,0
scope,RandomSearcher,45,45,202.2,0,0
scope,SafeOptimizer,45,45,224.7,0,0


## Per phase and tier

phase,tier,jobs,mac_s,node_h_est
a,long,3,4708.7,0.28
a,short,311,6892.5,0.07
b,short,222,6342.7,0.06
d,short,1931,19515.2,0.19


## Jobs that may reach the 1-hour cap on the node (Mac s x ratio > 3000)

family,method,setting,job,mac_s


AgentQO (run_ours.py, Mac): 340 (setting, seed) rows; 60 on the three large tables are already node rows (entry 138), so 280 remain, plus the fixed references run_ours.py writes alongside (ref_random_search per (setting, seed, budget); ref_structural, ref_all_small, ref_all_large per setting).

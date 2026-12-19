# Registered analysis: end-to-end deployment cost (prereg-deploy-v1)

Question. A deployer must serve a workflow that meets an accuracy floor and a p95 latency ceiling, at the lowest GPU cost. Does choosing plan and placement with AgentQO give cheaper deployments that meet the requirement than using a baseline's chosen plans and then choosing the best placement for them?

Data. The 6 settings with every plan measured on separate and shared GPUs at K=16: hotpot_iso_q15_7, hotpot_q15_7, math_granite, math_phi, math_q15_7, math_q3_14. No new measurements. All inputs are registered run outputs at commit [94ea152c6 (baselines-icml; the batch outputs were made with batch code commit 204b3427c, which was 5ad0ffccf before the history rewrite of fairness log 175). Files: results/v2/B/tables/<setting>.parquet (true accuracy, eval split; new split for S3); results/latsim/X1_coverage.csv and the X1 / X1_vmB placement_summary.csv files it lists (measured p95 and throughput at K=16); results/v2/B/raw/{agentqo, agentopt_cc_gittins, agentopt_cc_gittins_3d, malbo_botorch_qlogehvi, scope_SCOPEOptimizer, llmselector_official_no_diagnoser, agentopt_ape_k_3d, agentopt_random_questions}/<setting>.csv (reported plans; AgentQO's est); results/latsim/params.json (frozen latsim, identical to tag latsim-frozen-20261117T133315Z) and results/latsim/predictions.csv; results/split_confirmation/raw/runs.csv (S4)].

Truth. True accuracy of a plan = its accuracy on all evaluation problems (the exhaustive table). True p95 and true throughput = measured values at K=16 for that (plan, placement). True GPU cost = GPUs needed x (1 / throughput) x $2 per GPU-hour, with GPUs needed = number of distinct models the plan uses on separate GPUs (1 or 2) and 1 when shared (cost_model.py, gpus="needed").

Requirement grid (96 cells). For each setting, accuracy floor = true accuracy of all-large minus d, with d in {1.34, 3, 5, 10} points. Latency ceiling = c x true p95 of all-large on separate GPUs, with c in {1.0, 1.25, 1.5, 2.0}. That gives 16 cells per setting. A cell where no (plan, placement) pair truly meets both limits is excluded; the number excluded is reported.

Oracle. For each cell, the cheapest true GPU cost over all (plan, placement) pairs that truly meet both limits.

Estimates (amended before tagging, PI 2026-12-19, option B). Baselines: the registered outputs record which plans each baseline reported but not which (plan, problem) evaluations it requested (fairness entry 186). Each baseline therefore chooses among its reported plans using their TRUE accuracy on all evaluation problems. This gives every baseline perfect accuracy information, more than it had, and favors the baselines. AgentQO uses its own stored estimate (the est column) for its reported plans. MALBO is treated like the other baselines. Only plans the method reports at that budget can be deployed (front; for SCOPE and LLMSelector every plan recommended so far).

How each method deploys, per (setting, seed, budget, cell).
- Baselines (generous). Candidates = reported plans whose estimate meets the floor. For each candidate, choose the placement with the lowest TRUE GPU cost among those whose TRUE p95 meets the ceiling. Deploy the cheapest candidate by TRUE cost. Baselines therefore get perfect latency and cost information for free.
- AgentQO. Candidates = reported plans whose estimate meets the floor. For each candidate, choose the placement with the lowest PREDICTED GPU cost (latsim throughput) among those whose PREDICTED p95 (latsim, frozen) meets the ceiling. Deploy the cheapest candidate by PREDICTED cost. AgentQO uses only its own predictions. latsim stores only predicted p50 and p95. Its predicted mean end-to-end latency is computed from the frozen model without refitting, and predicted throughput = K / predicted mean (Little's law for a closed loop of K problems). Its error against measured throughput is reported (S6).
- Fallback (all methods). If no candidate qualifies, deploy all-large, with its placement chosen by the method's own rule above. The fallback rate is reported. Empty SCOPE recommendations (120 of 720 rows at 5% and 10%) fall back to all-large under this rule; the number of SCOPE deployments that are fallbacks is reported.

Outcomes. feasible = the deployed (plan, placement) truly meets the floor and the ceiling. cost = its true GPU cost. Also reported: cost / oracle cost, and the fallback rate.

Comparators. AgentQO (frozen config, default pick) against: CC-Gittins (2 objectives), CC-Gittins (3 objectives), MALBO, SCOPE at each epsilon in {0.01, 0.02, 0.05} with its best epsilon per setting chosen after the fact (favors SCOPE), LLMSelector, APE-k (3 objectives) and random questions. [No comparator is excluded. Fairness entry 186: the (plan, problem) evaluations are not recorded for any baseline, so the amended Estimates rule above applies to all of them.] The best baseline per cell, chosen after the fact, is reported but not tested.

Primary budget 10%. Budget 5% is secondary.

Registered tests, per comparator B, at 10%. Clusters = (setting, seed); 95% intervals from 10,000 cluster-bootstrap resamples.
- D1 (cost). Over (setting, seed, cell) where both deployments are feasible: the mean of log(cost_AgentQO / cost_B) is below 0, with the upper end of its interval below 0.
- D2 (feasibility). Feasible rate of AgentQO minus that of B: the lower end of its interval is at least -5 points.
- DEP holds against B if D1 and D2 both hold. Every comparator's verdict is reported, pass or fail. No overall claim is made unless DEP holds against every comparator.

Also reported, not tested.
(S1) Equal information: AgentQO also chooses among its reported plans by true accuracy, with true placement and true cost, exactly like the baselines. This compares only the plan sets the methods report. Reported with the same D1, D2 and DEP statistics, not as a registered test.
(S2) Naive placement for baselines: always separate GPUs, and always shared.
(S3) Accuracy truth on new problems, for the 5 settings that have them.
(S4) AgentQO's safe mode (split confirmation) as the AgentQO pick.
(S5) The share of cells where both methods deploy the same (plan, placement), and the share where both deploy all-large.
(S6) latsim throughput error against measured throughput, per setting and placement.
Per-cell tables by d and c.

Home advantage, stated. latsim was frozen before these 938 (plan, placement) pairs were measured. The 6 settings are part of the tables AgentQO's tie threshold came from.

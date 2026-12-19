# Deployment-cost analysis (prereg-deploy-v1): Step 1 input checks, 2026-12-19. STOPPED before tagging.

Counts and schemas only, read on the node (agentqo-test, commit 887961fc2 checkout); no feasibility, cost or comparison
number was computed. Nothing tagged.

(a) X1 at K=16 (the summaries W1 used, results/latsim/X1_coverage.csv): every plan has measured p95 and measured throughput
on both placements, 2 repeats each, no missing values.
| setting | plans | both placements | (plan, placement) cells |
|---|---|---|---|
| hotpot_iso_q15_7 | 32 | 32 | 64 |
| hotpot_q15_7 | 32 | 32 | 64 |
| math_granite | 64 | 64 | 128 |
| math_phi | 64 | 64 | 128 |
| math_q15_7 | 64 | 64 | 128 |
| math_q3_14 | 64 | 64 | 128 |

(b) Registered outputs (results/v2/B/raw/<method>/<setting>.csv), 6 settings, budgets 5% and 10%, seeds 0-19.
| comparator | (i) reported plans | (ii) the (plan, problem) evaluations it requested |
|---|---|---|
| AgentQO (frozen, default) | yes, 120 rows per budget | not stored as a list; its own estimate per reported plan IS stored (column est = mean correctness over the cells it evaluated for that plan, agentqo_method.py observed()), which is the registered estimate |
| CC-Gittins 2 obj. | yes, 120 per budget | MISSING: only the evaluation count and USD |
| CC-Gittins 3 obj. | yes, 120 per budget | MISSING |
| MALBO | yes, 120 per budget | not stored, but its adapter evaluates every requested plan on all eval problems, so its estimate equals the plan's full-eval accuracy (an interpretation, for the PI) |
| SCOPE (eps 0.01/0.02/0.05) | yes, 120 per budget and eps; 120 of the 720 rows are empty (nothing recommended yet) | MISSING |
| LLMSelector (official, no diagnoser) | yes, 120 per budget | MISSING |
| APE-k 3 obj. | yes, 120 per budget | MISSING |
| random questions | yes, 120 per budget | MISSING |
The adapters track the evaluated cells in memory (agentopt event logs, scope `seen`, llmselector `seen`) but write only the
counts; no per-run trace exists on the node.

(c) latsim (frozen): results/latsim/predictions.csv gives pred_p50 and pred_p95 per (setting, plan, placement, K); no
throughput and no mean latency. The frozen simulator (agentqo/latsim/sim.py, predict.py) returns per-problem end-to-end
latencies for K problems in flight, so a predicted mean, and throughput = K / mean (Little's law), can be computed with the
frozen parameters (no refit); not done yet, since it is a new latsim output.

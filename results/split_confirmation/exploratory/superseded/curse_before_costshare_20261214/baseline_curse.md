# Baselines' winner's curse (EXPLORATORY; fairness log 72)

10% budget, seeds 0-19, the 9 settings with new-problem data. Every row's pick is scored on the same new run per setting. Own target: AQ arms, Pareto methods and LLMSelector fail when the pick's new accuracy is more than tau (1.34 points) below all-large's; SCOPE when it is below (1 - eps) x all-large's new accuracy. Common definition: more than tau below all-large, for every method.

## (a) New-problem failure

| method | rule | eps | runs | no pick | pick not all-large | all-large measured | failure, own target | failure, common definition |
|---|---|---|---|---|---|---|---|---|
| agentopt:cc_gittins | primary |  | 180 | 0 | 85.6% | 100.0% | 53.3% | 53.3% |
| agentopt:cc_gittins | secondary |  | 180 | 0 | 90.0% | 100.0% | 82.8% | 82.8% |
| agentopt:cc_gittins_3d | primary |  | 140 | 0 | 93.6% | 100.0% | 73.6% | 73.6% |
| agentopt:cc_gittins_3d | secondary |  | 140 | 0 | 87.1% | 100.0% | 80.7% | 80.7% |
| llmselector:official_no_diagnoser | own |  | 180 | 0 | 96.7% | 8.9% | 62.8% | 62.8% |
| malbo:botorch_qlogehvi | primary |  | 180 | 0 | 61.7% | 10.6% | 21.7% | 21.7% |
| malbo:botorch_qlogehvi | secondary |  | 180 | 0 | 4.4% | 10.6% | 1.7% | 1.7% |
| scope:SCOPEOptimizer | own | 0.01 | 180 | 0 | 69.4% | 100.0% | 22.8% | 22.8% |
| scope:SCOPEOptimizer | own | 0.02 | 180 | 0 | 68.3% | 100.0% | 28.9% | 31.1% |
| scope:SCOPEOptimizer | own | 0.05 | 180 | 0 | 77.8% | 100.0% | 12.8% | 36.1% |
| AQ-full | registered |  | 180 | 0 | 62.8% | - | 36.7% | 36.7% |
| AQ-split | registered |  | 180 | 0 | 46.1% | - | 16.1% | 16.1% |

## (b) Within-run optimism of the pick (eval run only)

d(M) - d(U): the pick's paired difference to all-large on the eval problems the method measured for the pick (M) minus the same on the other eval problems (U); picks other than all-large only. Cluster bootstrap over (setting, seed), 10,000 resamples, default_rng(0). All-large's accuracy on M and U shows whether the method's chosen problems differ in difficulty.

| method | rule | eps | picks | d(M) - d(U) [95% CI] | mean \|M\| | mean \|U\| | all-large acc on M | on U |
|---|---|---|---|---|---|---|---|---|
| agentopt:cc_gittins | primary |  | 137 | +5.02 [+3.67, +6.35] | 58 | 258 | 0.766 | 0.732 |
| agentopt:cc_gittins | secondary |  | 103 | +5.71 [+4.25, +7.23] | 68 | 236 | 0.757 | 0.745 |
| agentopt:cc_gittins_3d | primary |  | 124 | +5.53 [+3.99, +7.08] | 43 | 313 | 0.754 | 0.692 |
| agentopt:cc_gittins_3d | secondary |  | 66 | +0.99 [-1.02, +3.04] | 111 | 226 | 0.726 | 0.707 |

Skipped for (b), pick measured on every eval problem: llmselector:official_no_diagnoser (own), malbo:botorch_qlogehvi (primary), malbo:botorch_qlogehvi (secondary), scope:SCOPEOptimizer (own), scope:SCOPEOptimizer (own), scope:SCOPEOptimizer (own).

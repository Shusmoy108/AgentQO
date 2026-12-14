# Baselines' winner's curse (EXPLORATORY; fairness log 72)

10% budget, seeds 0-19, the 9 settings with new-problem data. Every row's pick is scored on the same new run per setting. Own target: AQ arms, Pareto methods and LLMSelector fail when the pick's new accuracy is more than tau (1.34 points) below all-large's; SCOPE when it is below (1 - eps) x all-large's new accuracy. Common definition: more than tau below all-large, for every method.

## (a) New-problem failure

Post hoc (fairness log 131; added after these results were seen): extra-cost share = (pick's eval cost - all-small's) / (all-large's - all-small's), mean over runs with a pick, cluster-bootstrap 95% CI over (setting, seed) as in (b); new-problem accuracy loss = all-large's new accuracy minus the pick's, in points, mean.

| method | rule | eps | runs | no pick | pick not all-large | all-large measured | failure, own target | failure, common definition | extra-cost share [95% CI] (post hoc) | new-problem acc loss vs all-large, points (post hoc) | failure, own target, 95% CI (post hoc) | failure, common, 95% CI (post hoc) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agentopt:cc_gittins | primary |  | 180 | 0 | 85.6% | 100.0% | 53.3% | 53.3% | 0.524 [0.489, 0.560] | +3.84 | 53.3% [46.1%, 60.6%] | 53.3% [46.1%, 60.6%] |
| agentopt:cc_gittins | secondary |  | 180 | 0 | 90.0% | 100.0% | 82.8% | 82.8% | 0.282 [0.240, 0.327] | +15.58 | 82.8% [76.7%, 87.8%] | 82.8% [76.7%, 87.8%] |
| agentopt:cc_gittins_3d | primary |  | 140 | 0 | 93.6% | 100.0% | 73.6% | 73.6% | 0.464 [0.433, 0.496] | +6.76 | 73.6% [66.4%, 80.7%] | 73.6% [66.4%, 80.7%] |
| agentopt:cc_gittins_3d | secondary |  | 140 | 0 | 87.1% | 100.0% | 80.7% | 80.7% | 0.273 [0.221, 0.327] | +15.05 | 80.7% [73.6%, 87.1%] | 80.7% [73.6%, 87.1%] |
| llmselector:official_no_diagnoser | own |  | 180 | 0 | 96.7% | 8.9% | 62.8% | 62.8% | 0.695 [0.645, 0.747] | +5.58 | 62.8% [55.6%, 70.0%] | 62.8% [55.6%, 70.0%] |
| malbo:botorch_qlogehvi | primary |  | 180 | 0 | 61.7% | 10.6% | 21.7% | 21.7% | 0.759 [0.722, 0.795] | +0.30 | 21.7% [15.6%, 27.8%] | 21.7% [15.6%, 27.8%] |
| malbo:botorch_qlogehvi | secondary |  | 180 | 0 | 4.4% | 10.6% | 1.7% | 1.7% | 0.987 [0.976, 0.995] | +0.14 | 1.7% [0.0%, 3.9%] | 1.7% [0.0%, 3.9%] |
| scope:SCOPEOptimizer | own | 0.01 | 180 | 0 | 69.4% | 100.0% | 22.8% | 22.8% | 0.776 [0.744, 0.807] | +0.25 | 22.8% [16.7%, 28.9%] | 22.8% [16.7%, 28.9%] |
| scope:SCOPEOptimizer | own | 0.02 | 180 | 0 | 68.3% | 100.0% | 28.9% | 31.1% | 0.749 [0.715, 0.781] | +0.45 | 28.9% [22.2%, 35.6%] | 31.1% [24.4%, 38.3%] |
| scope:SCOPEOptimizer | own | 0.05 | 180 | 0 | 77.8% | 100.0% | 12.8% | 36.1% | 0.655 [0.618, 0.690] | +1.14 | 12.8% [8.3%, 17.8%] | 36.1% [28.9%, 43.3%] |
| AQ-full | registered |  | 180 | 0 | 62.8% | - | 36.7% | 36.7% | 0.618 [0.573, 0.664] | +1.41 | 36.7% [30.0%, 43.9%] | 36.7% [30.0%, 43.9%] |
| AQ-split | registered |  | 180 | 0 | 46.1% | - | 16.1% | 16.1% | 0.743 [0.697, 0.787] | +0.21 | 16.1% [11.1%, 21.7%] | 16.1% [11.1%, 21.7%] |

## (a2) Paired: AQ-split minus comparator (POST HOC, fairness log 132)

Per (setting, seed) run, AQ-split's value minus the comparator's on the same run; mean and paired cluster-bootstrap 95% CI over (setting, seed), 10,000 resamples, default_rng(0). Failure in percentage points; negative = AQ-split fails less or is cheaper.

| comparator | paired runs | failure, common: diff [95% CI] | failure, own target: diff [95% CI] | extra-cost share: diff [95% CI] |
|---|---|---|---|---|
| MALBO primary | 180 | -5.56 [-11.67, +0.56] | -5.56 [-11.67, +0.56] | -0.017 [-0.051, +0.016] |
| SCOPE eps 0.01 | 180 | -6.67 [-13.33, +0.00] | -6.67 [-13.33, +0.00] | -0.033 [-0.066, -0.002] |
| SCOPE eps 0.02 | 180 | -15.00 [-22.22, -7.78] | -12.78 [-20.00, -5.56] | -0.006 [-0.040, +0.025] |
| AQ-full | 180 | -20.56 [-27.22, -14.44] | -20.56 [-27.22, -14.44] | +0.124 [+0.085, +0.165] |

## (b) Within-run optimism of the pick (eval run only)

d(M) - d(U): the pick's paired difference to all-large on the eval problems the method measured for the pick (M) minus the same on the other eval problems (U); picks other than all-large only. Cluster bootstrap over (setting, seed), 10,000 resamples, default_rng(0). All-large's accuracy on M and U shows whether the method's chosen problems differ in difficulty.

| method | rule | eps | picks | d(M) - d(U) [95% CI] | mean \|M\| | mean \|U\| | all-large acc on M | on U |
|---|---|---|---|---|---|---|---|---|
| agentopt:cc_gittins | primary |  | 137 | +5.02 [+3.67, +6.35] | 58 | 258 | 0.766 | 0.732 |
| agentopt:cc_gittins | secondary |  | 103 | +5.71 [+4.25, +7.23] | 68 | 236 | 0.757 | 0.745 |
| agentopt:cc_gittins_3d | primary |  | 124 | +5.53 [+3.99, +7.08] | 43 | 313 | 0.754 | 0.692 |
| agentopt:cc_gittins_3d | secondary |  | 66 | +0.99 [-1.02, +3.04] | 111 | 226 | 0.726 | 0.707 |

Skipped for (b), pick measured on every eval problem: llmselector:official_no_diagnoser (own), malbo:botorch_qlogehvi (primary), malbo:botorch_qlogehvi (secondary), scope:SCOPEOptimizer (own), scope:SCOPEOptimizer (own), scope:SCOPEOptimizer (own).

# E4: non-inferiority of cheap plans

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c039b20d6bb54ced702a750677feca747db2a60d tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

**Primary (margin 3 points): 2 of 9 settings pass** the non-inferiority test on new problems.

| margin_points | settings | passes | median_extra_cost_share |
|---|---|---|---|
| 2.000 | 9 | 2 | 0.407 |
| 3.000 | 9 | 2 | 0.397 |
| 5.000 | 9 | 4 | 0.379 |

Source: `results/v2/liu/E4/verdicts.csv`

## 9 settings with new problems, margin 3 points (primary)

| setting | best_uniform | chosen | nA | nB | upgraded | extra_cost_share | diff_A_points | diff_B_points | lower_bound_points | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| math_q15_7 | all_large | only_verifier | 400 | 719 | 1.000 | 0.387 | -3.000 | -2.225 | -4.590 | False |
| hotpot_q15_7 | all_large | aggregator+verifier | 400 | 600 | 2.000 | 0.407 | 0.000 | -1.167 | -3.833 | False |
| hotpot_iso_q15_7 | all_large |  | 400 | 600 |  |  |  |  |  | False |
| math_tiers | all_xl | aggregator=large+verifier=xl | 200 | 200 | 2.000 | 0.787 | 0.500 | -0.500 | -4.000 | False |
| complex_q15_7 | all_large | only_verifier | 200 | 200 | 1.000 | 0.269 | 6.000 | 4.000 | -0.500 | True |
| math_granite | all_large | planner+step_1+verifier | 400 | 719 | 3.000 | 0.598 | -2.500 | -4.590 | -7.510 | False |
| math_phi | all_large | only_verifier | 400 | 719 | 1.000 | 0.274 | -0.500 | 1.113 | 0.000 | True |
| math500_q15_7 | all_large | only_verifier | 300 | 200 | 1.000 | 0.347 | -0.333 | -10.000 | -14.500 | False |
| code_c15_7 | all_large | planner+coder+fixer | 178 | 200 | 3.000 | 0.527 | -1.685 | -5.000 | -8.500 | False |

Source: `results/v2/liu/E4/tests.csv`

## 9 settings with new problems, margin 2 points

| setting | best_uniform | chosen | nA | nB | upgraded | extra_cost_share | diff_A_points | diff_B_points | lower_bound_points | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| math_q15_7 | all_large | step_2+verifier | 400 | 719 | 2.000 | 0.518 | 0.250 | -2.364 | -4.729 | False |
| hotpot_q15_7 | all_large | aggregator+verifier | 400 | 600 | 2.000 | 0.407 | 0.000 | -1.167 | -3.833 | False |
| hotpot_iso_q15_7 | all_large |  | 400 | 600 |  |  |  |  |  | False |
| math_tiers | all_xl | aggregator=large+verifier=xl | 200 | 200 | 2.000 | 0.787 | 0.500 | -0.500 | -4.000 | False |
| complex_q15_7 | all_large | only_verifier | 200 | 200 | 1.000 | 0.269 | 6.000 | 4.000 | -0.500 | True |
| math_granite | all_large |  | 400 | 719 |  |  |  |  |  | False |
| math_phi | all_large | only_verifier | 400 | 719 | 1.000 | 0.274 | -0.500 | 1.113 | 0.000 | True |
| math500_q15_7 | all_large | only_verifier | 300 | 200 | 1.000 | 0.347 | -0.333 | -10.000 | -14.500 | False |
| code_c15_7 | all_large | planner+coder+fixer | 178 | 200 | 3.000 | 0.527 | -1.685 | -5.000 | -8.500 | False |

Source: `results/v2/liu/E4/tests.csv`

## 9 settings with new problems, margin 5 points

| setting | best_uniform | chosen | nA | nB | upgraded | extra_cost_share | diff_A_points | diff_B_points | lower_bound_points | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| math_q15_7 | all_large | only_verifier | 400 | 719 | 1.000 | 0.387 | -3.000 | -2.225 | -4.590 | True |
| hotpot_q15_7 | all_large | aggregator+verifier | 400 | 600 | 2.000 | 0.407 | 0.000 | -1.167 | -3.833 | True |
| hotpot_iso_q15_7 | all_large |  | 400 | 600 |  |  |  |  |  | False |
| math_tiers | all_xl | step_2=large+verifier=large | 200 | 200 | 2.000 | 0.513 | -5.000 | -4.500 | -9.000 | False |
| complex_q15_7 | all_large | only_verifier | 200 | 200 | 1.000 | 0.269 | 6.000 | 4.000 | -0.500 | True |
| math_granite | all_large | step_1+aggregator+verifier | 400 | 719 | 3.000 | 0.464 | -4.750 | -5.981 | -8.762 | False |
| math_phi | all_large | only_verifier | 400 | 719 | 1.000 | 0.274 | -0.500 | 1.113 | 0.000 | True |
| math500_q15_7 | all_large | only_verifier | 300 | 200 | 1.000 | 0.347 | -0.333 | -10.000 | -14.500 | False |
| code_c15_7 | all_large | planner+fixer | 178 | 200 | 2.000 | 0.372 | -4.494 | -6.000 | -9.500 | False |

Source: `results/v2/liu/E4/tests.csv`

## The other 8 settings: share of 20 half splits that pass

| margin_points | setting | splits | share_pass | no_plan | most_chosen | extra_cost_share | diff_B_points |
|---|---|---|---|---|---|---|---|
| 2.000 | hotpot_granite | 20 | 0.000 | 1 | hop_2+aggregator | 0.385 | -3.184 |
| 2.000 | hotpot_iso_granite | 20 | 0.000 | 13 |  | 0.393 | -8.214 |
| 2.000 | hotpot_phi | 20 | 0.100 | 0 | only_verifier | 0.170 | 0.625 |
| 2.000 | hotpot_q7_32 | 20 | 0.800 | 0 | only_aggregator | 0.189 | 4.400 |
| 2.000 | math500_q7_32 | 20 | 0.000 | 4 |  | 0.486 | -7.833 |
| 2.000 | math_q3_14 | 20 | 0.000 | 0 | only_verifier | 0.283 | -1.525 |
| 2.000 | math_q7_32 | 20 | 0.150 | 0 | only_verifier | 0.240 | -1.275 |
| 2.000 | x3_cross_family | 20 | 0.100 | 0 | step_1=large | 0.242 | -2.650 |
| 3.000 | hotpot_granite | 20 | 0.150 | 0 | hop_2+aggregator | 0.384 | -3.875 |
| 3.000 | hotpot_iso_granite | 20 | 0.000 | 8 |  | 0.388 | -7.250 |
| 3.000 | hotpot_phi | 20 | 0.100 | 0 | only_verifier | 0.170 | 0.625 |
| 3.000 | hotpot_q7_32 | 20 | 0.850 | 0 | only_aggregator | 0.189 | 4.400 |
| 3.000 | math500_q7_32 | 20 | 0.000 | 4 |  | 0.454 | -7.583 |
| 3.000 | math_q3_14 | 20 | 0.050 | 0 | only_verifier | 0.281 | -1.075 |
| 3.000 | math_q7_32 | 20 | 0.100 | 0 | only_verifier | 0.240 | -1.450 |
| 3.000 | x3_cross_family | 20 | 0.050 | 0 | step_1=large | 0.114 | -2.900 |
| 5.000 | hotpot_granite | 20 | 0.150 | 0 | only_aggregator | 0.199 | -5.700 |
| 5.000 | hotpot_iso_granite | 20 | 0.000 | 1 | aggregator+verifier | 0.328 | -7.237 |
| 5.000 | hotpot_phi | 20 | 0.450 | 0 | only_verifier | 0.170 | 0.125 |
| 5.000 | hotpot_q7_32 | 20 | 1.000 | 0 | only_aggregator | 0.189 | 4.400 |
| 5.000 | math500_q7_32 | 20 | 0.050 | 0 | only_aggregator | 0.251 | -8.767 |
| 5.000 | math_q3_14 | 20 | 0.450 | 0 | only_verifier | 0.279 | -0.675 |
| 5.000 | math_q7_32 | 20 | 0.650 | 0 | only_verifier | 0.239 | -2.100 |
| 5.000 | x3_cross_family | 20 | 0.050 | 0 | step_1=large | 0.112 | -2.750 |

Source: `results/v2/liu/E4/half_splits.csv`

## Caveats

- New problems were run separately from the evaluation problems; both plans of a pair come from the same new run.
- Half splits of one setting overlap, so their share is descriptive.

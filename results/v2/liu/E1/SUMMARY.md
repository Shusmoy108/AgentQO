# E1: latsim with budget-available inputs

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=ff7975d5e70392fabeeab66188544dbac41b095b tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

## Registered verdicts

- **L1 HOLDS**: latsim-B minus analytic-B, share within 10% on the 908 primary pairs: +7.6 points, 95% bootstrap interval [+3.6, +11.7] (rule: lower end above 0).
- **L2 HOLDS**: latsim-B's front is strictly higher on measured p95 than Atlas's (p99) in 11 of 14 groups and than summed latencies' in 12 of 14 (rule: at least 70% against both).

## Table 3 on 908 X1 pairs not timed in P5, K = 16 (primary)

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 908 | 0.706 | 0.926 | 0.079 | 0.047 | 0.033 |
| latsim-B | 908 | 0.476 | 0.782 | 0.134 | 0.100 | 0.089 |
| latsim-S (strict) | 908 | 0.583 | 0.826 | 0.116 | 0.078 | 0.048 |
| latsim (revised, plan's own tokens) | 908 | 0.783 | 0.979 | 0.064 | 0.025 | 0.019 |
| analytic | 908 | 0.441 | 0.743 | 0.141 | 0.092 | 0.086 |
| analytic-B | 908 | 0.400 | 0.716 | 0.153 | 0.100 | 0.094 |
| Atlas (p99, HB2) | 908 | 0.182 | 0.360 | 0.486 | 0.320 | 0.106 |
| Atlas (p95) | 908 | 0.064 | 0.182 | 0.363 | 0.010 | -0.098 |
| summed latencies (Table 3) | 908 | 0.013 | 0.035 | 0.564 | -0.564 | -0.650 |
| summed latencies, critical path (HB2) | 908 | 0.018 | 0.044 | 0.546 | -0.545 | -0.615 |

Source: `results/v2/liu/E1/table3.csv`

## Table 3 on all 938 X1 pairs, K = 16

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 938 | 0.708 | 0.925 | 0.079 | 0.046 | 0.033 |
| latsim-B | 938 | 0.483 | 0.787 | 0.132 | 0.099 | 0.087 |
| latsim-S (strict) | 938 | 0.582 | 0.825 | 0.116 | 0.077 | 0.047 |
| latsim (revised, plan's own tokens) | 938 | 0.783 | 0.979 | 0.063 | 0.024 | 0.018 |
| analytic | 938 | 0.450 | 0.751 | 0.138 | 0.088 | 0.082 |
| analytic-B | 938 | 0.410 | 0.724 | 0.150 | 0.097 | 0.090 |
| Atlas (p99, HB2) | 938 | 0.176 | 0.351 | 0.497 | 0.334 | 0.135 |
| Atlas (p95) | 938 | 0.062 | 0.176 | 0.365 | 0.019 | -0.072 |
| summed latencies (Table 3) | 938 | 0.013 | 0.034 | 0.560 | -0.560 | -0.647 |
| summed latencies, critical path (HB2) | 938 | 0.019 | 0.045 | 0.542 | -0.540 | -0.606 |

Source: `results/v2/liu/E1/table3.csv`

## Table 3 on 402 X1b pairs, K = 4, 8, 32

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 402 | 0.649 | 0.883 | 0.097 | 0.034 | 0.006 |
| latsim-B | 402 | 0.592 | 0.866 | 0.115 | 0.061 | 0.038 |
| latsim-S (strict) | 402 | 0.592 | 0.848 | 0.118 | 0.051 | 0.017 |
| latsim (revised, plan's own tokens) | 402 | 0.669 | 0.928 | 0.083 | 0.013 | -0.000 |
| analytic | 402 | 0.453 | 0.741 | 0.142 | 0.071 | 0.046 |
| analytic-B | 402 | 0.453 | 0.741 | 0.142 | 0.071 | 0.046 |
| Atlas (p99, HB2) | 402 | 0.142 | 0.259 | 0.687 | 0.628 | 0.586 |
| Atlas (p95) | 402 | 0.107 | 0.229 | 0.396 | 0.200 | 0.211 |
| summed latencies (Table 3) | 402 | 0.012 | 0.035 | 0.505 | -0.505 | -0.489 |
| summed latencies, critical path (HB2) | 402 | 0.045 | 0.082 | 0.478 | -0.471 | -0.473 |

Source: `results/v2/liu/E1/table3.csv`

## Table 3 on primary pairs whose plan is not a probe plan

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 826 | 0.702 | 0.926 | 0.079 | 0.049 | 0.035 |
| latsim-B | 826 | 0.462 | 0.770 | 0.137 | 0.106 | 0.094 |
| latsim-S (strict) | 826 | 0.577 | 0.822 | 0.118 | 0.085 | 0.058 |
| latsim (revised, plan's own tokens) | 826 | 0.792 | 0.982 | 0.063 | 0.027 | 0.021 |
| analytic | 826 | 0.439 | 0.748 | 0.139 | 0.095 | 0.090 |
| analytic-B | 826 | 0.398 | 0.718 | 0.153 | 0.105 | 0.099 |
| Atlas (p99, HB2) | 826 | 0.184 | 0.366 | 0.482 | 0.317 | 0.105 |
| Atlas (p95) | 826 | 0.067 | 0.188 | 0.361 | 0.014 | -0.093 |
| summed latencies (Table 3) | 826 | 0.015 | 0.038 | 0.565 | -0.565 | -0.650 |
| summed latencies, critical path (HB2) | 826 | 0.019 | 0.042 | 0.546 | -0.545 | -0.613 |

Source: `results/v2/liu/E1/table3.csv`

## Fronts chosen with each estimate (14 HB2 groups)

| estimator | mean HV ratio on measured p95 | groups where latsim-B is higher | chosen plans > 20% slower than predicted (mean over groups) |
|---|---|---|---|
| latsim (frozen, plan's own tokens) | 0.996 | 3/14 | 0.010 |
| latsim-B | 0.996 | 0/14 | 0.024 |
| latsim-S (strict) | 0.996 | 8/14 | 0.017 |
| latsim (revised, plan's own tokens) | 0.997 | 2/14 | 0.026 |
| analytic | 0.987 | 9/14 | 0.069 |
| analytic-B | 0.987 | 10/14 | 0.072 |
| Atlas (p99, HB2) | 0.980 | 11/14 | 0.255 |
| Atlas (p95) | 0.976 | 12/14 | 0.438 |
| summed latencies (Table 3) | 0.990 | 12/14 | 0.946 |
| summed latencies, critical path (HB2) | 0.982 | 12/14 | 0.973 |

Source: `results/v2/liu/E1/hb2_summary.csv`

## DEP2 rescored with latsim-B placement for every method, 10% budget (not a registered test): holds against 1 of 9

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -3.0% [-4.8, -1.0] | holds | +12.6 [+5.8, +19.3] | holds | HOLDS | 32% |
| CC-Gittins 3obj | -0.8% [-3.1, +1.4] | fails | +32.3 [+25.1, +39.9] | holds | fails | 30% |
| MALBO | -9.5% [-11.9, -7.0] | holds | -17.7 [-22.5, -13.3] | fails | fails | 19% |
| SCOPE eps0.01 | +9.1% [+5.2, +13.2] | fails | -17.7 [-22.5, -13.3] | fails | fails | 24% |
| SCOPE eps0.02 | +8.7% [+5.2, +12.3] | fails | -17.7 [-22.5, -13.3] | fails | fails | 24% |
| SCOPE eps0.05 | +8.4% [+5.5, +11.4] | fails | -17.7 [-22.5, -13.3] | fails | fails | 24% |
| LLMSelector | +2.3% [-1.2, +6.0] | fails | -17.1 [-21.8, -12.7] | fails | fails | 24% |
| APE-k 3obj | -0.0% [-2.4, +2.4] | fails | +33.1 [+26.9, +39.4] | holds | fails | 26% |
| random questions | -1.0% [-3.1, +1.2] | fails | +28.7 [+23.4, +34.2] | holds | fails | 35% |
| SCOPE best eps | +11.7% [+8.1, +15.4] | fails | -17.7 [-22.5, -13.3] | fails | fails | 24% |

Source: `results/v2/liu/E1/dep2_rescored_tests.csv`

### 5% budget

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -3.1% [-5.9, -0.2] | holds | +26.2 [+19.5, +33.0] | holds | HOLDS | 22% |
| CC-Gittins 3obj | -2.0% [-5.0, +1.1] | fails | +35.9 [+28.8, +42.9] | holds | fails | 20% |
| MALBO | -10.6% [-13.2, -7.9] | holds | -27.2 [-32.7, -21.9] | fails | fails | 18% |
| SCOPE eps0.01 | +9.9% [+6.2, +13.9] | fails | -27.2 [-32.7, -21.9] | fails | fails | 24% |
| SCOPE eps0.02 | +8.7% [+5.2, +12.4] | fails | -27.2 [-32.7, -21.9] | fails | fails | 23% |
| SCOPE eps0.05 | +6.4% [+3.0, +9.9] | fails | -27.2 [-32.7, -21.9] | fails | fails | 23% |
| LLMSelector | +2.7% [-1.0, +6.7] | fails | -26.2 [-31.8, -20.7] | fails | fails | 22% |
| APE-k 3obj | +1.5% [-1.9, +5.1] | fails | +39.2 [+32.5, +45.7] | holds | fails | 16% |
| random questions | -0.9% [-3.0, +1.2] | fails | +36.2 [+30.2, +42.4] | holds | fails | 26% |
| SCOPE best eps | +9.9% [+6.2, +13.9] | fails | -27.2 [-32.7, -21.9] | fails | fails | 24% |

Source: `results/v2/liu/E1/dep2_rescored_tests.csv`

| budget | method | deployments | feasible | miss_floor | miss_p95 | cost_over_oracle | cost_over_oracle_feasible | fallback | feasible_new |
|---|---|---|---|---|---|---|---|---|---|
| 0.05 | APE-k 3obj | 1920 | 0.336 | 0.664 | 0.000 | 1.218 | 1.217 | 0.000 | 0.367 |
| 0.05 | AgentQO | 1920 | 0.728 | 0.272 | 0.000 | 1.237 | 1.200 | 0.238 | 0.738 |
| 0.05 | CC-Gittins 2obj | 1920 | 0.466 | 0.531 | 0.004 | 1.274 | 1.276 | 0.059 | 0.482 |
| 0.05 | CC-Gittins 3obj | 1920 | 0.369 | 0.631 | 0.001 | 1.245 | 1.215 | 0.044 | 0.393 |
| 0.05 | LLMSelector | 1920 | 0.990 | 0.000 | 0.010 | 1.152 | 1.148 | 0.733 | 0.968 |
| 0.05 | MALBO | 1920 | 1.000 | 0.000 | 0.000 | 1.305 | 1.305 | 0.421 | 0.978 |
| 0.05 | SCOPE best eps | 1920 | 1.000 | 0.000 | 0.000 | 1.067 | 1.067 | 0.469 | 1.000 |
| 0.05 | SCOPE eps0.01 | 1920 | 1.000 | 0.000 | 0.000 | 1.067 | 1.067 | 0.469 | 1.000 |
| 0.05 | SCOPE eps0.02 | 1920 | 1.000 | 0.000 | 0.000 | 1.078 | 1.078 | 0.453 | 0.999 |
| 0.05 | SCOPE eps0.05 | 1920 | 1.000 | 0.000 | 0.000 | 1.105 | 1.105 | 0.408 | 0.995 |
| 0.05 | random questions | 1920 | 0.365 | 0.634 | 0.001 | 1.162 | 1.223 | 0.060 | 0.366 |
| 0.1 | APE-k 3obj | 1920 | 0.492 | 0.507 | 0.002 | 1.257 | 1.223 | 0.018 | 0.515 |
| 0.1 | AgentQO | 1920 | 0.823 | 0.177 | 0.000 | 1.231 | 1.206 | 0.239 | 0.835 |
| 0.1 | CC-Gittins 2obj | 1920 | 0.697 | 0.302 | 0.001 | 1.292 | 1.269 | 0.108 | 0.712 |
| 0.1 | CC-Gittins 3obj | 1920 | 0.499 | 0.498 | 0.003 | 1.268 | 1.214 | 0.054 | 0.517 |
| 0.1 | LLMSelector | 1920 | 0.994 | 0.000 | 0.006 | 1.175 | 1.173 | 0.634 | 0.954 |
| 0.1 | MALBO | 1920 | 1.000 | 0.000 | 0.000 | 1.326 | 1.326 | 0.264 | 0.958 |
| 0.1 | SCOPE best eps | 1920 | 1.000 | 0.000 | 0.000 | 1.061 | 1.061 | 0.244 | 1.000 |
| 0.1 | SCOPE eps0.01 | 1920 | 1.000 | 0.000 | 0.000 | 1.091 | 1.091 | 0.240 | 1.000 |
| 0.1 | SCOPE eps0.02 | 1920 | 1.000 | 0.000 | 0.000 | 1.093 | 1.093 | 0.226 | 0.998 |
| 0.1 | SCOPE eps0.05 | 1920 | 1.000 | 0.000 | 0.000 | 1.101 | 1.101 | 0.191 | 0.991 |
| 0.1 | random questions | 1920 | 0.535 | 0.465 | 0.001 | 1.259 | 1.242 | 0.058 | 0.531 |

Source: `results/v2/liu/E1/dep2_rescored_methods.csv`

## Profiling cost of the probes

| setting | probe plans | profiling evaluations (probes x 64) |
|---|---|---|
| complex_q15_7 | 11 | 704 |
| hotpot_iso_q15_7 | 6 | 384 |
| hotpot_q15_7 | 6 | 384 |
| math_granite | 7 | 448 |
| math_phi | 7 | 448 |
| math_q15_7 | 7 | 448 |
| math_q3_14 | 7 | 448 |
| math_tiers | 13 | 832 |

Source: `results/v2/liu/E1/profiling_cost.csv`

## Caveats

- The probe runs use the 64 timed problems (latsim-B); latsim-S uses none of them.
- Single upgrades are predicted by the registered rule like every other plan: agents after the upgraded one take all-small's output lengths, although that plan was itself a probe. The last Table 3 leaves probe plans out.
- latsim-B, latsim-S and analytic-B use the frozen parameters at every K; Table 3 of the paper uses the revised latsim on the 402 pairs.
- Atlas and the HB2 summed latencies do not depend on the placement or K.

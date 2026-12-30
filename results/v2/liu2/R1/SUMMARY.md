# R1: latsim-C, calibrated on fit data only

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=aeeeda7bbe703ac0d3b38694a6d463b83efa040a tag=prereg-liu2-v1@aeeeda7bbe703ac0d3b38694a6d463b83efa040a

## Registered verdict

- **L4 HOLDS**: latsim-C minus latsim-B, share within 10% on the 908 primary pairs: +10.6 points, 95% bootstrap interval [+7.5, +13.8] (rule: lower end above 0).

## Calibration factors

| family | placement | p5_runs | median_over | runs_used | c |
|---|---|---|---|---|---|
| math | separate | 81 | group | 81 | 0.9592 |
| hotpot | separate | 12 | group | 12 | 0.9661 |
| agents10 | separate | 0 | placement | 93 | 0.9592 |
| code | separate | 0 | placement | 93 | 0.9592 |
| math | shared | 81 | group | 81 | 0.9338 |
| hotpot | shared | 12 | group | 12 | 0.9149 |
| agents10 | shared | 0 | placement | 93 | 0.9329 |
| code | shared | 0 | placement | 93 | 0.9329 |
| math | shared_mps | 63 | group | 63 | 0.9681 |
| hotpot | shared_mps | 0 | placement | 63 | 0.9681 |
| agents10 | shared_mps | 0 | placement | 63 | 0.9681 |
| code | shared_mps | 0 | placement | 63 | 0.9681 |

Source: `results/v2/liu2/R1/factors.csv`

## Table 3 on 908 X1 pairs not timed in P5, K = 16 (primary)

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim-C (calibrated) | 908 | 0.581 | 0.878 | 0.103 | 0.035 | 0.023 |
| latsim-B | 908 | 0.476 | 0.782 | 0.134 | 0.100 | 0.089 |
| latsim (frozen, plan's own tokens) | 908 | 0.706 | 0.926 | 0.079 | 0.047 | 0.033 |
| analytic-B | 908 | 0.400 | 0.716 | 0.153 | 0.100 | 0.094 |
| Atlas (p99, HB2) | 908 | 0.182 | 0.360 | 0.486 | 0.320 | 0.106 |
| summed latencies, critical path (HB2) | 908 | 0.018 | 0.044 | 0.546 | -0.545 | -0.615 |

Source: `results/v2/liu2/R1/table3.csv`

## Table 3 on all 938 X1 pairs, K = 16

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim-C (calibrated) | 938 | 0.591 | 0.880 | 0.102 | 0.034 | 0.022 |
| latsim-B | 938 | 0.483 | 0.787 | 0.132 | 0.099 | 0.087 |
| latsim (frozen, plan's own tokens) | 938 | 0.708 | 0.925 | 0.079 | 0.046 | 0.033 |
| analytic-B | 938 | 0.410 | 0.724 | 0.150 | 0.097 | 0.090 |
| Atlas (p99, HB2) | 938 | 0.176 | 0.351 | 0.497 | 0.334 | 0.135 |
| summed latencies, critical path (HB2) | 938 | 0.019 | 0.045 | 0.542 | -0.540 | -0.606 |

Source: `results/v2/liu2/R1/table3.csv`

## Table 3 on 402 X1b pairs, K = 4, 8, 32

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim-C (calibrated) | 402 | 0.600 | 0.898 | 0.102 | 0.005 | -0.013 |
| latsim-B | 402 | 0.592 | 0.866 | 0.115 | 0.061 | 0.038 |
| latsim (frozen, plan's own tokens) | 402 | 0.649 | 0.883 | 0.097 | 0.034 | 0.006 |
| analytic-B | 402 | 0.453 | 0.741 | 0.142 | 0.071 | 0.046 |
| Atlas (p99, HB2) | 402 | 0.142 | 0.259 | 0.687 | 0.628 | 0.586 |
| summed latencies, critical path (HB2) | 402 | 0.045 | 0.082 | 0.478 | -0.471 | -0.473 |

Source: `results/v2/liu2/R1/table3.csv`

## By setting and placement (primary pairs)

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median | setting | placement |
|---|---|---|---|---|---|---|---|---|
| latsim-C (calibrated) | 184 | 0.478 | 0.766 | 0.134 | 0.079 | 0.057 | complex_q15_7 | shared |
| latsim-B | 184 | 0.413 | 0.636 | 0.176 | 0.156 | 0.133 | complex_q15_7 | shared |
| latsim (frozen, plan's own tokens) | 184 | 0.804 | 0.962 | 0.064 | 0.039 | 0.031 | complex_q15_7 | shared |
| latsim-C (calibrated) | 32 | 0.469 | 0.688 | 0.146 | 0.118 | 0.104 | hotpot_iso_q15_7 | separate |
| latsim-B | 32 | 0.375 | 0.594 | 0.171 | 0.157 | 0.142 | hotpot_iso_q15_7 | separate |
| latsim (frozen, plan's own tokens) | 32 | 0.312 | 0.656 | 0.147 | 0.129 | 0.126 | hotpot_iso_q15_7 | separate |
| latsim-C (calibrated) | 32 | 0.562 | 0.938 | 0.088 | 0.080 | 0.081 | hotpot_iso_q15_7 | shared |
| latsim-B | 32 | 0.219 | 0.562 | 0.180 | 0.180 | 0.181 | hotpot_iso_q15_7 | shared |
| latsim (frozen, plan's own tokens) | 32 | 0.188 | 0.750 | 0.158 | 0.158 | 0.149 | hotpot_iso_q15_7 | shared |
| latsim-C (calibrated) | 30 | 0.300 | 0.600 | 0.194 | 0.167 | 0.170 | hotpot_q15_7 | separate |
| latsim-B | 30 | 0.200 | 0.467 | 0.229 | 0.208 | 0.212 | hotpot_q15_7 | separate |
| latsim (frozen, plan's own tokens) | 30 | 0.267 | 0.600 | 0.183 | 0.164 | 0.153 | hotpot_q15_7 | separate |
| latsim-C (calibrated) | 30 | 0.300 | 0.667 | 0.157 | 0.157 | 0.163 | hotpot_q15_7 | shared |
| latsim-B | 30 | 0.000 | 0.300 | 0.264 | 0.264 | 0.271 | hotpot_q15_7 | shared |
| latsim (frozen, plan's own tokens) | 30 | 0.033 | 0.367 | 0.221 | 0.221 | 0.208 | hotpot_q15_7 | shared |
| latsim-C (calibrated) | 62 | 0.565 | 0.984 | 0.091 | -0.008 | 0.006 | math_granite | separate |
| latsim-B | 62 | 0.516 | 0.968 | 0.099 | 0.034 | 0.049 | math_granite | separate |
| latsim (frozen, plan's own tokens) | 62 | 0.774 | 0.984 | 0.063 | -0.007 | -0.010 | math_granite | separate |
| latsim-C (calibrated) | 62 | 0.661 | 0.952 | 0.084 | -0.018 | 0.002 | math_granite | shared |
| latsim-B | 62 | 0.484 | 0.919 | 0.102 | 0.052 | 0.073 | math_granite | shared |
| latsim (frozen, plan's own tokens) | 62 | 0.790 | 1.000 | 0.059 | 0.017 | 0.016 | math_granite | shared |
| latsim-C (calibrated) | 62 | 0.581 | 0.952 | 0.090 | -0.014 | -0.024 | math_phi | separate |
| latsim-B | 62 | 0.629 | 0.887 | 0.093 | 0.028 | 0.017 | math_phi | separate |
| latsim (frozen, plan's own tokens) | 62 | 0.871 | 0.984 | 0.054 | -0.020 | -0.002 | math_phi | separate |
| latsim-C (calibrated) | 62 | 0.613 | 0.968 | 0.085 | -0.006 | -0.000 | math_phi | shared |
| latsim-B | 62 | 0.548 | 0.903 | 0.104 | 0.065 | 0.071 | math_phi | shared |
| latsim (frozen, plan's own tokens) | 62 | 0.726 | 1.000 | 0.076 | 0.052 | 0.060 | math_phi | shared |
| latsim-C (calibrated) | 57 | 0.491 | 0.912 | 0.100 | -0.027 | -0.026 | math_q15_7 | separate |
| latsim-B | 57 | 0.474 | 0.965 | 0.103 | 0.015 | 0.015 | math_q15_7 | separate |
| latsim (frozen, plan's own tokens) | 57 | 0.912 | 1.000 | 0.051 | -0.022 | -0.027 | math_q15_7 | separate |
| latsim-C (calibrated) | 57 | 0.772 | 1.000 | 0.065 | -0.026 | -0.027 | math_q15_7 | shared |
| latsim-B | 57 | 0.702 | 0.982 | 0.077 | 0.043 | 0.042 | math_q15_7 | shared |
| latsim (frozen, plan's own tokens) | 57 | 0.860 | 0.982 | 0.055 | 0.027 | 0.034 | math_q15_7 | shared |
| latsim-C (calibrated) | 62 | 0.887 | 0.984 | 0.056 | -0.004 | -0.001 | math_q3_14 | separate |
| latsim-B | 62 | 0.758 | 0.984 | 0.066 | 0.038 | 0.041 | math_q3_14 | separate |
| latsim (frozen, plan's own tokens) | 62 | 0.952 | 0.984 | 0.042 | -0.004 | -0.013 | math_q3_14 | separate |
| latsim-C (calibrated) | 62 | 0.839 | 0.984 | 0.058 | -0.007 | -0.012 | math_q3_14 | shared |
| latsim-B | 62 | 0.629 | 0.968 | 0.082 | 0.063 | 0.058 | math_q3_14 | shared |
| latsim (frozen, plan's own tokens) | 62 | 0.839 | 1.000 | 0.051 | 0.042 | 0.034 | math_q3_14 | shared |
| latsim-C (calibrated) | 114 | 0.526 | 0.842 | 0.113 | 0.068 | 0.041 | math_tiers | shared |
| latsim-B | 114 | 0.377 | 0.640 | 0.164 | 0.144 | 0.115 | math_tiers | shared |
| latsim (frozen, plan's own tokens) | 114 | 0.526 | 0.947 | 0.094 | 0.081 | 0.088 | math_tiers | shared |

Source: `results/v2/liu2/R1/table3_by_setting.csv`

## Fronts chosen with each estimate (14 HB2 groups)

| estimator | mean HV ratio on measured p95 | groups where latsim-C is higher | chosen plans > 20% slower than predicted (mean over groups) |
|---|---|---|---|
| latsim-C (calibrated) | 0.996 | 0/14 | 0.070 |
| latsim-B | 0.996 | 0/14 | 0.024 |
| latsim (frozen, plan's own tokens) | 0.996 | 3/14 | 0.010 |
| analytic-B | 0.987 | 10/14 | 0.072 |
| Atlas (p99, HB2) | 0.980 | 11/14 | 0.255 |
| summed latencies, critical path (HB2) | 0.982 | 12/14 | 0.973 |

Source: `results/v2/liu2/R1/hb2_summary.csv`

## Terciles of measured overlap (shared primary pairs)

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median | measure | tercile |
|---|---|---|---|---|---|---|---|---|
| latsim-C (calibrated) | 200 | 0.525 | 0.835 | 0.119 | 0.048 | 0.018 | overlap omega | low |
| latsim-B | 200 | 0.480 | 0.725 | 0.156 | 0.125 | 0.093 | overlap omega | low |
| latsim (frozen, plan's own tokens) | 200 | 0.705 | 0.930 | 0.078 | 0.056 | 0.042 | overlap omega | low |
| latsim-C (calibrated) | 199 | 0.578 | 0.874 | 0.102 | 0.045 | 0.038 | overlap omega | middle |
| latsim-B | 199 | 0.392 | 0.719 | 0.145 | 0.122 | 0.114 | overlap omega | middle |
| latsim (frozen, plan's own tokens) | 199 | 0.683 | 0.930 | 0.082 | 0.062 | 0.049 | overlap omega | middle |
| latsim-C (calibrated) | 200 | 0.640 | 0.895 | 0.091 | 0.038 | 0.032 | overlap omega | high |
| latsim-B | 200 | 0.460 | 0.775 | 0.132 | 0.114 | 0.106 | overlap omega | high |
| latsim (frozen, plan's own tokens) | 200 | 0.650 | 0.935 | 0.083 | 0.063 | 0.057 | overlap omega | high |
| latsim-C (calibrated) | 200 | 0.560 | 0.870 | 0.106 | 0.040 | 0.026 | busy fraction, larger model(s) | low |
| latsim-B | 200 | 0.435 | 0.750 | 0.144 | 0.117 | 0.106 | busy fraction, larger model(s) | low |
| latsim (frozen, plan's own tokens) | 200 | 0.705 | 0.920 | 0.079 | 0.052 | 0.037 | busy fraction, larger model(s) | low |
| latsim-C (calibrated) | 199 | 0.653 | 0.899 | 0.091 | 0.047 | 0.039 | busy fraction, larger model(s) | middle |
| latsim-B | 199 | 0.447 | 0.764 | 0.137 | 0.124 | 0.115 | busy fraction, larger model(s) | middle |
| latsim (frozen, plan's own tokens) | 199 | 0.698 | 0.940 | 0.082 | 0.067 | 0.061 | busy fraction, larger model(s) | middle |
| latsim-C (calibrated) | 200 | 0.530 | 0.835 | 0.116 | 0.045 | 0.019 | busy fraction, larger model(s) | high |
| latsim-B | 200 | 0.450 | 0.705 | 0.152 | 0.121 | 0.095 | busy fraction, larger model(s) | high |
| latsim (frozen, plan's own tokens) | 200 | 0.635 | 0.935 | 0.082 | 0.064 | 0.051 | busy fraction, larger model(s) | high |
| latsim-C (calibrated) | 200 | 0.555 | 0.855 | 0.114 | 0.055 | 0.026 | busy fraction, small model | low |
| latsim-B | 200 | 0.445 | 0.715 | 0.156 | 0.132 | 0.103 | busy fraction, small model | low |
| latsim (frozen, plan's own tokens) | 200 | 0.655 | 0.940 | 0.081 | 0.066 | 0.070 | busy fraction, small model | low |
| latsim-C (calibrated) | 199 | 0.603 | 0.889 | 0.095 | 0.040 | 0.031 | busy fraction, small model | middle |
| latsim-B | 199 | 0.457 | 0.744 | 0.135 | 0.117 | 0.105 | busy fraction, small model | middle |
| latsim (frozen, plan's own tokens) | 199 | 0.673 | 0.915 | 0.085 | 0.068 | 0.049 | busy fraction, small model | middle |
| latsim-C (calibrated) | 200 | 0.585 | 0.860 | 0.104 | 0.036 | 0.026 | busy fraction, small model | high |
| latsim-B | 200 | 0.430 | 0.760 | 0.142 | 0.113 | 0.105 | busy fraction, small model | high |
| latsim (frozen, plan's own tokens) | 200 | 0.710 | 0.940 | 0.077 | 0.048 | 0.034 | busy fraction, small model | high |

Source: `results/v2/liu2/R1/overlap_terciles.csv`

## Caveats

- One factor per (family, placement) cannot change a front chosen inside one (setting, placement, K) group, so latsim-C's HB2 fronts equal latsim-B's by construction; only the share of slower plans can change.
- P5's shared HotpotQA runs are all_small and all_large only, so they carry no information on two busy models.
- No P5 run uses the 10-agent workflow or the three-tier space; the first uses the placement median, the second the math group.

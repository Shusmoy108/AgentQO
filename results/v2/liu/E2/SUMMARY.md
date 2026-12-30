# E2: latency-aware retention and cautious deployment

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c039b20d6bb54ced702a750677feca747db2a60d tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

## Registered verdicts

- **L3 HOLDS**: AQ-L minus AgentQO in three-objective hypervolume ratio at 10%: +0.0388 [+0.0306, +0.0474] (0.9576 against 0.9189; 120 (setting, seed) clusters; rule: lower end above 0).
- **DEP3** (AQ-U, 10%): holds against **3 of 9** comparators; no overall claim.

## DEP3, AQ-U against every comparator, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.5% [-9.0, -4.0] | holds | +29.7 [+24.5, +35.1] | holds | HOLDS | 16% |
| CC-Gittins 3obj | -2.7% [-5.8, +0.3] | fails | +49.5 [+43.1, +56.1] | holds | fails | 11% |
| MALBO | -12.2% [-14.4, -9.8] | holds | -0.6 [-1.6, +0.0] | holds | HOLDS | 29% |
| SCOPE eps0.01 | +5.4% [+3.1, +7.8] | fails | -0.6 [-1.6, +0.0] | holds | fails | 59% |
| SCOPE eps0.02 | +5.2% [+3.1, +7.4] | fails | -0.6 [-1.6, +0.0] | holds | fails | 59% |
| SCOPE eps0.05 | +4.8% [+2.9, +6.8] | fails | -0.6 [-1.6, +0.0] | holds | fails | 57% |
| LLMSelector | -1.1% [-4.0, +2.0] | fails | +0.1 [-1.1, +1.0] | holds | fails | 46% |
| APE-k 3obj | -1.5% [-4.5, +1.7] | fails | +50.3 [+44.8, +55.8] | holds | fails | 12% |
| random questions | -3.3% [-6.3, -0.1] | holds | +45.9 [+40.2, +51.7] | holds | HOLDS | 16% |
| SCOPE best eps | +7.8% [+5.7, +10.0] | fails | -0.6 [-1.6, +0.0] | holds | fails | 59% |

Source: `results/v2/liu/E2/dep3_tests.csv`

### 5% (reported)

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.4% [-10.2, -2.3] | holds | +50.6 [+44.5, +56.8] | holds | HOLDS | 10% |
| CC-Gittins 3obj | -3.3% [-7.3, +0.8] | fails | +60.3 [+54.1, +66.5] | holds | fails | 7% |
| MALBO | -11.0% [-13.4, -8.5] | holds | -2.8 [-4.4, -1.4] | holds | HOLDS | 38% |
| SCOPE eps0.01 | +6.8% [+4.6, +9.3] | fails | -2.8 [-4.4, -1.4] | holds | fails | 63% |
| SCOPE eps0.02 | +5.9% [+3.8, +8.2] | fails | -2.8 [-4.4, -1.4] | holds | fails | 63% |
| SCOPE eps0.05 | +3.8% [+1.7, +6.0] | fails | -2.8 [-4.4, -1.4] | holds | fails | 61% |
| LLMSelector | +0.2% [-2.7, +3.2] | fails | -1.8 [-3.6, +0.0] | holds | fails | 52% |
| APE-k 3obj | -1.5% [-5.8, +2.9] | fails | +63.6 [+58.3, +68.9] | holds | fails | 7% |
| random questions | -3.4% [-7.4, +0.8] | fails | +60.7 [+54.6, +66.6] | holds | fails | 10% |
| SCOPE best eps | +6.8% [+4.6, +9.3] | fails | -2.8 [-4.4, -1.4] | holds | fails | 63% |

Source: `results/v2/liu/E2/dep3_tests.csv`

## Every AgentQO variant

| variant | budget | holds against (of 9) |
|---|---|---|
| AQ | 0.1 | 1 |
| AQ | 0.05 | 1 |
| AQ-L | 0.1 | 2 |
| AQ-L | 0.05 | 1 |
| AQ-L-LCB | 0.1 | 4 |
| AQ-L-LCB | 0.05 | 2 |
| AQ-U | 0.1 | 3 |
| AQ-U | 0.05 | 2 |

Source: `results/v2/liu/E2/dep3_tests.csv`

### AQ, 10%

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

Source: `results/v2/liu/E2/dep3_tests.csv`

### AQ-L, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -5.3% [-7.9, -2.7] | holds | +14.1 [+7.9, +20.4] | holds | HOLDS | 20% |
| CC-Gittins 3obj | -2.4% [-5.2, +0.3] | fails | +33.9 [+26.2, +41.6] | holds | fails | 19% |
| MALBO | -11.1% [-13.6, -8.5] | holds | -16.2 [-20.5, -12.2] | fails | fails | 18% |
| SCOPE eps0.01 | +7.8% [+4.3, +11.4] | fails | -16.2 [-20.5, -12.2] | fails | fails | 33% |
| SCOPE eps0.02 | +7.2% [+4.1, +10.5] | fails | -16.2 [-20.5, -12.2] | fails | fails | 33% |
| SCOPE eps0.05 | +7.0% [+4.5, +9.8] | fails | -16.2 [-20.5, -12.2] | fails | fails | 33% |
| LLMSelector | +1.2% [-2.2, +4.8] | fails | -15.6 [-19.9, -11.5] | fails | fails | 28% |
| APE-k 3obj | -1.9% [-4.7, +1.0] | fails | +34.6 [+28.8, +40.5] | holds | fails | 23% |
| random questions | -3.6% [-6.0, -1.2] | holds | +30.3 [+25.4, +35.3] | holds | HOLDS | 32% |
| SCOPE best eps | +10.2% [+7.1, +13.4] | fails | -16.2 [-20.5, -12.2] | fails | fails | 33% |

Source: `results/v2/liu/E2/dep3_tests.csv`

### AQ-L-LCB, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.7% [-9.1, -4.3] | holds | +29.5 [+24.3, +34.9] | holds | HOLDS | 17% |
| CC-Gittins 3obj | -3.1% [-6.0, -0.2] | holds | +49.3 [+42.9, +56.0] | holds | HOLDS | 12% |
| MALBO | -12.3% [-14.6, -10.0] | holds | -0.7 [-1.7, -0.1] | holds | HOLDS | 29% |
| SCOPE eps0.01 | +5.2% [+2.8, +7.7] | fails | -0.7 [-1.7, -0.1] | holds | fails | 59% |
| SCOPE eps0.02 | +5.1% [+2.9, +7.3] | fails | -0.7 [-1.7, -0.1] | holds | fails | 59% |
| SCOPE eps0.05 | +4.6% [+2.6, +6.6] | fails | -0.7 [-1.7, -0.1] | holds | fails | 56% |
| LLMSelector | -1.3% [-4.1, +1.8] | fails | -0.1 [-1.2, +0.9] | holds | fails | 46% |
| APE-k 3obj | -1.9% [-4.8, +1.2] | fails | +50.1 [+44.6, +55.7] | holds | fails | 13% |
| random questions | -3.6% [-6.5, -0.4] | holds | +45.7 [+39.9, +51.5] | holds | HOLDS | 18% |
| SCOPE best eps | +7.6% [+5.5, +9.8] | fails | -0.7 [-1.7, -0.1] | holds | fails | 59% |

Source: `results/v2/liu/E2/dep3_tests.csv`

## Deployments: feasibility and misses on measured values

| budget | method | deployments | feasible | miss_floor | miss_p95 | cost_over_oracle | cost_over_oracle_feasible | fallback | feasible_new |
|---|---|---|---|---|---|---|---|---|---|
| 0.05 | APE-k 3obj | 1920 | 0.336 | 0.664 | 0.000 | 1.218 | 1.217 | 0.000 | 0.367 |
| 0.05 | AQ | 1920 | 0.728 | 0.272 | 0.000 | 1.237 | 1.200 | 0.238 | 0.738 |
| 0.05 | AQ-L | 1920 | 0.741 | 0.258 | 0.001 | 1.212 | 1.198 | 0.133 | 0.742 |
| 0.05 | AQ-L-LCB | 1920 | 0.968 | 0.029 | 0.004 | 1.155 | 1.147 | 0.543 | 0.970 |
| 0.05 | AQ-U | 1920 | 0.972 | 0.028 | 0.001 | 1.155 | 1.149 | 0.546 | 0.970 |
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
| 0.1 | AQ | 1920 | 0.823 | 0.177 | 0.000 | 1.231 | 1.206 | 0.239 | 0.835 |
| 0.1 | AQ-L | 1920 | 0.838 | 0.162 | 0.000 | 1.200 | 1.188 | 0.142 | 0.830 |
| 0.1 | AQ-L-LCB | 1920 | 0.993 | 0.006 | 0.002 | 1.158 | 1.155 | 0.495 | 0.993 |
| 0.1 | AQ-U | 1920 | 0.994 | 0.006 | 0.000 | 1.160 | 1.158 | 0.497 | 0.993 |
| 0.1 | CC-Gittins 2obj | 1920 | 0.697 | 0.302 | 0.001 | 1.292 | 1.269 | 0.108 | 0.712 |
| 0.1 | CC-Gittins 3obj | 1920 | 0.499 | 0.498 | 0.003 | 1.268 | 1.214 | 0.054 | 0.517 |
| 0.1 | LLMSelector | 1920 | 0.994 | 0.000 | 0.006 | 1.175 | 1.173 | 0.634 | 0.954 |
| 0.1 | MALBO | 1920 | 1.000 | 0.000 | 0.000 | 1.326 | 1.326 | 0.264 | 0.958 |
| 0.1 | SCOPE best eps | 1920 | 1.000 | 0.000 | 0.000 | 1.061 | 1.061 | 0.244 | 1.000 |
| 0.1 | SCOPE eps0.01 | 1920 | 1.000 | 0.000 | 0.000 | 1.091 | 1.091 | 0.240 | 1.000 |
| 0.1 | SCOPE eps0.02 | 1920 | 1.000 | 0.000 | 0.000 | 1.093 | 1.093 | 0.226 | 0.998 |
| 0.1 | SCOPE eps0.05 | 1920 | 1.000 | 0.000 | 0.000 | 1.101 | 1.101 | 0.191 | 0.991 |
| 0.1 | random questions | 1920 | 0.535 | 0.465 | 0.001 | 1.259 | 1.242 | 0.058 | 0.531 |

Source: `results/v2/liu/E2/deployment_rates.csv`

## Coverage

| budget | clusters | AQ-L | AQ | diff | lo | hi | lo_settings_then_seeds | hi_settings_then_seeds |
|---|---|---|---|---|---|---|---|---|
| 0.1 | 120 | 0.9576 | 0.9189 | 0.0388 | 0.0306 | 0.0474 | 0.0149 | 0.0658 |
| 0.05 | 120 | 0.9468 | 0.9133 | 0.0335 | 0.0253 | 0.0421 | 0.0148 | 0.0523 |

Source: `results/v2/liu/E2/l3.csv`

| budget | setting | method | hv3_ratio | front_recovered | evaluations |
|---|---|---|---|---|---|
| 0.05 | hotpot_iso_q15_7 | AQ | 0.800 | 0.300 | 640.000 |
| 0.05 | hotpot_iso_q15_7 | AQ-L | 0.861 | 0.386 | 609.650 |
| 0.05 | hotpot_q15_7 | AQ | 0.914 | 0.267 | 640.000 |
| 0.05 | hotpot_q15_7 | AQ-L | 0.957 | 0.388 | 626.250 |
| 0.05 | math_granite | AQ | 0.910 | 0.215 | 1280.000 |
| 0.05 | math_granite | AQ-L | 0.956 | 0.335 | 1270.400 |
| 0.05 | math_phi | AQ | 0.985 | 0.341 | 1280.000 |
| 0.05 | math_phi | AQ-L | 0.990 | 0.395 | 1280.000 |
| 0.05 | math_q15_7 | AQ | 0.884 | 0.144 | 1280.000 |
| 0.05 | math_q15_7 | AQ-L | 0.927 | 0.202 | 1280.000 |
| 0.05 | math_q3_14 | AQ | 0.987 | 0.400 | 1280.000 |
| 0.05 | math_q3_14 | AQ-L | 0.990 | 0.403 | 1228.800 |
| 0.1 | hotpot_iso_q15_7 | AQ | 0.804 | 0.332 | 1280.000 |
| 0.1 | hotpot_iso_q15_7 | AQ-L | 0.898 | 0.391 | 1241.600 |
| 0.1 | hotpot_q15_7 | AQ | 0.921 | 0.287 | 1280.000 |
| 0.1 | hotpot_q15_7 | AQ-L | 0.961 | 0.392 | 1269.450 |
| 0.1 | math_granite | AQ | 0.918 | 0.212 | 2560.000 |
| 0.1 | math_granite | AQ-L | 0.960 | 0.354 | 2560.000 |
| 0.1 | math_phi | AQ | 0.986 | 0.364 | 2560.000 |
| 0.1 | math_phi | AQ-L | 0.992 | 0.423 | 2560.000 |
| 0.1 | math_q15_7 | AQ | 0.894 | 0.160 | 2560.000 |
| 0.1 | math_q15_7 | AQ-L | 0.946 | 0.202 | 2560.000 |
| 0.1 | math_q3_14 | AQ | 0.990 | 0.409 | 2560.000 |
| 0.1 | math_q3_14 | AQ-L | 0.990 | 0.444 | 2528.000 |

Source: `results/v2/liu/E2/coverage_by_setting.csv`

### L3 with one setting left out

| left_out | budget | clusters | AQ-L | AQ | diff | lo | hi | lo_settings_then_seeds | hi_settings_then_seeds |
|---|---|---|---|---|---|---|---|---|---|
| hotpot_iso_q15_7 | 0.1 | 100 | 0.9696 | 0.9418 | 0.0279 | 0.0220 | 0.0338 | 0.0096 | 0.0460 |
| hotpot_q15_7 | 0.1 | 100 | 0.9569 | 0.9184 | 0.0385 | 0.0293 | 0.0486 | 0.0105 | 0.0705 |
| math_granite | 0.1 | 100 | 0.9573 | 0.9189 | 0.0383 | 0.0290 | 0.0487 | 0.0105 | 0.0702 |
| math_phi | 0.1 | 100 | 0.9508 | 0.9055 | 0.0454 | 0.0362 | 0.0554 | 0.0192 | 0.0739 |
| math_q15_7 | 0.1 | 100 | 0.9600 | 0.9238 | 0.0362 | 0.0268 | 0.0466 | 0.0097 | 0.0692 |
| math_q3_14 | 0.1 | 100 | 0.9511 | 0.9047 | 0.0464 | 0.0374 | 0.0562 | 0.0216 | 0.0742 |

Source: `results/v2/liu/E2/l3_leave_one_out.csv`

### DEP3 with one setting left out

| left out | AQ-U holds against (of 9) |
|---|---|
| hotpot_iso_q15_7 | 2 |
| hotpot_q15_7 | 2 |
| math_granite | 3 |
| math_phi | 3 |
| math_q15_7 | 2 |
| math_q3_14 | 5 |

Source: `results/v2/liu/E2/dep3_leave_one_out.csv`

## Evaluations per step, AQ-L (mean over seeds)

| budget | setting | evaluations | evals_setup | evals_representatives | evals_checking | candidates | dropped |
|---|---|---|---|---|---|---|---|
| 0.05 | hotpot_iso_q15_7 | 609.6 | 315.0 | 42.5 | 252.2 | 9.4 | 0.1 |
| 0.05 | hotpot_q15_7 | 626.2 | 315.0 | 52.5 | 258.8 | 11.2 | 0.6 |
| 0.05 | math_granite | 1270.4 | 640.0 | 67.5 | 562.9 | 17.1 | 0.5 |
| 0.05 | math_phi | 1280.0 | 640.0 | 56.2 | 583.8 | 13.4 | 1.1 |
| 0.05 | math_q15_7 | 1280.0 | 640.0 | 56.2 | 583.8 | 22.2 | 0.2 |
| 0.05 | math_q3_14 | 1228.8 | 640.0 | 55.0 | 533.8 | 14.4 | 0.8 |
| 0.1 | hotpot_iso_q15_7 | 1241.6 | 639.0 | 42.5 | 560.1 | 10.1 | 0.1 |
| 0.1 | hotpot_q15_7 | 1269.5 | 639.0 | 55.0 | 575.5 | 11.4 | 1.1 |
| 0.1 | math_granite | 2560.0 | 1280.0 | 68.8 | 1211.2 | 20.3 | 1.0 |
| 0.1 | math_phi | 2560.0 | 1280.0 | 55.0 | 1225.0 | 15.1 | 1.9 |
| 0.1 | math_q15_7 | 2560.0 | 1280.0 | 53.8 | 1226.2 | 22.1 | 1.0 |
| 0.1 | math_q3_14 | 2528.0 | 1280.0 | 53.8 | 1194.2 | 16.1 | 1.8 |

Source: `results/v2/liu/E2/steps.csv`

## Cautious latency margin q

| setting | q | pairs |
|---|---|---|
| hotpot_iso_q15_7 | 0.0824 | 874 |
| hotpot_q15_7 | 0.0808 | 874 |
| math_granite | 0.0642 | 810 |
| math_phi | 0.0635 | 810 |
| math_q15_7 | 0.0626 | 810 |
| math_q3_14 | 0.0864 | 810 |

Source: `results/v2/liu/E2/q_per_setting.csv`

## Caveats

- latsim-B's probes on the 64 timed problems are a profiling cost on top of the evaluation budget (E1/profiling_cost.csv).
- AQ-L stops when its candidate list is checked, so it can leave budget unused.

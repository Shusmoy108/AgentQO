# R2: AQ-R, confirmed and cautious deployment

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=aeeeda7bbe703ac0d3b38694a6d463b83efa040a tag=prereg-liu2-v1@aeeeda7bbe703ac0d3b38694a6d463b83efa040a

## Registered verdict

- **DEP4** (AQ-R, 10%): holds against **2 of 9** comparators; no overall claim.

## AQ-R against every comparator, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.2% [-8.8, -3.7] | holds | +25.9 [+20.9, +31.0] | holds | HOLDS | 16% |
| CC-Gittins 3obj | -1.5% [-4.6, +1.4] | fails | +44.6 [+38.3, +51.0] | holds | fails | 13% |
| MALBO | -11.8% [-14.1, -9.4] | holds | -0.4 [-2.7, +1.7] | holds | HOLDS | 25% |
| SCOPE eps0.01 | +5.3% [+2.8, +7.9] | fails | -2.9 [-4.8, -1.4] | holds | fails | 49% |
| SCOPE eps0.02 | +6.4% [+4.0, +8.9] | fails | -2.9 [-4.8, -1.4] | holds | fails | 50% |
| SCOPE eps0.05 | +6.4% [+4.1, +8.8] | fails | -2.9 [-4.8, -1.4] | holds | fails | 47% |
| LLMSelector | +0.0% [-3.1, +3.3] | fails | -1.5 [-3.7, +0.4] | holds | fails | 39% |
| APE-k 3obj | -0.1% [-3.1, +2.9] | fails | +44.1 [+38.5, +49.6] | holds | fails | 15% |
| random questions | -2.4% [-5.6, +0.9] | fails | +40.5 [+35.2, +46.0] | holds | fails | 19% |
| SCOPE best eps | +7.9% [+5.6, +10.3] | fails | -2.9 [-4.8, -1.4] | holds | fails | 49% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### 5% (reported)

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.4% [-10.4, -2.2] | holds | +45.4 [+39.5, +51.1] | holds | HOLDS | 11% |
| CC-Gittins 3obj | -4.3% [-8.8, +0.2] | fails | +55.4 [+49.5, +61.3] | holds | fails | 8% |
| MALBO | -12.3% [-14.8, -9.8] | holds | -3.6 [-6.2, -1.0] | fails | fails | 33% |
| SCOPE eps0.01 | +3.6% [+1.4, +5.9] | fails | -5.2 [-7.5, -3.0] | fails | fails | 55% |
| SCOPE eps0.02 | +3.6% [+1.4, +6.0] | fails | -5.2 [-7.5, -3.0] | fails | fails | 54% |
| SCOPE eps0.05 | +3.8% [+1.6, +6.2] | fails | -5.2 [-7.5, -3.0] | fails | fails | 54% |
| LLMSelector | -0.9% [-4.2, +2.3] | fails | -3.0 [-5.7, -0.3] | fails | fails | 46% |
| APE-k 3obj | -1.4% [-5.7, +2.7] | fails | +56.1 [+50.3, +61.8] | holds | fails | 9% |
| random questions | -5.3% [-9.3, -1.4] | holds | +54.9 [+49.0, +60.8] | holds | HOLDS | 12% |
| SCOPE best eps | +4.1% [+1.9, +6.5] | fails | -5.2 [-7.5, -3.0] | fails | fails | 55% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

## Every AgentQO variant, all placed with latsim-C except where named

| variant | holds against (of 9), 10% | holds against (of 9), 5% |
|---|---|---|
| AQ-R | 2 | 2 |
| AQ-R without reserve | 3 | 1 |
| AQ-R without empirical Bayes | 2 | 4 |
| AQ-R with latsim-B | 2 | 3 |
| AQ-U | 2 | 2 |
| AQ-L-LCB | 4 | 2 |
| AQ-L | 2 | 1 |
| AQ | 1 | 1 |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ-R without reserve, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.4% [-9.0, -3.8] | holds | +27.1 [+22.1, +32.1] | holds | HOLDS | 17% |
| CC-Gittins 3obj | -2.0% [-5.0, +0.9] | fails | +45.8 [+39.5, +52.1] | holds | fails | 12% |
| MALBO | -12.0% [-14.4, -9.5] | holds | +0.8 [-1.1, +2.7] | holds | HOLDS | 26% |
| SCOPE eps0.01 | +4.9% [+2.5, +7.5] | fails | -1.7 [-3.1, -0.6] | holds | fails | 50% |
| SCOPE eps0.02 | +6.0% [+3.7, +8.4] | fails | -1.7 [-3.1, -0.6] | holds | fails | 51% |
| SCOPE eps0.05 | +5.9% [+3.7, +8.3] | fails | -1.7 [-3.1, -0.6] | holds | fails | 49% |
| LLMSelector | -0.4% [-3.5, +2.8] | fails | -0.3 [-2.0, +1.3] | holds | fails | 41% |
| APE-k 3obj | -1.2% [-4.2, +2.0] | fails | +45.3 [+39.6, +51.0] | holds | fails | 14% |
| random questions | -3.4% [-6.7, -0.1] | holds | +41.7 [+36.3, +47.3] | holds | HOLDS | 18% |
| SCOPE best eps | +7.5% [+5.4, +9.8] | fails | -1.7 [-3.1, -0.6] | holds | fails | 50% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ-R without empirical Bayes, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -7.0% [-9.8, -4.2] | holds | +28.0 [+23.1, +33.0] | holds | HOLDS | 15% |
| CC-Gittins 3obj | -2.2% [-5.4, +1.0] | fails | +46.7 [+40.6, +53.0] | holds | fails | 12% |
| MALBO | -12.3% [-14.7, -9.9] | holds | +1.7 [+0.3, +3.2] | holds | HOLDS | 27% |
| SCOPE eps0.01 | +4.5% [+2.2, +6.9] | fails | -0.7 [-1.5, -0.2] | holds | fails | 53% |
| SCOPE eps0.02 | +5.5% [+3.4, +7.7] | fails | -0.7 [-1.5, -0.2] | holds | fails | 54% |
| SCOPE eps0.05 | +5.4% [+3.4, +7.6] | fails | -0.7 [-1.5, -0.2] | holds | fails | 51% |
| LLMSelector | -1.0% [-4.0, +2.2] | fails | +0.6 [-0.6, +1.9] | holds | fails | 42% |
| APE-k 3obj | -1.3% [-4.6, +2.0] | fails | +46.2 [+40.7, +51.8] | holds | fails | 13% |
| random questions | -3.3% [-6.6, +0.1] | fails | +42.7 [+37.1, +48.4] | holds | fails | 17% |
| SCOPE best eps | +7.0% [+5.0, +9.1] | fails | -0.7 [-1.5, -0.2] | holds | fails | 53% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ-R with latsim-B, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.2% [-8.8, -3.7] | holds | +30.1 [+24.7, +35.7] | holds | HOLDS | 13% |
| CC-Gittins 3obj | -1.5% [-4.6, +1.4] | fails | +48.8 [+42.2, +55.5] | holds | fails | 11% |
| MALBO | -11.8% [-14.1, -9.4] | holds | +3.8 [+1.2, +6.3] | holds | HOLDS | 15% |
| SCOPE eps0.01 | +5.3% [+2.8, +7.9] | fails | +1.4 [-1.1, +3.7] | holds | fails | 40% |
| SCOPE eps0.02 | +6.4% [+4.1, +8.9] | fails | +1.4 [-1.1, +3.7] | holds | fails | 40% |
| SCOPE eps0.05 | +6.4% [+4.1, +8.8] | fails | +1.4 [-1.1, +3.7] | holds | fails | 40% |
| LLMSelector | -0.0% [-3.2, +3.2] | fails | +2.7 [+0.1, +5.2] | holds | fails | 28% |
| APE-k 3obj | -0.1% [-3.0, +2.9] | fails | +48.3 [+42.8, +53.9] | holds | fails | 13% |
| random questions | -2.4% [-5.5, +0.9] | fails | +44.7 [+39.3, +50.1] | holds | fails | 15% |
| SCOPE best eps | +8.0% [+5.7, +10.3] | fails | +1.4 [-1.1, +3.7] | holds | fails | 40% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ-U, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.7% [-9.2, -4.1] | holds | +28.1 [+23.1, +33.1] | holds | HOLDS | 15% |
| CC-Gittins 3obj | -2.4% [-5.4, +0.6] | fails | +46.8 [+40.7, +53.0] | holds | fails | 10% |
| MALBO | -12.2% [-14.5, -9.7] | holds | +1.8 [+0.2, +3.4] | holds | HOLDS | 27% |
| SCOPE eps0.01 | +4.6% [+2.2, +7.1] | fails | -0.7 [-1.7, -0.1] | holds | fails | 53% |
| SCOPE eps0.02 | +5.7% [+3.5, +8.0] | fails | -0.7 [-1.7, -0.1] | holds | fails | 54% |
| SCOPE eps0.05 | +5.6% [+3.5, +7.9] | fails | -0.7 [-1.7, -0.1] | holds | fails | 51% |
| LLMSelector | -0.8% [-3.8, +2.3] | fails | +0.7 [-0.7, +2.0] | holds | fails | 42% |
| APE-k 3obj | -1.0% [-4.1, +2.2] | fails | +46.3 [+40.7, +51.9] | holds | fails | 12% |
| random questions | -3.2% [-6.2, +0.1] | fails | +42.7 [+37.1, +48.5] | holds | fails | 17% |
| SCOPE best eps | +7.2% [+5.1, +9.4] | fails | -0.7 [-1.7, -0.1] | holds | fails | 53% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ-L-LCB, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -7.2% [-9.8, -4.5] | holds | +27.7 [+22.7, +32.8] | holds | HOLDS | 16% |
| CC-Gittins 3obj | -3.0% [-6.1, -0.1] | holds | +46.4 [+40.3, +52.6] | holds | HOLDS | 11% |
| MALBO | -12.7% [-15.0, -10.2] | holds | +1.4 [-0.3, +3.0] | holds | HOLDS | 29% |
| SCOPE eps0.01 | +3.9% [+1.6, +6.4] | fails | -1.1 [-2.1, -0.4] | holds | fails | 59% |
| SCOPE eps0.02 | +5.0% [+2.8, +7.3] | fails | -1.1 [-2.1, -0.4] | holds | fails | 59% |
| SCOPE eps0.05 | +4.9% [+2.8, +7.2] | fails | -1.1 [-2.1, -0.4] | holds | fails | 57% |
| LLMSelector | -1.5% [-4.4, +1.7] | fails | +0.3 [-1.2, +1.7] | holds | fails | 46% |
| APE-k 3obj | -1.7% [-4.7, +1.4] | fails | +45.9 [+40.2, +51.6] | holds | fails | 14% |
| random questions | -4.0% [-7.1, -0.9] | holds | +42.3 [+36.6, +48.2] | holds | HOLDS | 18% |
| SCOPE best eps | +6.5% [+4.5, +8.7] | fails | -1.1 [-2.1, -0.4] | holds | fails | 59% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ-L, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -6.1% [-9.1, -3.0] | holds | +13.0 [+7.1, +19.0] | holds | HOLDS | 19% |
| CC-Gittins 3obj | -2.8% [-5.8, +0.1] | fails | +31.7 [+24.7, +38.8] | holds | fails | 19% |
| MALBO | -11.7% [-14.3, -8.8] | holds | -13.3 [-17.6, -9.1] | fails | fails | 19% |
| SCOPE eps0.01 | +6.2% [+2.7, +9.9] | fails | -15.7 [-19.7, -11.9] | fails | fails | 34% |
| SCOPE eps0.02 | +7.1% [+3.7, +10.6] | fails | -15.7 [-19.7, -11.9] | fails | fails | 34% |
| SCOPE eps0.05 | +7.5% [+4.5, +10.8] | fails | -15.7 [-19.7, -11.9] | fails | fails | 35% |
| LLMSelector | +0.6% [-3.0, +4.4] | fails | -14.4 [-18.6, -10.3] | fails | fails | 29% |
| APE-k 3obj | -2.2% [-5.4, +1.1] | fails | +31.2 [+25.4, +37.1] | holds | fails | 23% |
| random questions | -4.3% [-7.4, -1.4] | holds | +27.7 [+23.0, +32.5] | holds | HOLDS | 31% |
| SCOPE best eps | +8.9% [+5.8, +12.2] | fails | -15.7 [-19.7, -11.9] | fails | fails | 35% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

### AQ, 10%

| comparator | D1: cost vs B | D1 | D2: feasible, points | D2 | both | same deployment |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | -2.9% [-4.9, -0.8] | holds | +11.5 [+5.1, +17.9] | holds | HOLDS | 31% |
| CC-Gittins 3obj | -0.4% [-2.5, +1.7] | fails | +30.2 [+23.3, +37.1] | holds | fails | 30% |
| MALBO | -9.2% [-11.7, -6.5] | holds | -14.8 [-19.6, -10.4] | fails | fails | 19% |
| SCOPE eps0.01 | +8.7% [+4.6, +13.0] | fails | -17.3 [-21.8, -13.1] | fails | fails | 23% |
| SCOPE eps0.02 | +9.7% [+5.8, +13.9] | fails | -17.3 [-21.8, -13.1] | fails | fails | 23% |
| SCOPE eps0.05 | +10.0% [+6.3, +13.9] | fails | -17.3 [-21.8, -13.1] | fails | fails | 23% |
| LLMSelector | +2.8% [-0.9, +6.9] | fails | -15.9 [-20.6, -11.5] | fails | fails | 24% |
| APE-k 3obj | +0.3% [-2.2, +3.0] | fails | +29.7 [+23.5, +36.0] | holds | fails | 26% |
| random questions | -0.4% [-2.4, +1.7] | fails | +26.1 [+21.0, +31.4] | holds | fails | 36% |
| SCOPE best eps | +11.6% [+7.9, +15.4] | fails | -17.3 [-21.8, -13.1] | fails | fails | 24% |

Source: `results/v2/liu2/R2/dep4_tests.csv`

## Deployments: feasibility, misses on measured values, cost

| budget | method | deployments | feasible | miss_floor | miss_p95 | cost_over_oracle | cost_over_oracle_feasible | fallback | feasible_new |
|---|---|---|---|---|---|---|---|---|---|
| 0.05 | APE-k 3obj | 1920 | 0.345 | 0.649 | 0.011 | 1.211 | 1.196 | 0.000 | 0.384 |
| 0.05 | AQ | 1920 | 0.695 | 0.272 | 0.033 | 1.238 | 1.209 | 0.238 | 0.701 |
| 0.05 | AQ-L | 1920 | 0.718 | 0.253 | 0.030 | 1.207 | 1.197 | 0.130 | 0.716 |
| 0.05 | AQ-L-LCB | 1920 | 0.921 | 0.028 | 0.051 | 1.155 | 1.153 | 0.539 | 0.917 |
| 0.05 | AQ-R | 1920 | 0.907 | 0.055 | 0.039 | 1.153 | 1.147 | 0.533 | 0.889 |
| 0.05 | AQ-R with latsim-B | 1920 | 0.945 | 0.055 | 0.000 | 1.153 | 1.141 | 0.533 | 0.934 |
| 0.05 | AQ-R without empirical Bayes | 1920 | 0.939 | 0.020 | 0.041 | 1.133 | 1.136 | 0.596 | 0.923 |
| 0.05 | AQ-R without reserve | 1920 | 0.915 | 0.044 | 0.042 | 1.169 | 1.166 | 0.502 | 0.906 |
| 0.05 | AQ-U | 1920 | 0.929 | 0.028 | 0.044 | 1.154 | 1.154 | 0.546 | 0.921 |
| 0.05 | CC-Gittins 2obj | 1920 | 0.453 | 0.532 | 0.019 | 1.274 | 1.278 | 0.057 | 0.469 |
| 0.05 | CC-Gittins 3obj | 1920 | 0.353 | 0.634 | 0.020 | 1.242 | 1.209 | 0.043 | 0.376 |
| 0.05 | LLMSelector | 1920 | 0.937 | 0.000 | 0.063 | 1.156 | 1.157 | 0.724 | 0.909 |
| 0.05 | MALBO | 1920 | 0.943 | 0.000 | 0.057 | 1.303 | 1.314 | 0.411 | 0.916 |
| 0.05 | SCOPE best eps | 1920 | 0.958 | 0.000 | 0.042 | 1.093 | 1.097 | 0.394 | 0.947 |
| 0.05 | SCOPE eps0.01 | 1920 | 0.958 | 0.000 | 0.042 | 1.101 | 1.105 | 0.390 | 0.948 |
| 0.05 | SCOPE eps0.02 | 1920 | 0.958 | 0.000 | 0.042 | 1.100 | 1.104 | 0.390 | 0.947 |
| 0.05 | SCOPE eps0.05 | 1920 | 0.958 | 0.000 | 0.042 | 1.095 | 1.099 | 0.379 | 0.947 |
| 0.05 | random questions | 1920 | 0.357 | 0.627 | 0.018 | 1.158 | 1.227 | 0.057 | 0.358 |
| 0.1 | APE-k 3obj | 1920 | 0.489 | 0.497 | 0.023 | 1.250 | 1.214 | 0.013 | 0.512 |
| 0.1 | AQ | 1920 | 0.785 | 0.177 | 0.037 | 1.232 | 1.217 | 0.239 | 0.792 |
| 0.1 | AQ-L | 1920 | 0.801 | 0.158 | 0.042 | 1.189 | 1.183 | 0.131 | 0.789 |
| 0.1 | AQ-L-LCB | 1920 | 0.947 | 0.005 | 0.047 | 1.152 | 1.155 | 0.488 | 0.939 |
| 0.1 | AQ-R | 1920 | 0.930 | 0.028 | 0.042 | 1.174 | 1.172 | 0.470 | 0.924 |
| 0.1 | AQ-R with latsim-B | 1920 | 0.972 | 0.028 | 0.000 | 1.174 | 1.166 | 0.470 | 0.973 |
| 0.1 | AQ-R without empirical Bayes | 1920 | 0.951 | 0.006 | 0.043 | 1.156 | 1.160 | 0.504 | 0.946 |
| 0.1 | AQ-R without reserve | 1920 | 0.942 | 0.016 | 0.043 | 1.164 | 1.168 | 0.467 | 0.932 |
| 0.1 | AQ-U | 1920 | 0.952 | 0.006 | 0.043 | 1.160 | 1.164 | 0.497 | 0.944 |
| 0.1 | CC-Gittins 2obj | 1920 | 0.671 | 0.307 | 0.027 | 1.293 | 1.275 | 0.100 | 0.682 |
| 0.1 | CC-Gittins 3obj | 1920 | 0.484 | 0.499 | 0.028 | 1.266 | 1.212 | 0.052 | 0.499 |
| 0.1 | LLMSelector | 1920 | 0.945 | 0.000 | 0.055 | 1.174 | 1.177 | 0.625 | 0.902 |
| 0.1 | MALBO | 1920 | 0.934 | 0.000 | 0.066 | 1.320 | 1.331 | 0.254 | 0.888 |
| 0.1 | SCOPE best eps | 1920 | 0.958 | 0.000 | 0.042 | 1.072 | 1.075 | 0.150 | 0.947 |
| 0.1 | SCOPE eps0.01 | 1920 | 0.958 | 0.000 | 0.042 | 1.104 | 1.108 | 0.144 | 0.947 |
| 0.1 | SCOPE eps0.02 | 1920 | 0.958 | 0.000 | 0.042 | 1.089 | 1.092 | 0.150 | 0.947 |
| 0.1 | SCOPE eps0.05 | 1920 | 0.958 | 0.000 | 0.042 | 1.091 | 1.095 | 0.121 | 0.943 |
| 0.1 | random questions | 1920 | 0.524 | 0.458 | 0.019 | 1.254 | 1.243 | 0.049 | 0.522 |

Source: `results/v2/liu2/R2/deployment_rates.csv`

## DEP4 with one setting left out

| left out | AQ-R holds against (of 9) |
|---|---|
| hotpot_iso_q15_7 | 2 |
| hotpot_q15_7 | 2 |
| math_granite | 2 |
| math_phi | 3 |
| math_q15_7 | 2 |
| math_q3_14 | 5 |

Source: `results/v2/liu2/R2/dep4_leave_one_out.csv`

## AQ-R by setting, 10%

| budget | method | deployments | feasible | miss_floor | miss_p95 | cost_over_oracle | cost_over_oracle_feasible | fallback | feasible_new | setting |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | AQ-R | 320 | 0.728 | 0.028 | 0.244 | 1.022 | 1.019 | 0.875 | 0.738 | hotpot_iso_q15_7 |
| 0.1 | AQ-R | 320 | 0.922 | 0.078 | 0.000 | 1.128 | 1.109 | 0.500 | 0.931 | hotpot_q15_7 |
| 0.1 | AQ-R | 320 | 0.959 | 0.041 | 0.000 | 1.213 | 1.185 | 0.528 | 0.966 | math_granite |
| 0.1 | AQ-R | 320 | 0.988 | 0.013 | 0.000 | 1.248 | 1.251 | 0.150 | 1.000 | math_phi |
| 0.1 | AQ-R | 320 | 0.991 | 0.009 | 0.000 | 1.307 | 1.304 | 0.372 | 0.988 | math_q15_7 |
| 0.1 | AQ-R | 320 | 0.991 | 0.000 | 0.009 | 1.124 | 1.120 | 0.397 |  | math_q3_14 |

Source: `results/v2/liu2/R2/deployment_rates_by_setting.csv`

## Fitted prior strength m

| budget | setting | plans_in_fit | m_p10 | m_median | m_p90 | at_2 | at_200 | median_if_setup_plans_counted |
|---|---|---|---|---|---|---|---|---|
| 0.05 | hotpot_iso_q15_7 | 2.40 | 2.00 | 35.13 | 200.00 | 0.40 | 0.30 | 200.00 |
| 0.05 | hotpot_q15_7 | 3.15 | 2.00 | 40.80 | 200.00 | 0.30 | 0.40 | 200.00 |
| 0.05 | math_granite | 4.45 | 2.39 | 15.63 | 200.00 | 0.10 | 0.20 | 200.00 |
| 0.05 | math_phi | 3.25 | 2.00 | 10.70 | 137.30 | 0.30 | 0.10 | 200.00 |
| 0.05 | math_q15_7 | 4.55 | 8.98 | 34.59 | 200.00 | 0.05 | 0.15 | 200.00 |
| 0.05 | math_q3_14 | 3.25 | 2.00 | 3.97 | 200.00 | 0.45 | 0.15 | 200.00 |
| 0.1 | hotpot_iso_q15_7 | 2.60 | 2.00 | 27.71 | 200.00 | 0.25 | 0.30 | 200.00 |
| 0.1 | hotpot_q15_7 | 3.35 | 4.93 | 71.35 | 200.00 | 0.10 | 0.35 | 200.00 |
| 0.1 | math_granite | 4.75 | 10.00 | 28.31 | 172.18 | 0.00 | 0.10 | 189.52 |
| 0.1 | math_phi | 3.90 | 2.55 | 19.14 | 200.00 | 0.10 | 0.30 | 200.00 |
| 0.1 | math_q15_7 | 4.45 | 13.08 | 61.10 | 200.00 | 0.00 | 0.35 | 200.00 |
| 0.1 | math_q3_14 | 4.05 | 2.00 | 61.80 | 200.00 | 0.25 | 0.45 | 200.00 |

Source: `results/v2/liu2/R2/fitted_m.csv`

## Evaluations per step (mean over seeds)

| method | budget | setting | budget_cells | evaluations | evals_setup | evals_representatives | evals_checking | evals_reserve | evals_unused_checking | evals_unused_reserve |
|---|---|---|---|---|---|---|---|---|---|---|
| AQ-R | 0.05 | hotpot_iso_q15_7 | 640.0 | 584.6 | 315.0 | 42.5 | 67.2 | 160.0 | 55.4 | 0.0 |
| AQ-R | 0.05 | hotpot_q15_7 | 640.0 | 604.9 | 315.0 | 52.5 | 77.4 | 160.0 | 35.1 | 0.0 |
| AQ-R | 0.05 | math_granite | 1280.0 | 1262.4 | 640.0 | 67.5 | 234.9 | 320.0 | 17.6 | 0.0 |
| AQ-R | 0.05 | math_phi | 1280.0 | 1236.0 | 640.0 | 56.2 | 219.8 | 320.0 | 44.0 | 0.0 |
| AQ-R | 0.05 | math_q15_7 | 1280.0 | 1280.0 | 640.0 | 56.2 | 263.8 | 320.0 | 0.0 | 0.0 |
| AQ-R | 0.05 | math_q3_14 | 1280.0 | 1208.0 | 640.0 | 55.0 | 193.0 | 320.0 | 72.0 | 0.0 |
| AQ-R | 0.1 | hotpot_iso_q15_7 | 1280.0 | 1184.5 | 639.0 | 42.5 | 183.0 | 320.0 | 95.5 | 0.0 |
| AQ-R | 0.1 | hotpot_q15_7 | 1280.0 | 1226.0 | 639.0 | 55.0 | 212.1 | 320.0 | 54.0 | 0.0 |
| AQ-R | 0.1 | math_granite | 2560.0 | 2550.4 | 1280.0 | 68.8 | 561.6 | 640.0 | 9.6 | 0.0 |
| AQ-R | 0.1 | math_phi | 2560.0 | 2505.6 | 1280.0 | 55.0 | 530.6 | 640.0 | 54.4 | 0.0 |
| AQ-R | 0.1 | math_q15_7 | 2560.0 | 2560.0 | 1280.0 | 53.8 | 586.2 | 640.0 | 0.0 | 0.0 |
| AQ-R | 0.1 | math_q3_14 | 2560.0 | 2486.1 | 1280.0 | 55.0 | 511.1 | 640.0 | 74.0 | 0.0 |
| latsim-B | 0.05 | hotpot_iso_q15_7 | 640.0 | 584.6 | 315.0 | 42.5 | 67.2 | 160.0 | 55.4 | 0.0 |
| latsim-B | 0.05 | hotpot_q15_7 | 640.0 | 604.9 | 315.0 | 52.5 | 77.4 | 160.0 | 35.1 | 0.0 |
| latsim-B | 0.05 | math_granite | 1280.0 | 1262.4 | 640.0 | 67.5 | 234.9 | 320.0 | 17.6 | 0.0 |
| latsim-B | 0.05 | math_phi | 1280.0 | 1236.0 | 640.0 | 56.2 | 219.8 | 320.0 | 44.0 | 0.0 |
| latsim-B | 0.05 | math_q15_7 | 1280.0 | 1280.0 | 640.0 | 56.2 | 263.8 | 320.0 | 0.0 | 0.0 |
| latsim-B | 0.05 | math_q3_14 | 1280.0 | 1208.0 | 640.0 | 55.0 | 193.0 | 320.0 | 72.0 | 0.0 |
| latsim-B | 0.1 | hotpot_iso_q15_7 | 1280.0 | 1184.5 | 639.0 | 42.5 | 183.0 | 320.0 | 95.5 | 0.0 |
| latsim-B | 0.1 | hotpot_q15_7 | 1280.0 | 1226.0 | 639.0 | 55.0 | 212.1 | 320.0 | 54.0 | 0.0 |
| latsim-B | 0.1 | math_granite | 2560.0 | 2550.4 | 1280.0 | 68.8 | 561.6 | 640.0 | 9.6 | 0.0 |
| latsim-B | 0.1 | math_phi | 2560.0 | 2505.6 | 1280.0 | 55.0 | 530.6 | 640.0 | 54.4 | 0.0 |
| latsim-B | 0.1 | math_q15_7 | 2560.0 | 2560.0 | 1280.0 | 53.8 | 586.2 | 640.0 | 0.0 | 0.0 |
| latsim-B | 0.1 | math_q3_14 | 2560.0 | 2486.1 | 1280.0 | 53.8 | 512.3 | 640.0 | 74.0 | 0.0 |
| no reserve | 0.05 | hotpot_iso_q15_7 | 640.0 | 609.6 | 315.0 | 42.5 | 252.2 | 0.0 | 30.4 | 0.0 |
| no reserve | 0.05 | hotpot_q15_7 | 640.0 | 626.2 | 315.0 | 52.5 | 258.8 | 0.0 | 13.8 | 0.0 |
| no reserve | 0.05 | math_granite | 1280.0 | 1270.4 | 640.0 | 67.5 | 562.9 | 0.0 | 9.6 | 0.0 |
| no reserve | 0.05 | math_phi | 1280.0 | 1280.0 | 640.0 | 56.2 | 583.8 | 0.0 | 0.0 | 0.0 |
| no reserve | 0.05 | math_q15_7 | 1280.0 | 1280.0 | 640.0 | 56.2 | 583.8 | 0.0 | 0.0 | 0.0 |
| no reserve | 0.05 | math_q3_14 | 1280.0 | 1228.8 | 640.0 | 55.0 | 533.8 | 0.0 | 51.2 | 0.0 |
| no reserve | 0.1 | hotpot_iso_q15_7 | 1280.0 | 1241.6 | 639.0 | 42.5 | 560.1 | 0.0 | 38.4 | 0.0 |
| no reserve | 0.1 | hotpot_q15_7 | 1280.0 | 1269.5 | 639.0 | 55.0 | 575.5 | 0.0 | 10.6 | 0.0 |
| no reserve | 0.1 | math_granite | 2560.0 | 2560.0 | 1280.0 | 68.8 | 1211.2 | 0.0 | 0.0 | 0.0 |
| no reserve | 0.1 | math_phi | 2560.0 | 2560.0 | 1280.0 | 55.0 | 1225.0 | 0.0 | 0.0 | 0.0 |
| no reserve | 0.1 | math_q15_7 | 2560.0 | 2560.0 | 1280.0 | 53.8 | 1226.2 | 0.0 | 0.0 | 0.0 |
| no reserve | 0.1 | math_q3_14 | 2560.0 | 2528.0 | 1280.0 | 55.0 | 1193.0 | 0.0 | 32.0 | 0.0 |

Source: `results/v2/liu2/R2/steps.csv`

## Latency margin q

| setting | latsim-C | latsim-B |
|---|---|---|
| hotpot_iso_q15_7 | 0.1477 | 0.0824 |
| hotpot_q15_7 | 0.1468 | 0.0808 |
| math_granite | 0.1269 | 0.0642 |
| math_phi | 0.1325 | 0.0635 |
| math_q15_7 | 0.1259 | 0.0626 |
| math_q3_14 | 0.1508 | 0.0864 |

Source: `results/v2/liu2/R2/q_per_setting.csv`

## Caveats

- The reserve is spent on returned plans only; checking budget that AQ-L leaves unused stays unused.
- latsim's probes on the 64 timed problems are a profiling cost on top of the budget (round 1, E1/profiling_cost.csv).

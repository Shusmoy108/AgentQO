# L5: AQ-L against the baselines on three-objective hypervolume

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=bdc36f3e9cd0dd03bae2c90125745ce09ba3e06d tag=prereg-liu-L5-v1@bdc36f3e9cd0dd03bae2c90125745ce09ba3e06d

## Registered verdicts, 10%

**L5 holds against 12 of 12 comparators: overall claim allowed.**

| comparator | AQ-L | comparator's value | difference [95%] | L5 | wins / losses | settings also resampled |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | 0.9576 | 0.9090 | +0.0486 [+0.0372, +0.0598] | HOLDS | 104 / 16 | [+0.0224, +0.0761] |
| CC-Gittins 3obj | 0.9576 | 0.9179 | +0.0397 [+0.0298, +0.0498] | HOLDS | 101 / 18 | [+0.0190, +0.0618] |
| MALBO | 0.9576 | 0.6414 | +0.3162 [+0.2892, +0.3420] | HOLDS | 115 / 5 | [+0.2799, +0.3519] |
| SCOPE eps0.01 | 0.9576 | 0.5484 | +0.4092 [+0.3904, +0.4281] | HOLDS | 120 / 0 | [+0.3402, +0.4934] |
| SCOPE eps0.02 | 0.9576 | 0.5588 | +0.3989 [+0.3822, +0.4155] | HOLDS | 120 / 0 | [+0.3390, +0.4718] |
| SCOPE eps0.05 | 0.9576 | 0.5839 | +0.3737 [+0.3592, +0.3881] | HOLDS | 120 / 0 | [+0.3249, +0.4280] |
| LLMSelector | 0.9576 | 0.4988 | +0.4589 [+0.4330, +0.4834] | HOLDS | 120 / 0 | [+0.4195, +0.4977] |
| APE-k 3obj | 0.9576 | 0.9414 | +0.0162 [+0.0054, +0.0264] | HOLDS | 87 / 32 | [-0.0016, +0.0330] |
| random questions | 0.9576 | 0.9331 | +0.0245 [+0.0159, +0.0332] | HOLDS | 93 / 25 | [+0.0034, +0.0445] |
| EGE-SR 3obj | 0.9576 | 0.9413 | +0.0164 [+0.0068, +0.0254] | HOLDS | 85 / 34 | [+0.0006, +0.0304] |
| EGE-SH 3obj | 0.9576 | 0.9343 | +0.0233 [+0.0127, +0.0335] | HOLDS | 94 / 25 | [+0.0078, +0.0371] |
| CoPSI | 0.9576 | 0.8689 | +0.0888 [+0.0754, +0.1021] | HOLDS | 107 / 13 | [+0.0668, +0.1109] |

Source: `results/v2/liu3/L5/tests.csv`

## 5% (reported)

| comparator | AQ-L | comparator's value | difference [95%] | L5 | wins / losses | settings also resampled |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | 0.9468 | 0.8960 | +0.0508 [+0.0405, +0.0610] | HOLDS | 110 / 10 | [+0.0262, +0.0763] |
| CC-Gittins 3obj | 0.9468 | 0.9018 | +0.0450 [+0.0341, +0.0560] | HOLDS | 100 / 20 | [+0.0220, +0.0676] |
| MALBO | 0.9468 | 0.5488 | +0.3980 [+0.3730, +0.4215] | HOLDS | 119 / 1 | [+0.3477, +0.4469] |
| SCOPE eps0.01 | 0.9468 | 0.3293 | +0.6175 [+0.5761, +0.6591] | HOLDS | 120 / 0 | [+0.4415, +0.8026] |
| SCOPE eps0.02 | 0.9468 | 0.3312 | +0.6156 [+0.5738, +0.6577] | HOLDS | 120 / 0 | [+0.4382, +0.8023] |
| SCOPE eps0.05 | 0.9468 | 0.3392 | +0.6076 [+0.5655, +0.6502] | HOLDS | 120 / 0 | [+0.4323, +0.7963] |
| LLMSelector | 0.9468 | 0.3064 | +0.6404 [+0.5993, +0.6801] | HOLDS | 120 / 0 | [+0.4960, +0.8017] |
| APE-k 3obj | 0.9468 | 0.9289 | +0.0179 [+0.0072, +0.0281] | HOLDS | 81 / 39 | [-0.0060, +0.0425] |
| random questions | 0.9468 | 0.9137 | +0.0331 [+0.0214, +0.0448] | HOLDS | 95 / 24 | [+0.0061, +0.0593] |
| EGE-SR 3obj | 0.9468 | 0.9199 | +0.0269 [+0.0173, +0.0365] | HOLDS | 87 / 33 | [+0.0073, +0.0466] |
| EGE-SH 3obj | 0.9468 | 0.9052 | +0.0416 [+0.0315, +0.0516] | HOLDS | 90 / 30 | [+0.0207, +0.0629] |
| CoPSI | 0.9468 | 0.8603 | +0.0865 [+0.0710, +0.1016] | HOLDS | 103 / 17 | [+0.0484, +0.1208] |

Source: `results/v2/liu3/L5/tests.csv`

## By setting, hypervolume ratio, 10%

| method | hotpot_iso_q15_7 | hotpot_q15_7 | math_granite | math_phi | math_q15_7 | math_q3_14 |
|---|---|---|---|---|---|---|
| AQ-L | 0.898 | 0.961 | 0.960 | 0.992 | 0.946 | 0.990 |
| AgentQO (frozen) | 0.804 | 0.921 | 0.918 | 0.986 | 0.894 | 0.990 |
| CC-Gittins 2obj | 0.823 | 0.869 | 0.926 | 0.977 | 0.877 | 0.981 |
| CC-Gittins 3obj | 0.832 | 0.886 | 0.921 | 0.979 | 0.906 | 0.983 |
| MALBO | 0.549 | 0.635 | 0.649 | 0.637 | 0.673 | 0.707 |
| SCOPE eps0.01 | 0.591 | 0.629 | 0.595 | 0.507 | 0.565 | 0.405 |
| SCOPE eps0.02 | 0.591 | 0.626 | 0.597 | 0.527 | 0.572 | 0.440 |
| SCOPE eps0.05 | 0.591 | 0.655 | 0.600 | 0.549 | 0.593 | 0.517 |
| LLMSelector | 0.441 | 0.546 | 0.502 | 0.481 | 0.536 | 0.487 |
| APE-k 3obj | 0.900 | 0.916 | 0.926 | 0.985 | 0.932 | 0.990 |
| random questions | 0.904 | 0.910 | 0.921 | 0.981 | 0.894 | 0.988 |
| EGE-SR 3obj | 0.898 | 0.928 | 0.923 | 0.982 | 0.926 | 0.990 |
| EGE-SH 3obj | 0.883 | 0.919 | 0.929 | 0.968 | 0.918 | 0.989 |
| CoPSI | 0.835 | 0.867 | 0.902 | 0.870 | 0.840 | 0.900 |

Source: `results/v2/liu3/L5/by_setting.csv`

## By setting, hypervolume ratio, 5%

| method | hotpot_iso_q15_7 | hotpot_q15_7 | math_granite | math_phi | math_q15_7 | math_q3_14 |
|---|---|---|---|---|---|---|
| AQ-L | 0.861 | 0.957 | 0.956 | 0.990 | 0.927 | 0.990 |
| AgentQO (frozen) | 0.800 | 0.914 | 0.910 | 0.985 | 0.884 | 0.987 |
| CC-Gittins 2obj | 0.808 | 0.855 | 0.895 | 0.968 | 0.870 | 0.980 |
| CC-Gittins 3obj | 0.818 | 0.875 | 0.893 | 0.972 | 0.872 | 0.981 |
| MALBO | 0.386 | 0.510 | 0.578 | 0.576 | 0.620 | 0.622 |
| SCOPE eps0.01 | 0.000 | 0.000 | 0.593 | 0.462 | 0.562 | 0.359 |
| SCOPE eps0.02 | 0.000 | 0.000 | 0.597 | 0.465 | 0.568 | 0.358 |
| SCOPE eps0.05 | 0.000 | 0.000 | 0.597 | 0.472 | 0.574 | 0.392 |
| LLMSelector | 0.000 | 0.000 | 0.468 | 0.440 | 0.474 | 0.455 |
| APE-k 3obj | 0.874 | 0.891 | 0.910 | 0.977 | 0.934 | 0.987 |
| random questions | 0.877 | 0.875 | 0.905 | 0.964 | 0.884 | 0.977 |
| EGE-SR 3obj | 0.861 | 0.900 | 0.901 | 0.963 | 0.914 | 0.981 |
| EGE-SH 3obj | 0.847 | 0.900 | 0.906 | 0.908 | 0.910 | 0.961 |
| CoPSI | 0.854 | 0.886 | 0.872 | 0.870 | 0.785 | 0.894 |

Source: `results/v2/liu3/L5/by_setting.csv`

## Leave one setting out, 10%

| comparator | hotpot_iso_q15_7 | hotpot_q15_7 | math_granite | math_phi | math_q15_7 | math_q3_14 |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | holds | holds | holds | holds | holds | holds |
| CC-Gittins 3obj | holds | holds | holds | holds | holds | holds |
| MALBO | holds | holds | holds | holds | holds | holds |
| SCOPE eps0.01 | holds | holds | holds | holds | holds | holds |
| SCOPE eps0.02 | holds | holds | holds | holds | holds | holds |
| SCOPE eps0.05 | holds | holds | holds | holds | holds | holds |
| LLMSelector | holds | holds | holds | holds | holds | holds |
| APE-k 3obj | holds | fails | holds | holds | holds | holds |
| random questions | holds | holds | holds | holds | holds | holds |
| EGE-SR 3obj | holds | holds | holds | holds | holds | holds |
| EGE-SH 3obj | holds | holds | holds | holds | holds | holds |
| CoPSI | holds | holds | holds | holds | holds | holds |

Source: `results/v2/liu3/L5/leave_one_out.csv`

## Front pairs recovered and evaluations used (means)

| budget | method | hv3_ratio | front_recovered | evaluations | returned | with_estimate | pairs | empty |
|---|---|---|---|---|---|---|---|---|
| 0.05 | APE-k 3obj | 0.929 | 0.294 | 1066.667 | 9.100 | 9.100 | 9.658 | 0 |
| 0.05 | AQ-L | 0.947 | 0.352 | 1049.183 | 6.900 | 6.900 | 9.358 | 0 |
| 0.05 | AgentQO (frozen) | 0.913 | 0.278 | 1066.667 | 5.267 | 5.267 | 6.583 | 0 |
| 0.05 | CC-Gittins 2obj | 0.896 | 0.202 | 997.400 | 4.233 | 4.233 | 5.642 | 0 |
| 0.05 | CC-Gittins 3obj | 0.902 | 0.229 | 1066.667 | 5.817 | 5.817 | 6.583 | 0 |
| 0.05 | CoPSI | 0.860 | 0.204 | 293.575 | 17.267 | 17.267 | 5.317 | 0 |
| 0.05 | EGE-SH 3obj | 0.905 | 0.261 | 1066.667 | 8.375 | 8.375 | 8.383 | 0 |
| 0.05 | EGE-SR 3obj | 0.920 | 0.257 | 1066.667 | 7.567 | 7.567 | 8.242 | 0 |
| 0.05 | LLMSelector | 0.306 | 0.026 | 800.000 | 1.625 | 1.292 | 1.583 | 40 |
| 0.05 | MALBO | 0.549 | 0.048 | 933.333 | 1.992 | 1.992 | 2.900 | 0 |
| 0.05 | SCOPE eps0.01 | 0.329 | 0.061 | 1066.667 | 3.050 | 0.992 | 1.883 | 40 |
| 0.05 | SCOPE eps0.02 | 0.331 | 0.058 | 1066.667 | 2.858 | 1.092 | 1.950 | 40 |
| 0.05 | SCOPE eps0.05 | 0.339 | 0.053 | 1066.667 | 2.667 | 1.217 | 2.000 | 40 |
| 0.05 | random questions | 0.914 | 0.242 | 1066.667 | 4.750 | 4.750 | 6.450 | 0 |
| 0.1 | APE-k 3obj | 0.941 | 0.351 | 2133.333 | 10.758 | 10.758 | 11.058 | 0 |
| 0.1 | AQ-L | 0.958 | 0.368 | 2119.842 | 7.458 | 7.458 | 10.000 | 0 |
| 0.1 | AgentQO (frozen) | 0.919 | 0.294 | 2133.333 | 5.592 | 5.592 | 7.008 | 0 |
| 0.1 | CC-Gittins 2obj | 0.909 | 0.229 | 1911.167 | 4.933 | 4.933 | 6.375 | 0 |
| 0.1 | CC-Gittins 3obj | 0.918 | 0.281 | 2133.333 | 6.775 | 6.775 | 7.617 | 0 |
| 0.1 | CoPSI | 0.869 | 0.202 | 454.125 | 13.142 | 13.142 | 5.358 | 0 |
| 0.1 | EGE-SH 3obj | 0.934 | 0.320 | 2133.333 | 10.233 | 10.233 | 10.308 | 0 |
| 0.1 | EGE-SR 3obj | 0.941 | 0.337 | 2133.333 | 9.758 | 9.758 | 10.300 | 0 |
| 0.1 | LLMSelector | 0.499 | 0.057 | 2000.000 | 2.608 | 2.608 | 2.933 | 0 |
| 0.1 | MALBO | 0.641 | 0.091 | 2000.000 | 3.317 | 3.317 | 4.392 | 0 |
| 0.1 | SCOPE eps0.01 | 0.548 | 0.116 | 2133.333 | 12.825 | 2.225 | 3.483 | 0 |
| 0.1 | SCOPE eps0.02 | 0.559 | 0.102 | 2133.333 | 10.733 | 2.442 | 3.358 | 0 |
| 0.1 | SCOPE eps0.05 | 0.584 | 0.106 | 2133.333 | 9.817 | 3.017 | 3.867 | 0 |
| 0.1 | random questions | 0.933 | 0.287 | 2133.333 | 5.900 | 5.900 | 7.808 | 0 |

Source: `results/v2/liu3/L5/coverage.csv`

## Every comparator pair kept (no pruning), 10%

| comparator | AQ-L | comparator's value | difference [95%] | L5 | wins / losses | settings also resampled |
|---|---|---|---|---|---|---|
| CC-Gittins 2obj | 0.9576 | 0.9130 | +0.0447 [+0.0335, +0.0557] | HOLDS | 101 / 19 | [+0.0198, +0.0709] |
| CC-Gittins 3obj | 0.9576 | 0.9254 | +0.0322 [+0.0229, +0.0419] | HOLDS | 96 / 24 | [+0.0137, +0.0530] |
| MALBO | 0.9576 | 0.6460 | +0.3116 [+0.2847, +0.3372] | HOLDS | 115 / 5 | [+0.2758, +0.3475] |
| SCOPE eps0.01 | 0.9576 | 0.5503 | +0.4074 [+0.3888, +0.4260] | HOLDS | 120 / 0 | [+0.3392, +0.4909] |
| SCOPE eps0.02 | 0.9576 | 0.5593 | +0.3983 [+0.3817, +0.4150] | HOLDS | 120 / 0 | [+0.3386, +0.4715] |
| SCOPE eps0.05 | 0.9576 | 0.5862 | +0.3715 [+0.3572, +0.3854] | HOLDS | 120 / 0 | [+0.3238, +0.4252] |
| LLMSelector | 0.9576 | 0.5043 | +0.4533 [+0.4277, +0.4775] | HOLDS | 120 / 0 | [+0.4133, +0.4935] |
| APE-k 3obj | 0.9576 | 0.9479 | +0.0098 [-0.0006, +0.0197] | fails | 79 / 41 | [-0.0065, +0.0247] |
| random questions | 0.9576 | 0.9356 | +0.0220 [+0.0135, +0.0305] | HOLDS | 92 / 28 | [+0.0024, +0.0406] |
| EGE-SR 3obj | 0.9576 | 0.9476 | +0.0100 [+0.0007, +0.0187] | HOLDS | 76 / 44 | [-0.0045, +0.0221] |
| EGE-SH 3obj | 0.9576 | 0.9410 | +0.0166 [+0.0063, +0.0265] | HOLDS | 84 / 36 | [+0.0026, +0.0293] |
| CoPSI | 0.9576 | 0.9244 | +0.0332 [+0.0229, +0.0437] | HOLDS | 77 / 43 | [+0.0079, +0.0598] |

Source: `results/v2/liu3/L5/tests_unpruned.csv`


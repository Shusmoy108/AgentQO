# Dry run: math_q15_7, seed 0, budget 10% = 2560 cells (selection only; new-problem scoring off)

Reference all-large: `all_large`. tau = 1.34 points. Differences are paired, plan minus all-large, in points.

## AQ-full (control)

x = 300, m = 282: frozen AgentQO at 2260 cells, all-large on the first 282 problems; cells used 2542 of 2560.

| front plan | n | measured acc | measured cost (USD) | diff vs all-large | passes |
|---|---|---|---|---|---|
| `all_small` | 282 | 0.489 | 0.000324 | -34.04 | False |
| `only_step_2` | 282 | 0.504 | 0.001018 | -32.62 | False |
| `only_planner` | 282 | 0.521 | 0.001175 | -30.85 | False |
| `only_aggregator` | 282 | 0.631 | 0.001274 | -19.86 | False |
| `step_2+aggregator` | 282 | 0.656 | 0.001916 | -17.38 | False |
| `only_verifier` | 116 | 0.819 | 0.002395 | -1.72 | False |

**AQ-full pick:** `all_large`

## AQ-split (treatment)

Split: |A| = 200, |B| = 200 (disjoint; seeded). Phase A: x = 175, m = 170, frozen AgentQO at 1361 cells; cells used 1531 of 1536.

| phase-A front plan | n | measured acc | measured cost (USD) | diff vs all-large | in S |
|---|---|---|---|---|---|
| `all_small` | 170 | 0.494 | 0.000330 | -32.35 | False |
| `only_aggregator` | 170 | 0.606 | 0.001231 | -21.18 | False |
| `step_2+aggregator` | 44 | 0.636 | 0.001936 | -9.09 | False |
| `only_verifier` | 170 | 0.800 | 0.002438 | -1.76 | False |
| `step_1+verifier` | 68 | 0.853 | 0.002977 | +5.88 | True |

Shortlist S (1, cheapest first): `step_1+verifier`

R = min(ceil(200/25), floor(0.4 x 2560 / (25 x 2))) = 8, fixed before reading B.

### Race on B

Round 1 (25 B problems):

| plan | mean diff | 95% low | 95% high | dropped |
|---|---|---|---|---|
| `step_1+verifier` | -16.00 | -34.53 | +2.53 | False |

alive: `step_1+verifier`; early stop: False

Round 2 (50 B problems):

| plan | mean diff | 95% low | 95% high | dropped |
|---|---|---|---|---|
| `step_1+verifier` | -16.00 | -30.12 | -1.88 | True |

alive: ; early stop: False

Stop: all dropped. Cells: phase A 1531 (cap 1536), phase B 100 (cap 1024), total 1631 of 2560.

**AQ-split pick:** `all_large`


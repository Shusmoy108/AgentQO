# GPU count correction (fairness log 183-185), node outputs only

Post-hoc correction to entry 177: on "separate", the cost model charged every plan 2 GPUs (GPUS_RESERVED); a one-model
plan needs 1. New option gpus="needed" (separate: distinct models the plan uses; shared/MPS: 1); "reserved" stays the
default and is unchanged (unit test tests/test_v2_cost_model.py::test_gpus_reserved_vs_needed; 11/11 pass on the node).
"needed" is primary. All runs on agentqo-test; W1 at ee4c0481d, P6 at 887961fc2.

## 1. W1, joint vs separate-GPU front (scripts/v2/w1_gpu_front.py --gpus needed; w1_gpu_front_gpusneeded.csv)

| setting | shared pairs on front, needed (old) | of which mixed (both models), needed | HV separate-only / joint, needed (old) |
|---|---|---|---|
| hotpot_iso_q15_7 | 1 (2) | 0 | 0.951 (0.729) |
| hotpot_q15_7 | 3 (3) | 1 | 0.990 (0.767) |
| math_granite | 4 (4) | 2 | 0.974 (0.771) |
| math_phi | 3 (3) | 1 | 0.993 (0.823) |
| math_q15_7 | 5 (5) | 3 | 0.987 (0.810) |
| math_q3_14 | 7 (7) | 5 | 0.989 (0.891) |

Joint front differs from the separate-GPU front: 6 of 6 (old 6 of 6); with a mixed plan's shared pair on it: 5 of 6
(all but hotpot_iso_q15_7). The separate-only front now keeps 95.1-99.3% of the joint HV (old 72.9-89.1%): the old gap was
mostly the doubled cost of one-model plans.

## 2. Paper numbers from GPU-time costs (P6 cost_report.py and pareto.py, 10 settings; scripts/v2/p6_gpusneeded.py)

Reproduction check first: reserved mode reproduced all 182 saved P6 output files byte for byte. Then needed mode.

| claim (paper) | old (reserved) | new (needed) | sentence still holds |
|---|---|---|---|
| joint plan+placement beats plan-then-placement (A2 HV strictly higher), "10 of 10 settings" (results:68, intro:38) | 10 of 10 | 10 of 10 | yes |
| A2 accuracy gap "up to 21.5 points on math (Qwen 3B/14B; 16 with Qwen 1.5B/7B)" | math_q3_14 0.215, math_q15_7 0.160 | math_q15_7 0.340, math_q3_14 0.215, math_granite 0.222, math_phi 0.205 | NO: the math maximum becomes 34.0 (Qwen 1.5B/7B) |
| A2 gap "36 on the 10-agent workflow" | 0.360 | 0.380 | NO: 38 |
| best plan changed with the placement (H3a), "9 of 10" | 9 of 10 | 9 of 10 (same picks in all 10) | yes |
| best plan under API pricing differs from GPU-time pricing (H4a), "10 of 10" | 10 of 10 | 10 of 10 (the GPU-priced picks change in 10 of 10) | yes |
| pareto_estimated variant (latsim accuracy estimates; not quoted in the paper) | A2 10/10, H3a 10/10, H4a 10/10, max gap 0.340 | A2 10/10, H3a 10/10, H4a 10/10, max gap 0.340 | - |

Other uses of GPUS_RESERVED: the A3 Kendall tau (GPU-time vs cost units) is not in the paper; W7's profiling GPU-hours count
the GPUs actually held during measurement (a spend, not a deployment cost) and are not recomputed.

## 3. Token-pricing check: single-model shared pairs (w1_single_model_p95_gpusneeded.csv)

| setting | plan | p95 separate mean [min, max] | shared mean [min, max] | separate - shared | repeat ranges overlap |
|---|---|---|---|---|---|
| hotpot_iso_q15_7 | all_small | 1.110 [0.891, 1.328] | 1.009 [1.006, 1.013] | +0.100 | yes |
| hotpot_iso_q15_7 | all_large | 1.572 [1.562, 1.582] | 1.623 [1.549, 1.698] | -0.051 | yes |
| hotpot_q15_7 | all_small | 1.270 [1.019, 1.521] | 1.266 [0.943, 1.589] | +0.004 | yes |
| hotpot_q15_7 | all_large | 1.896 [1.893, 1.898] | 1.850 [1.843, 1.856] | +0.046 | no |
| math_granite | all_small | 3.950 [3.883, 4.016] | 3.373 [3.344, 3.402] | +0.577 | no |
| math_granite | all_large | 7.091 [7.074, 7.109] | 7.039 [6.701, 7.377] | +0.052 | yes |
| math_phi | all_small | 5.373 [5.358, 5.387] | 5.289 [5.199, 5.379] | +0.084 | yes |
| math_phi | all_large | 14.278 [14.166, 14.391] | 14.272 [14.256, 14.288] | +0.006 | yes |
| math_q15_7 | all_small | 2.561 [2.502, 2.619] | 2.523 [2.289, 2.758] | +0.037 | yes |
| math_q15_7 | all_large | 5.085 [5.011, 5.160] | 4.987 [4.884, 5.089] | +0.099 | yes |
| math_q3_14 | all_small | 2.937 [2.750, 3.124] | 2.795 [2.697, 2.893] | +0.142 | yes |
| math_q3_14 | all_large | 10.103 [9.971, 10.235] | 10.053 [9.733, 10.372] | +0.050 | yes |

The 7 single-model shared pairs on the token-priced front (all_small in 6 settings, all_large on math_granite): 6 lie inside
repeat noise (ranges overlap); math_granite all_small does not (shared 0.58 s, 15%, faster, ranges apart). Two repeats per
cell only.

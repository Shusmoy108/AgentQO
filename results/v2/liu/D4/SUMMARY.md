# D4: paper numbers that use math_tiers 'separate' predictions

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c7b50218d9e60b9b3cf5ecce6e3636516bd45bf4 tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

latsim's 'separate' for three models means three GPUs; it was never timed.

| paper number | cells | as printed | without math_tiers | math_tiers alone | source |
|---|---|---|---|---|---|
| S4, registered joint search against plan-first (W/T/L) | 55 | 7/22/26 | 7/19/24 | 0/3/2 | results/search/s4_paired_cells.csv |

Source: `results/v2/liu/D4/s4_without_math_tiers.csv`

S4b's primary counts in the paper (9/18/6 and 23/8/2) cover 4 two-model settings, so they do not change; only its secondary all-data table (not in the paper) contains math_tiers. HB2 and the 938 pairs use math_tiers on the shared GPU only (measured). A2, H3a, H4a, DEP and DEP2 do not contain math_tiers.

## Measured share of the separate-GPU p95 in S4, per setting

| setting | separate |
|---|---|
| complex_q15_7 | 0/1024 |
| hotpot_granite | all measured or all predicted: predicted |
| hotpot_iso_granite | all measured or all predicted: predicted |
| hotpot_iso_q15_7 | all measured or all predicted: measured |
| hotpot_phi | all measured or all predicted: predicted |
| hotpot_q15_7 | all measured or all predicted: measured |
| math_granite | all measured or all predicted: measured |
| math_phi | all measured or all predicted: measured |
| math_q15_7 | all measured or all predicted: measured |
| math_q3_14 | all measured or all predicted: measured |
| math_tiers | 0/729 |

Source: `results/v2/liu/D4/s4_latency_sources.csv`


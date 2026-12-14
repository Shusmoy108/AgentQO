# S4b results (prereg/s4b_plan_latsim_v1.md, tag prereg-s4b-v1)

Search code: commit 5572a92e388d63d1449fa6a64cf50db40ed1966a (git worktree, unedited); reproduction gate: PASS: job_s4_redesign at 5572a92e388d63d1449fa6a64cf50db40ed1966a vs results/search/exploratory/s4_redesign_plans_only.csv: 235346 vs 235346 bytes, identical

Cells: one per distinct (setting, load K, B); W/T/L by the S4 rule (tau 0.0134, 95% t CI over 30 seeds). Sign test: two-sided exact, on the non-tied distinct cells. The 60-cell (55-cell for K = 16) count is the S4-style count, includes duplicates, for comparability only. Cells at different loads score the same search runs, so they are not independent; the sign test over cells is approximate; read the verdict with the per-setting W/T/L.

## PRIMARY data (X1b loads, partly simulated truth)

| comparison | distinct cells W/T/L | sign test p (non-ties) | verdict | S4-style count W/T/L (includes duplicates, for comparability only) |
|---|---|---|---|---|
| L vs P (PRIMARY) | 9/18/6 | 0.6072 | NOT HELD | 15/39/6 |
| L vs J | 23/8/2 | 0.0000 | HOLDS | 46/12/2 |

Per setting (distinct cells), L vs P and L vs J:

| setting | L vs P W/T/L | L vs J W/T/L |
|---|---|---|
| hotpot_q15_7 | 3/3/0 | 6/0/0 |
| math_granite | 0/9/0 | 6/3/0 |
| math_phi | 6/3/0 | 9/0/0 |
| math_q15_7 | 0/3/6 | 2/5/2 |

## Secondary, timed only (points X1b timed)

| comparison | distinct cells W/T/L | sign test p (non-ties) | verdict | S4-style count W/T/L (includes duplicates, for comparability only) |
|---|---|---|---|---|
| L vs P | 15/12/6 | 0.0784 | NOT HELD | 30/24/6 |
| L vs J | 26/4/3 | 0.0000 | HOLDS | 51/6/3 |

Per setting (distinct cells), L vs P and L vs J:

| setting | L vs P W/T/L | L vs J W/T/L |
|---|---|---|
| hotpot_q15_7 | 6/0/0 | 6/0/0 |
| math_granite | 3/6/0 | 6/3/0 |
| math_phi | 6/3/0 | 9/0/0 |
| math_q15_7 | 0/3/6 | 5/1/3 |

## Secondary, ALL data (not independent of the exploratory result): 11 settings at K = 16 (S4 truth) + PRIMARY

| comparison | distinct cells W/T/L | sign test p (non-ties) | verdict | S4-style count W/T/L (includes duplicates, for comparability only) |
|---|---|---|---|---|
| L vs P | 18/35/12 | 0.3616 | NOT HELD | 32/71/12 |
| L vs J | 39/20/6 | 0.0000 | HOLDS | 85/24/6 |

Per setting (distinct cells), L vs P and L vs J:

| setting | L vs P W/T/L | L vs J W/T/L |
|---|---|---|
| complex_q15_7 | 4/1/0 | 0/5/0 |
| hotpot_granite | 1/0/1 | 1/0/1 |
| hotpot_iso_granite | 1/1/0 | 1/0/1 |
| hotpot_iso_q15_7 | 0/1/1 | 1/0/1 |
| hotpot_phi | 0/1/1 | 2/0/0 |
| hotpot_q15_7 | 4/4/0 | 8/0/0 |
| math_granite | 0/12/0 | 8/4/0 |
| math_phi | 8/4/0 | 12/0/0 |
| math_q15_7 | 0/4/8 | 4/5/3 |
| math_q3_14 | 0/3/0 | 1/2/0 |
| math_tiers | 0/4/1 | 1/4/0 |

## Fraction of each arm's front (non-dominated scored points, PRIMARY truth) that X1b timed (mean over cells and seeds)

| arm | K = 4 | K = 8 | K = 32 |
|---|---|---|---|
| J | 0.376 | 0.382 | 0.382 |
| L | 0.679 | 0.648 | 0.670 |
| P | 0.517 | 0.494 | 0.522 |

# Before the tag prereg-liu2-v1

Written 2026-12-29 (Chicago). No outcome of this round has been computed: no calibration factor, no latsim-C error, no AQ-R run on a real table. Read from real data so far: which P5 runs exist, and that they used the same 64 problems as the probe tokens.

## 1. Calibration groups for latsim-C

One run = one plan, placement, K and repeat. Every P5 load counts (K = 1, 16, 32), because all of them are latsim's fit data.

| workflow family | separate | shared | shared_mps | settings that use it |
|---|---|---|---|---|
| math chain | 81 | 81 | 63 | math_q15_7, math_q3_14, math_granite, math_phi, math_tiers |
| HotpotQA two-hop chain | 12 | 12 | 0 | hotpot_q15_7, hotpot_iso_q15_7 |
| 10-agent workflow | 0, uses the placement median | 0, same | 0, same | complex_q15_7 |
| coding chain | 0, uses the placement median | 0, same | 0, same | none timed |

- The math runs are 63 (K = 1, 16, 32) of math_q15_7 and 6 each of math_q3_14, math_granite and math_phi per placement, so the factor leans on one model pair.
- The shared HotpotQA runs are all_small and all_large only. They say nothing about two busy models.

## 2. Unit tests (toy cases; `tests/test_liu2.py`)

Node, final code: **31 of 31 pass**; round 1's 41 also pass.

| required test | result |
|---|---|
| (a) latsim-C with every factor 1 equals latsim-B | pass |
| (b) AQ-R with reserve 0, m near 0 and latsim-B equals AQ-U | pass: same pairs, same evaluations, and the same deployment in all 25 (floor, ceiling) cells for 6 seeds. The two bounds are different formulas (exact beta quantile, normal approximation) and differ by up to 0.0006 there |
| (c) the bound tends to the plain binomial bound as m goes to 0, and to mu as m grows | pass; "plain binomial bound" = 5% quantile of Beta(x, n - x) |
| (d) estimates + checking + reserve = the budget, to the evaluation | pass (12 cases, counting unused evaluations; and exactly the whole budget when no candidate runs out) |
| (e) the reserve never evaluates a (plan, problem) twice | pass (12 cases) |

Repository suite on the node: every other test passes except `tests/test_cache.py::test_thread_pool_speedup`, the timing test that also failed in round 1 and does not touch this code.

## 3. One interpretation to read: which plans fit m

The text fits m on "the method's own measured plans". The surrogate estimate mu is built from the setup plans' own results, so for them mu equals x/n by construction (unit test). Counting them would pull m to its upper bound and make AQ-R trust the surrogate without evidence. **They are left out of the fit.** The m that results when they are counted is reported beside it (`R2/fitted_m.csv`), without deployments.

Other choices are in fairness log 224, with whom each favors.

## 4. Known before any run

latsim-C's factor is one constant per (family, placement). It cannot change which front is chosen inside one (setting, placement, K) group, so its HB2 fronts equal latsim-B's by construction. Only the share of plans slower than predicted can change.

## 5. Estimated node time

| run | CPU hours | node hours |
|---|---|---|
| R1 | under 0.1 | under 0.1 |
| R2 | about 0.6, mostly reading the baselines' evaluation logs | about 0.1 |
| R3 | under 0.2 | under 0.1 |

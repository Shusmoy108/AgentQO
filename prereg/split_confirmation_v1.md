### Registration: split confirmation (HS1) and selection bias (HS1-B)

**Frozen AgentQO.** `agentqo/baselines/agentqo_method.py` with `prereg/agentqo_frozen_config.yaml` at commit
680d17b7e8a94dd8144d621e92b0d69a1284b4e4 (tag `prereg-baselines-v1`), unmodified; the new code wraps it. The existing
`split_confirm` function in that file is not used.
**Settings.** Primary: the 9 settings with complete new-problem data (Step 0): math_q15_7, math_phi, math_granite,
math_tiers, complex_q15_7, math500_q15_7, code_c15_7, hotpot_q15_7, hotpot_iso_q15_7. Registered secondary subset: the
same analyses on the 7 settings without hotpot_q15_7 and hotpot_iso_q15_7.
**Seeds.** The 20 seeds of the baseline batch (0-19). The seed fixes the A/B split, the order of problems in B, and all
randomness in both arms.
**Budgets.** The same budget levels and the same budget machinery as the baseline batch (singles plus pairs ≤ 50% of
budget, paired problem subsets): 1%, 5%, 10% and 30% of the exhaustive plan × eval-problem cells. **The primary level is
10%.**
**Reference plan.** All-large: every agent at the tier `large`, in every setting (in math_tiers, Qwen2.5-7B; the
registered HB3 definition and the SCOPE adapter's reference). Computed before registration from the derived tables: math_tiers all-7B = 0.815 (eval) / 0.845 (new); all-14B = 0.875 (eval) / 0.865 (new). The v3 paper's '3 tiers, Large' value (0.875) is all-14B. "All-large" below means this reference plan. Its measurements count
toward the budget in both arms. Frozen AgentQO runs at budget B − x, where x is the smallest multiple of 25 such that the
returned front's largest number of measured problems m is ≤ x; all-large is measured on the first m problems of
AgentQO's seeded problem order and charged. The same applies in phase A, with 0.6B in place of B. In phase B, all-large's
cells come from the 40% race budget. Budget levels at which all-large cannot be measured on the needed problems (e.g.,
1%) are reported as not applicable: a (setting, level) is not applicable if, for any of its 20 seeds, in either arm, no
x gives a non-empty front. Not applicable, from the eval data before any result: code_c15_7 at 1% (phase A, all 20 seeds); every other (setting, level) is applicable.
**Costs.** Selection (the AQ-full pick, the shortlist, "cheapest" in the race and the step-4 pick) ranks plans by their
measured mean cost on the problems on which they were measured. Equal cost: the plan that comes first in the replay
table's row order (plans sorted by name). Scoring uses each plan's mean cost on the new problems, for the pick, all-small
and all-large.
**Margin.** τ = 1.34 points, from two exact repeats.
**Pricing.** API pricing as in the paper (`configs/v2_prices.yaml`, the replay tables' `cost_usd`).
**Data separation.** Selection reads only `<setting>_eval.parquet`; new-problem data (`<setting>_new.parquet`, and the
X2, X2_vmB, X8, X9_vmB and X11 folders) is opened only for final scoring. Both files are derived from the replay tables,
with row counts and checksums recorded (results/split_confirmation/tables/MANIFEST.csv). A unit test fails if any
selection code path opens a new-problem file.

**Arm AQ-full (control).** Frozen AgentQO on the full evaluation set at budget B. Its *pick* is the cheapest plan on the
returned verified front whose measured accuracy is ≥ all-large's measured accuracy − τ, both measured on the same
problems. If none qualifies, the pick is all-large.

**Arm AQ-split (treatment).**
1. Split the evaluation problems 50/50 at random by problem ID (seeded) into halves A and B.
2. Run frozen AgentQO on A with at most 60% of B. The shortlist S is up to k = 5 of the cheapest front plans that pass
   the AQ-full pick rule on A. Fix the maximum number of race rounds R = min(⌈|B|/25⌉, ⌊0.4·Budget / (25·(|S|+1))⌋)
   from |B| and the 40% cap, *before* looking at any outcome in B. If R = 0, the pick is all-large.
3. On B, run a paired race between the plans in S and all-large, in batches of 25 problems in the seeded order, using at
   most 40% of B. Use AgentQO's existing paired 95% interval.
   - Drop a plan when the upper bound of its paired difference against all-large is below −τ.
   - Stop early if the cheapest surviving plan's lower bound is ≥ −τ.
   - Otherwise run until R rounds, B or the cap is used up.
4. The pick is the cheapest surviving plan whose paired mean difference against all-large, over the B problems used, is
   ≥ −τ. If none qualifies, the pick is all-large.

Every cell measured in either phase is charged. Unused budget is not carried between phases. A and B are disjoint, so no
cell is shared across them.
*Expected behavior, stated in advance:* with 100–360 problems in B, the early-stop condition will rarely trigger, so most
picks will come from the mean rule in step 4.

**Scoring (new problems only).** For each (setting, seed, budget, arm):
- *Failure*: the pick's new-problem accuracy is more than τ below all-large's new-problem accuracy.
- *Extra-cost share*: (pick cost − all-small cost) / (all-large cost − all-small cost).

**HS1 (primary). Holds if both parts pass at the 10% budget:**
- **HS1a (safety):** AQ-split's failure rate is lower than AQ-full's. The test is paired over (setting, seed), with an
  exact McNemar test at p < 0.05, two-sided.
- **HS1b (still cheap):** AQ-split's median extra-cost share is ≤ 60%.

**HS1-B (secondary): selection bias, the prediction of Proposition 1.** For every (setting, seed) at the 10% budget, take
each plan π in the AQ-split shortlist S and compute three paired differences against all-large:
- Δ̂_A(π), on the A problems on which π was measured;
- Δ̂_B(π), on ALL of B (this is analysis only: read from the existing matrix and not charged to any arm);
- Δ̂_new(π), on the new problems.

Let bias_A = mean(Δ̂_A − Δ̂_new) and bias_B = mean(Δ̂_B − Δ̂_new), pooled over all (setting, seed, π). Compute 95%
intervals with a cluster bootstrap that resamples (setting, seed) units, 10,000 resamples. **HS1-B holds if** the bias_A
interval lies entirely above 0 **and** the bias_B interval contains 0.
*Known risk, stated in advance:* if the new problems differ in difficulty from the evaluation problems (all-large rose
from 0.650 on the 300 eval problems to 0.740 on the 200 new MATH-500 problems, computed from the tables), bias_B can be nonzero for that reason. We also report HS1-B with MATH-500
excluded, as a secondary analysis.

**Other secondaries (registered, reported whatever the outcome).**
- **HS1c:** HS1a and HS1b at every other budget level.
- **HS1d:** per-setting failure rates for both arms. AQ-split is not worse than AQ-full by more than 2 of 20 seeds in any
  setting.
- **HS1e:** the mean signed gap to all-large on new problems for each arm, with paired 95% bootstrap intervals.
- **HS1f:** hypervolume retention on new problems of each arm's verified front (accuracy-cost). AQ-split ≥ AQ-full − 0.01.
- **HS1g:** bias_A and bias_B for AQ-full's front plans, comparing their full-evaluation estimates against new problems.
- Every registered analysis is also reported on the 7-setting subset.
- HS1a/b and HS1-B on math_tiers with all-14B (`xl`) as the reference.

**Exploratory (labeled as such).** Any other analysis.

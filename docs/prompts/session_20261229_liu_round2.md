Round 2 (FINAL design iteration on these tables): calibrated latsim and confirmed, cautious deployment. Node cc@129.114.109.73 only; CPU only; no model calls. First save this prompt verbatim to docs/prompts/session_20261229_liu_round2.md and commit it.

Same RULES as docs/prompts/session_20261229_liu_experiments.md (node only, branch baselines-icml, never main, never force-push, no AI attribution in any commit, frozen and registered code and outputs untouched, fairness log before results, delete nothing, single-threaded jobs, seeds 0-19, one-CPU-hour cap). New code in new modules, new outputs in results/v2/liu2/.

STRICT ORDER
1. Implement and unit-test on toy cases only.
2. Commit prereg/liu_round2_v1.md (registration below; fill only bracketed items), tag prereg-liu2-v1, push commit and tag, with results/v2/liu2/PRE_TAG.md (unit tests, node-hour estimates, the calibration groups found). Analysis scripts refuse to run unless HEAD contains the tag. Tag deadline: Dec 31 18:00 Chicago time; if missed, stop and report.
3. Run R1, then R2, then R3. Push after each (summary line in results/v2/liu2/PROGRESS.md with the commit hash).
4. Final report results/v2/liu2/LIU2_<date>.md: registered verdicts first, then main numbers, then "What the paper must change". Provenance rows, fairness log, STATUS, sync and backup lists, copy back with sha256, push. Stop all runs by Jan 3 12:00.

--- BEGIN REGISTRATION (prereg/liu_round2_v1.md) ---
# Registration: round 2, the final design iteration (prereg-liu2-v1)

Disclosure. Designed after every result of prereg-liu-v1 was seen (results/v2/liu/LIU_20261229.md): latsim-B is within 10% for 47.6% of the 908 pairs and over-predicts by 10% on average; AQ-U meets the requirement in 99.4% of deployments but falls back to all-large in 49.7% and costs about 5% more than SCOPE; cheap plans pass non-inferiority in 2 of 9 settings. This is declared the last design iteration on these tables: whatever it gives is reported, together with every earlier iteration (frozen AgentQO, AQ-L, AQ-L-LCB, AQ-U), and no further variant will be designed on these data for this paper.

## R1 latsim-C: bias calibration on fit data only (REGISTERED: L4)
latsim-C = latsim-B prediction x c_g, where c_g is the median of measured p95 / latsim-B predicted p95 over the P5 whole-plan runs (fit data; never X1 or X1b) in calibration group g = (workflow family, placement). [Groups found and their P5 run counts.] A group with fewer than 10 P5 runs uses the median over all P5 runs of that placement. No other change to latsim-B.
L4 holds if latsim-C's share within 10% of measured p95 minus latsim-B's, paired over the 908 primary pairs, has a 95% bootstrap lower bound (10,000 resamples) above 0.
Reported: Table 3 rows for latsim-C on the 908, 938 and 402-pair sets (within 10%, within 20%, MAPE, signed error); HB2-style fronts and the share of chosen plans more than 20% slower than predicted; E6 overlap terciles for latsim-C.

## R2 AQ-R: confirmed, cautious deployment (REGISTERED: DEP4)
AQ-R = AQ-U with three changes, and nothing else:
(i) predictions from latsim-C instead of latsim-B; the latency margin q is recomputed from latsim-C's errors on the K=16 pairs of the OTHER settings (leave-one-setting-out).
(ii) confirmation reserve: 25% of the total budget is withheld from checking. After the final filter, it is spent on the returned plans, cheapest predicted GPU cost first, in rounds of 25 new problems per plan (problems the plan has not been evaluated on, in the method's own random order), cycling through the returned plans until the reserve is used. Evaluations are charged as usual; repeats are free as before.
(iii) empirical-Bayes accuracy lower bound: for a plan with x correct of n evaluations and surrogate estimate mu (frozen AgentQO's corrected estimate, clipped to [0.01, 0.99]), the posterior is Beta(m mu + x, m (1 - mu) + n - x); the plan meets floor F only if the posterior 5% quantile is >= F. The prior strength m is fitted by method of moments on the method's OWN measured plans in that run (the discrepancy between mu and x/n, corrected for binomial noise), bounded to [2, 200]; if not estimable, m = 2. No truth and no other run is used.
Settings, seeds, budgets and grid as DEP3 (6 settings, 20 seeds, 5% and 10%, primary 10%).
DEP4 is DEP3 unchanged except that AQ-U is replaced by AQ-R and every method's placement uses latsim-C. D1 and D2 per comparator as before; holds against B if both hold. Every verdict reported; no overall claim unless all 9 hold.
Reported, not tested: AQ-R without (ii), without (iii), and with latsim-B instead of latsim-C (one change removed at a time); AQ-U rescored with latsim-C; feasible share, miss-floor share, miss-p95 share, fallback share, cost over the cheapest qualifying deployment; feasibility on new problems for the 5 settings that have them; per setting and leave-one-setting-out; evaluations used per step; the fitted m per run (distribution).

## R3 hard settings: the pick on new problems (REPORTED, not tested)
On the 9 settings with new problems, accuracy and token cost only (no latency): AQ-R's pick rule (empirical-Bayes 5% quantile, confirmation reserve, no latsim) choosing the cheapest returned plan whose lower bound is within d points of its own all-large estimate, for d in {2, 3, 5}, compared on new problems with frozen AgentQO, the safe mode, AQ-L-LCB's rule, and each baseline's registered pick (as in Figure 3): failure rate (more than d points below all-large on new problems), extra-cost share, fallback share, per setting with MATH-500, coding, Granite and isolated HotpotQA shown separately. Budget 10%, 20 seeds.
--- END REGISTRATION ---

Unit tests before the tag: (a) latsim-C with all c_g = 1 equals latsim-B; (b) AQ-R with reserve 0, m -> 0 and latsim-B equals AQ-U on a toy case; (c) the empirical-Bayes bound tends to the plain binomial bound as m -> 0 and to mu as m -> infinity with n fixed; (d) budget accounting: checking + reserve + estimates equals the total budget to the evaluation; (e) the reserve never evaluates a (plan, problem) twice.

FINAL message: the registered verdict table (L4, DEP4), the five main numbers for R1, R2 and R3, every difference from what the paper says, and the final commit hash. Then stop; do not delete the lease or the instance.

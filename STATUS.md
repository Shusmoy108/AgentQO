# STATUS (updated 2026-12-17 18:05 CST)

Branch baselines-icml. Prompt B is running on the node since 09:53 CST (15:53 UTC), commit a5d7ed6. PI decisions A, B, C
and the run configuration are logged in fairness log 93-96 (before launch). Commands: CHAMELEON_RUNBOOK.md.

## L5 for Dr. Liu's review (prereg-liu-L5-v1), 2026-12-29: DONE, nothing running, waiting for the PI
- Report: results/v2/liu3/L5_20261229.md. Fairness log 229-231. The lease and instance were left in place.
- L5 HOLDS against 12 of 12 comparators on three-objective hypervolume at 10% (also at 5%, reported).
- For the PI: the lead over APE-k 3obj is small (+0.016) and does not survive resampling the settings or leaving out hotpot_q15_7.
  It is a coverage result for AQ-L, not for frozen AgentQO, and not a deployment result.

## Round 2 for Dr. Liu's review (prereg-liu2-v1), 2026-12-29: DONE, nothing running, waiting for the PI
- Report: results/v2/liu2/LIU2_20261229.md. Fairness log 224-228. The lease and instance were left in place.
- L4 HOLDS (latsim-C 58.1% within 10%, latsim-B 47.6%). DEP4 holds against 2 of 9: no overall claim; AQ-R is worse than AQ-U.
- R3 (reported): AQ-R's rule fails on new problems in 31% of runs at 3 points, the safe mode at the same tolerance in 14%.
- For the PI: 9 further changes the paper needs are listed in the report. This was the last design iteration on these tables.

## Experiments for Dr. Liu's review (prereg-liu-v1), 2026-12-29: DONE, nothing running, waiting for the PI
- Report: results/v2/liu/LIU_20261229.md. Fairness log 218-223. Node c06-14 is idle; the lease and instance were left in place.
- L1 HOLDS, L2 HOLDS, L3 HOLDS. DEP3 holds against 3 of 9: no overall claim. E4: 2 of 9 settings pass at 3 points.
- For the PI: 12 changes the paper needs are listed in the report with their source files. The largest: the paper's 71% uses each
  plan's own token counts (48% with budget-available ones), and SCOPE deploys about 5% cheaper than AQ-U and is always feasible.

## Session 2026-12-29 (Dr. Liu's review): Steps 1-2 done, facts reported
- Node c06-14 (cc@129.114.109.73, lease AgentQO-Paper, ends 2027-01-05 16:27 CT) is set up. Data 145,905 files (12.10 GB), sha256 verified.
  Equivalence with the registered outputs: 39 of 39 files identical. Fairness log 214-217.
- Facts F1-F11 with file and line: results/v2/review/FACTS_LIU_20261229.md. No experiment E1-E7 was run.
- For the PI, places where the Dec 18c draft and the code or data differ (nothing changed yet):
  1. latsim replays each plan's own recorded token counts from the exhaustive runs; the draft says it needs no run of the plan.
  2. "Frozen before any full plan was timed" is not true: P5 whole-plan runs are in latsim's fit; 30 of the 938 pairs were timed in P5.
  3. tau = 0.0134 was measured as a relative change of hypervolume; it is used as 1.34 accuracy points.
  4. AgentQO's frozen search (Table 1) has no latency and no placement; the draft's method section says it has both.
  5. A2 ("10 of 10") compares selections that both know every plan's exhaustive accuracy; it is not AgentQO's budgeted search.
  6. The 3-6% interference error uses the held-out cells' own measured overlap; latsim applies another form of the formula.
  7. Table 3's analytic model gets a plan's own tokens for 248 of the 938 pairs only, not "latsim's inputs".
  8. math_tiers "separate" latency is a prediction for three GPUs, never timed; S4 uses it as truth.
  9. only_verifier is 3 points below all-large, so it is not the choice under "within 1.34 points of all-large".

## Running now (updated 2026-12-19 CT, GPU count correction added)
- Review fixes (PI decision 2026-12-19) DONE on the node, fairness log 177-182; report results/v2/review/REVIEW_20261219.md:
  1. W1: the joint front differs from the separate-GPU front in 6 of 6 settings (separate-only keeps 73-89% of the joint
     HV). FLAG: the token-pricing check has one shared pair on the front in 6 of 6 settings (expected none), always a
     single-model plan (all_small; also all_large on math_granite) whose shared and separate repeats overlap; no
     two-model plan has a shared pair on the token-priced front.
  2. W5: empirical Bernstein m 23,198-79,196 (116-631x the halves of 89-200; 8-29% of Hoeffding's 244k-319k).
  3. W7: 16.98 H100 GPU-hours of measurement for latsim's inputs, 2.15-6.22 per pair.
  4. LLMSelector: confirmed; share 58% -> 82%, accuracy 0.640 -> 0.731, HV 0.496 -> 0.370 from 1% to 30%.
  5. W4: Atlas p95 within 10% 6.2%, within 20% 17.6%, MAPE 36.5% (latsim 70.8% / 92.5% / 7.9%).
- GPU COUNT CORRECTION (fairness log 183-185; results/v2/review/REVIEW_gpusneeded_20261219.md; "needed" primary):
  W1 HV separate-only / joint 0.951-0.993 (old 0.729-0.891); joint front differs 6 of 6, with a mixed plan 5 of 6.
  Paper: A2 10 of 10, H3a 9 of 10, H4a 10 of 10 all still hold. FLAG: the A2 gaps change: math up to 34.0 points
  (Qwen 1.5B/7B; 21.5 with Qwen 3B/14B), 10-agent 38 (paper: "up to 21.5 ... (16 with Qwen 1.5B/7B) and 36").
  Token check: 6 of 7 single-model shared pairs are inside repeat noise; math_granite all_small is not (0.58 s faster).
- Close-out (2026-12-19): sync 10:19 CT (node 10,202 files, all equal, checksums ok); backup
  /Volumes/Shusmoy/AgentQO/baselines_backup_20261219T101925 VERIFIED 13:01 CT, 58,280 files; DEPLOY_20261219.md in it equals
  the Mac copy; per-tree counts equal (review 42, deploy 13, P6 911, B 1,180). 74 node-only files copied first
  (third_party/.work/node_only_closeout_20261219, 74/74 checksums ok).
- NOT YET IN ANY BACKUP (node only): REVIEW4 outputs, DEP2 (results/v2/deploy2), REVIEW5, corrected v1. One final sync and
  verified backup after those (SSD 27 GB free: room for one more full backup; fairness log 205). Lease NOT safe to delete yet.

## Deployment cost (prereg-deploy-v1), 2026-12-19: DONE; question 7 answered (option B + 4 amendments)
Registered at tag prereg-deploy-v1 (cbf4ceccb); run on the node at bae67c8ac (fairness log 187, 188).
Report: results/v2/deploy/DEPLOY_20261219.md. Registered result: DEP FAILS against all 7 comparators at 10% and at 5%.
D2 fails throughout: baselines choose with true accuracy and are 100% feasible; AgentQO is 82.7% (10%) and 73.1% (5%).
D1 holds only against MALBO (-8.2%). SCOPE is cheaper than AgentQO in every variant (+14-16% primary).
Not tested: S1 (equal information) DEP holds against 4 of 7; S4 (safe mode) DEP holds against 6 of 7 (all but SCOPE).
The registered K / mean throughput conversion overstates math throughput by about 28% (separate GPUs); not latsim's latency (fairness log 193).

## DEP2 (PI 2026-12-19): fair end-to-end deployment test, equal information (fairness log 200-201)
- Step 1 DONE: logging-only change (agentqo/baselines/evallog.py + hooks in our adapters and AgentQO's Evaluator); unit test 10/10 off == on, 20/20 identical to registered (results/v2/deploy2/check_unit.md).
- Step 2 RUNNING since 2026-12-19 (node, 64 parallel, governor on): 972 jobs (6 settings; AgentQO, CC-Gittins 2/3, APE-k 3, random questions 3, MALBO, SCOPE x3 eps, LLMSelector). Progress lines below every 2 hours.
- Deadlines: reruns complete by Dec 21 12:00 CT or the method is excluded by name; tag by Dec 21 14:00 CT or stop, sync, back up, report.
- FLAG (fairness log 203c, no action taken): prereg-deploy-v1's deploy_cost.py:87 charged AgentQO's predicted cost at nmod GPUs on shared too (registered rule: 1 GPU shared). v1 numbers unchanged; DEP2 uses the registered rule. Decide whether v1 needs a correction note.
- FLAG 203c ANSWERED (PI 2026-12-19): v1 script and outputs stay unchanged. After DEP2 and Review 5 finish: a fairness entry, then a corrected v1 (same registration; only line 88 changed to gpus_for(placement, n_models, "needed")) in results/v2/deploy/corrected_gpus/ (scripts/v2/deploy_cost_corrected_gpus.py), reported beside v1 registered and labeled a post hoc correction that favors AgentQO.
- Progress 2026-12-19 11:30 CT: 273 of 972 reruns ok, 0 failed.
- Steps 2-4 DONE 2026-12-19 (fairness log 206-209): 1,092 of 1,092 reruns byte-identical, no method excluded; registered and tagged prereg-deploy2-v1 (85a3d83bf). Step 5 DONE 14:21 CT, no crash. Report results/v2/deploy2/DEPLOY2_20261219.md.
- DEP2 RESULT (10%, primary): DEP2 HOLDS against 3 of 9 comparators: CC-Gittins 2-objective (D1 -3.7% [-5.6, -1.8], D2 +13.3), CC-Gittins 3-objective (D1 -2.0% [-4.1, -0.0], D2 +36.4), random questions (D1 -1.8% [-3.3, -0.4], D2 +28.7). Fails against MALBO (D1 -10.6% holds, D2 -17.1 fails), SCOPE at every eps (D1 +6.7 to +8.3%, D2 -15 to -17), LLMSelector (D1 +1.1%, D2 -17.1), APE-k (D1 +0.9%, D2 +32.6). AgentQO feasible 82.7%, falls back 24.0%. At 5%: holds against the two CC-Gittins only. Flags: the three holds are not driven by baseline fallbacks (B fell back 4.8-9.9%; all hold without those cells); leave one setting out: CC-Gittins 2obj 6/6, random questions 4/6, CC-Gittins 3obj only 2/6.
- CORRECTED v1 (fairness log 210, POST HOC, FAVORS AgentQO): results/v2/deploy/corrected_gpus/COMPARE_v1_registered_vs_corrected.md. No verdict changes in any variant (primary: DEP 0 of 11 both); D1 moves by about -0.2 points; 16 of 1,920 AgentQO deployments change at 10% (15 at 5%); feasibility unchanged.
- Review 5 DONE (fairness log 204, 208): results/v2/review/REVIEW5_20261219.md (node; in the final sync).
- QUESTION 10 ANSWERED (PI 2026-12-19, fairness log 207): the 2-objective random questions, as in prereg-deploy-v1; stated explicitly in the registration text before tagging.

## Question 9 (2026-12-19), ANSWERED: run (a) and (b) (fairness log 197-199); results in results/v2/review/REVIEW4_20261219.md
PI note: the paper uses the gpus="needed" A2 maxima (34, 38); 16 and 36 are reserved-mode values. Flag settled.
Both would be node only, from existing outputs (review3_item1A_pairs.csv and X1 run files), post hoc, no registered number changes.
  (a) Item 3: throughput error with latsim counting completions (N / simulated makespan, already in section 1A) instead of the
      registered K / mean: median pred/meas per setting and placement, next to the registered S6 numbers.
  (b) Item 2, winner's curse on latency: predicted/measured p95 of the pairs each rule CHOSE vs of all pairs, per setting.
      Supports the sentence only if the chosen pairs are underestimated more than the pool.
  Options: run both / run (a) only / run (b) only / neither (text only, future work).

## Question 8 (2026-12-19), ANSWERED: option A (fairness log 192); results in REVIEW3_20261219.md section 1A
Review 3 item 1 (A2 with latsim) had stopped at the input check:
The registered A2 does not use measured values. Its p95 comes from pareto.py's LatencyModel (h3_calls per-agent latency,
v2_interference.yaml betas, K=16), and its GPU cost from P5 token-rate estimates (estimated_rates, some fallback_latency).
It also includes shared_mps. Measured X1 values at K=16 exist for 6 of the 10 settings, separate and shared only (no
shared_mps anywhere). Scoring the choices on measured values therefore cannot cover A2's candidate set. Options:
  (A) Run it on the 6 X1 settings, separate and shared only, A2 code otherwise unchanged (choose on latsim, score on X1).
  (B) Choose on latsim and score on A2's own latency and cost model, all 10 settings and all 3 placements (no measured scoring).
  (C) Drop item 1.
Confirmed meanwhile: in the existing A2 (gpus=needed) the minimum gap is 0.0 in all 10 settings, so joint is never worse.

## Prompt B milestones
| milestone | state |
|---|---|
| A. node SCOPE reproduction (42, 44, 46) | done: PARTIAL (42 identical 101/101; 44 identical 65, 46 identical 10, then cache gaps); fairness log 112 |
| C. determinism check | done: 45/45 byte-identical (fairness log 97) |
| light batch | done 13:2x CST; synced (3,193 files verified) and backed up (10,644 files verified), fairness log 104 |
| cap confirmations (capq) | done 06:00 CT; rule 107: none flagged; pressure-killed job rerun ok (fairness log 118) |
| cc_gittins_3d, qNEHVI 729 | done Dec 14 ~11:55 CT, incl. cc_gittins_3d s5 reruns; rule 107: none flagged (fairness log 125, 129) |
| SCOPE batch | done (6,915 jobs ok); COUNTED in HB1-HB4 with the footnote of fairness log 114 |
| ConfigOptimizer reproduction (node) | done: PARTIAL (46 identical 8/8; 42/44 identical for 10/14, then cache gaps); fairness log 116 |
| complex_q15_7 qNEHVI (alone) | running since Dec 14 11:58 CT on an empty node (fairness log 128-129) |
| analyze.py, fidelity, reproduction checks, errors, CPU seconds | after the batch |
| item 3 parts 1 + 2 (exploratory) | recorded 1,220/1,220; scored for all 5 methods incl. MALBO on the node rows (self-check 180/180; fairness log 130); FROZEN at b058263dc (fairness log 133) |
| S4b | DONE 2026-12-14 01:18 CT: PRIMARY L vs P NOT HELD (9/18/6 distinct cells, p = 0.61); below |
| exploratory 4-hour cap, cc_gittins_3d seeds 0-1 (seed 0 only if < 26 h left), 1 at a time | LAST on the node; synced and backed up before Dec 18 18:00 CT (fairness log 101, 103) |

## Schedule (recomputed 2026-12-13 15:20 CT after fairness log 120-121; target: synced and backed up by Dec 18 18:00 CT)
Every heavy and qNEHVI job so far ran to the 1-hour cap (~1 h wall each); estimates assume that.
| step | jobs left | projected finish (CT) |
|---|---|---|
| item 3 recorder, parts 1 + 2 | done | Dec 13 23:3x; scored for 4 methods |
| MALBO rerun on the node (340 jobs) | done | Dec 14 ~10:55; Mac vs node report and item-3 re-score done (fairness log 130) |
| cost_aware_qnehvi 729 tables (own 2 slots) | done | Dec 14 02:00 (rule 107: none flagged) |
| qnehvi, qnehvi_3d 729 tables | done | Dec 14 ~11:55 |
| cc_gittins_3d incl. 3 s5 reruns | done | Dec 14 ~11:55 |
| rule 107 for those pairs | done | none flagged (fairness log 129) |
| complex_q15_7 qNEHVI, one at a time, alone | 60 | Dec 17 ~00:00 (started 11:58 Dec 14) |
| rule 107 for those pairs (alone) | est. <= 6 | Dec 17 ~06:00 |
| AgentQO peak-memory measurement (60 jobs, one at a time; measurement only, fairness log 136) | 60 | < 1 h after rule 107 |
| final registered sync + verified backup | | Dec 17 ~08:00 |
| analysis on the Mac (HB1-HB4, fidelity, reproduction, errors, CPU s per method) | | Dec 17 ~12:00 (4 h earlier than before; the MALBO rerun did not delay it) |
| 4-hour exploratory: ~38.7 h of lease left at batch end, so seeds 0-1 (26-h rule); 6 x 4 h, 1 at a time | 6 | Dec 18 ~10:00; sync + backup ~12:00 |
- The MALBO rerun ends before the alone phase and does not move the Dec 17 analysis.
- Everything, including all 6 exploratory jobs, fits with ~6 h to spare. If the batch slips more than ~6 h, the
  exploratory jobs that cannot finish by Dec 18 ~16:00 CT are deferred to a possible second lease or reported as not run;
  registered work always first.

## S4b result (prereg-s4b-v1; results/search/s4b/S4B.md, runs.csv)
Reproduction gate PASS (job_s4_redesign at 5572a92e reproduces its CSV byte for byte). Scoring check: the K = 16 part
of the ALL-data analysis reproduces the redesign's 17/32/6 (S4-style count) exactly.
| analysis | L vs P, distinct cells W/T/L (p) | L vs J, distinct cells W/T/L (p) |
|---|---|---|
| **PRIMARY** (X1b loads, partly simulated truth; 33 cells) | **9/18/6 (p = 0.61): NOT HELD** | 23/8/2 (p < 0.0001): holds |
| timed only (X1b-timed points) | 15/12/6 (p = 0.078): not held | 26/4/3 (p < 0.0001): holds |
| ALL data, not independent of the exploratory result (65 cells) | 18/35/12 (p = 0.36): not held | 39/20/6 (p < 0.0001): holds |
S4-style counts (include duplicates, for comparability only): PRIMARY L vs P 15/39/6, L vs J 46/12/2.
Per setting, PRIMARY, L vs P: hotpot_q15_7 3/3/0, math_granite 0/9/0, math_phi 6/3/0, math_q15_7 0/3/6 (L loses every
non-tied cell there). L vs J wins or ties in every setting except 2 cells on math_q15_7.
Share of each arm's front that X1b timed (PRIMARY): L 0.65-0.68, P 0.49-0.52, J 0.38.
Reading: on held-out latency loads, the plans-only search (L) does not reliably beat plan-first (P); its edge over P
depends on the setting (math_phi and hotpot win, math_q15_7 loses). It does beat the registered joint search (J), which
spends budget on (plan, placement) pairs. Cells at different loads share runs, so read with the per-setting rows.

## S4b step 0 (read-only; 2026-12-13)
(a) Registered S4 (docs/search_prereg.md, tag search-prereg-20261117T2127Z, d8ecb44; decision rules in
docs/search_log.md, written before any S2-S4 statistic). Hypothesis: "joint search over plan + placement beats searching
the plan first and then the placement, on accuracy-cost-p95 hypervolume." 11 settings (math_q15_7, hotpot_q15_7,
hotpot_iso_q15_7, math_q3_14, math_granite, hotpot_granite, hotpot_iso_granite, math_phi, hotpot_phi, complex_q15_7,
math_tiers); budgets 1/2/5/10/20% of the plan space, minimum 4 (55 cells); seeds 0-29 (common random numbers).
Metric: hv3 ratio (accuracy, API cost, p95), reference (max cost, max p95, accuracy 0), over the verified points.
Latency truth is NOT measured-only: X1 (+X1_vmB) p95 at K = 16 (mean of repeats) where X1 timed the plan, else latsim
frozen pred_p95 at K = 16 (measured: all plans, both placements on 6 settings; complex_q15_7 184/1024 shared only;
math_tiers 114/729 shared only; hotpot_granite/_iso_granite/_phi none). Tie: tau = 0.0134 HV ratio with the 95% t CI over
seeds (set after the HV pivot was seen, before any S2-S4 test; logged). Rule: HELD if W >= half and L = 0; FAILED if
W = 0 or L > W. Plan-first = the 2-objective NSGA-II (pairwise m3) B plans, each at its lowest predicted p95 placement;
joint = 3-objective NSGA-II over plan + placement gene; budget = distinct (plan, placement) items. Result FAILED
7/22/26 (measured 2/13/15; predicted 1/5/9).
(b) Redesign: commit 5572a92e (2026-11-17 18:11 CT), agentqo/search/methods.py run_s4_plans_only and
scripts/search/exploratory.py job_s4_redesign. Data: the same 11 settings, budgets and seeds 0-29; eval accuracy; API cost
from P6; latency truth = S4's (X1 K = 16 where timed, else latsim frozen K = 16); search latency = latsim FROZEN K = 16.
Not used: X1b, X2, X8. Result 17/32/6 (true latency), 21/29/5 (latsim everywhere); >= 256 plans 4/5/1. The code changed
later only for new settings (size pricing, label-folder fallback, an x3 workflow key); the 11 settings take the same paths.
(c) Untouched data that can score it: X1b only. K = 4, 8, 32 on math_q15_7, hotpot_q15_7, math_granite, math_phi, both
placements (separate, shared; shared_mps on math_q15_7, not an S4 placement), 2 repeats, 64 problems; timed plans per
(placement, K): 16 of 64 (math settings), 11 of 32 (hotpot_q15_7). X1b K = 1 (math_q15_7, 4 plans, 32 problems) is too
small. Held-out accuracy never used in any S4 comparison: X2 (math_q15_7, hotpot_q15_7, hotpot_iso_q15_7, math_granite,
math_phi; all plans; opened for S5) and X8 (complex_q15_7; opened for S5b). Not usable: X6 latency (math_q7_32,
separate only, 7 plans, no latsim prediction), X1c (another server setup; it fitted rev2), new settings (no latency
truth). No untouched setting, budget or seed among the registered 11 (seeds >= 30 are not new data: the searches are
nearly deterministic).
(d) Clean latsim for X1b: frozen (fit on P5 + h4grid; before X1 and X1b) and rev1 (13:41Z Nov 17, after X1 was opened,
before X1b; the latsim PI decision names rev1 as the held-out version on X1b). Not clean: rev2 (00:06Z Nov 18, after
X1b landed; its own text: no held-out claim on X1 or X1b). Frozen and rev1 both have every plan of the 4 settings at
K = 4, 8, 32.

## S4b: registered (prereg/s4b_plan_latsim_v1.md; tag prereg-s4b-v1)

Status: approved by the PI 2026-12-13 (with the distinct-cell rule and the load note); tagged `prereg-s4b-v1` before any
S4b code or run. Runs via detach.sh at nice 10 after item 3; back up, commit, report.

### Background

Registered S4 (docs/search_prereg.md, tag `search-prereg-20261117T2127Z`, commit d8ecb44) FAILED: joint vs plan-first,
hv3 ratio, W/T/L 7/22/26 over 55 cells (11 settings x 5 budgets). An exploratory redesign (commit 5572a92e, not
registered; results/search/exploratory/EXPLORATORY.md, "S4 redesign") counted the budget in plans and scored every
verified plan at both placements with latsim's predicted p95 at no budget cost: joint vs plan-first W/T/L 17/32/6
(true latency), 21/29/5 (latsim latency everywhere). S4b tests that design as a registered test.

What kind of test this is: the latency loads are new (X1b, K = 4, 8, 32; never used by the redesign), but accuracy and
API cost are the same eval data the redesign used, and the 4 settings are among its 11. This is a held-out-LATENCY
test, not an independent confirmation.

### Arms

All three wrap the search code at commit 5572a92e (agentqo/search/), extracted with git archive and imported from a
scratch folder; no edits.
- **P (plan-first, as in S4):** `run_surrogate_search(s, B, rng, "pairwise_corrected_m3")`: 2-objective NSGA-II
  (accuracy, API cost) with the pairwise-corrected surrogate (m = 3); its verified plans.
- **J (joint, as in S4):** `METHODS_3D["joint_nsga2_pairwise_m3"]`: 3-objective NSGA-II over plan + placement gene;
  its budget counts distinct (plan, placement) items, as in its code (so it may verify fewer than B distinct plans);
  pair plans timed at placement separate.
- **L (the exploratory arm, exactly as in the code at 5572a92e):** `run_s4_plans_only(s, B, rng, "joint")`
  (agentqo/search/methods.py), as called by `job_s4_redesign` (scripts/search/exploratory.py): the same 3-objective
  NSGA-II over plan + placement gene, verifying distinct PLANS in its 3-objective surrogate order until B plans are
  verified. The placement is a gene of the search.

Latency inside every search: latsim frozen (tag `latsim-frozen-20261117T133315Z`) pred_p95 at K = 16, as in the code;
the searches do not know the test load.

### Scoring (identical for P, J and L)

Each arm's distinct verified plans are scored at both placements (separate, shared), latency at no budget cost, so the
comparison isolates the search. Metric (as S4): hv3 ratio = hv3(accuracy, API cost, p95) of the arm's scored points /
hv3 of every (plan, placement) point of the setting at that load; reference (max API cost, max p95 over all points of
the setting at that load, accuracy 0). Accuracy: eval (h3_plans.csv); API cost: P6 plan_costs.csv (as S4).

Tie rule (as S4): per cell (setting x load x budget), the paired difference over the 30 seeds; WIN if its mean > tau =
0.0134 HV ratio and its 95% t CI excludes 0; LOSS symmetric; otherwise TIE.

### Data and latency truth

- Settings: math_q15_7, hotpot_q15_7, math_granite, math_phi (the settings X1b timed). Loads K = 4, 8, 32.
- PRIMARY truth, labeled "partly simulated truth": X1b p95 (mean of its 2 repeats) per (plan, placement, K) where X1b
  timed the plan (16 of 64 plans per placement and K on the three math settings, 11 of 32 on hotpot_q15_7); every
  other plan: latsim rev1 (tag `latsim-rev1-20261117T134155Z`) pred_p95 at that K. rev1 was made before any X1b data
  existed, and X1b is its registered held-out test: within 10% of the measured p95 for 66.9% of X1b's 402 points
  (results/latsim/REPORT.md). So about 66-75% of the PRIMARY latency truth is simulated.
- Budgets 1, 2, 5, 10, 20% of the plan space, minimum 4 plans (64 plans: 4, 4, 4, 6, 13; 32 plans: 4, 4, 4, 4, 6).
  Seeds 0-29, numpy default_rng(seed), the same seed for every arm.
- Cells: one per DISTINCT (setting, load, B). Budgets that round to the same B give identical runs and scores and are
  merged into one cell: 3 distinct B on each math setting (4, 6, 13), 2 on hotpot_q15_7 (4, 6), so 11 cells per load
  and 33 cells in all. These 33 cells are the verdict basis. The 60-cell count (4 settings x 3 loads x 5 budgets) is
  reported alongside, labeled "S4-style count, includes duplicates, for comparability only".

### Hypotheses and decision rules

- **PRIMARY (S4b): L vs P**, PRIMARY truth, over the 33 distinct cells. HOLDS if L has more wins than losses AND a
  two-sided exact sign test on the non-tied distinct cells gives p < 0.05. Otherwise NOT HELD.
- **Secondary: L vs J**, same rule, same 33 distinct cells.
- Every sign test (primary and secondary) uses distinct cells only. W/T/L over the distinct cells is reported for L vs P
  and for L vs J in every analysis, with the 60-cell W/T/L alongside ("S4-style count, includes duplicates, for
  comparability only") and the W/T/L per setting.
- Secondary, timed only: the same fronts (each arm's scored points) restricted to the (plan, placement) points X1b
  timed at that K, with the reference hv3 over the timed points only; same comparisons and rule, reported. For each arm
  and cell: the fraction of its front (its non-dominated scored points under the PRIMARY truth) that X1b timed.
- Secondary, labeled "not independent of the exploratory result": L vs P and L vs J on ALL data, the 11 registered
  settings at K = 16 with S4's latency truth (X1 + X1_vmB measured where timed, else latsim frozen), plus the PRIMARY
  data; distinct cells as above (one per unique (setting, load, B)).

### Stated in advance

- Cells at different loads (K = 4, 8, 32) score the same search runs, so they are not independent; the sign test over
  cells is therefore approximate, and the verdict should be read together with the per-setting W/T/L, which we also
  report.
- Most cells may be ties (32 of 55 in the redesign). The searches are nearly deterministic on 32/64-plan spaces
  (50-generation archives cover the space), so CIs are near 0 and tau decides most cells.
- The searches use latsim frozen and most of the PRIMARY truth is latsim rev1; agreement between the two versions can
  favor the arms that use latency in the search (J and L). The timed-only secondary shows this.
- Reproduction gate before any S4b score: the redesign (job_s4_redesign at 5572a92e) rerun on the 11 settings must
  reproduce results/search/exploratory/s4_redesign_plans_only.csv bit for bit; otherwise stop and report.
- No model calls; offline replay of recorded data only. Every deviation goes to the fairness log before its result is
  read.

## Node inventory (Step 1)
CHI@TACC compute_cascadelake_r (PI: c06-19; OS hostname `agentqo-test`), lease ends 2026-12-21 17:43 CT (23:43 UTC; extended 2026-12-17, fairness log 145; was 2026-12-19 00:43 CT).
2 x Intel Xeon Gold 6240R @ 2.40GHz = 48 cores / 96 threads (nproc 96), **187 GiB RAM**, no swap, 398 GB free disk,
Ubuntu 22.04.5, kernel 5.15.0-204, system Python 3.10.12. Installed: build-essential, python3-dev, python3-venv,
python3-pip, tmux, rsync, htop, git (apt); uv 0.9 and CPython 3.12.1 (python-build-standalone). Logs: node ~/setup_logs/.
No secrets on the node: public HTTPS clone, no credential helper, no key variables; model-API hosts -> 127.0.0.1/::1.

## Code and transfer (Step 2)
Node code: baselines-icml 2bf1f5032c4cb31d4a34a20f39ed3e2bcd13f805 (checked out on the node; equivalence ran at eae7d93,
which differs only in node_smoke.sh). Since the Mac batch's commit aa43a80: host provenance, --queue-only and full mode
in run_baselines.py, and new check/node scripts; adapters and third-party code unchanged. Later commits: STATUS, logs
and the Mac-only sync script. Third party on the node: all 7 repos at their pinned commits,
no tracked difference. Mac -> node, sha256 manifests made on the Mac, verified on the node, **every checksum matches**:

| set | files |
|---|---|
| code and inputs (third_party code, SCOPE OSF data, .repro, 17 replay matrices, data/) | 57,750 |
| results/ (replay tables, split_confirmation/tables + MANIFEST.csv, all results) | 56,604 |
| finished raw outputs (raw_parts *.csv, no .part) | 2,981 |
| HF cache livecodebench/execution-v2 (LLMSelector quickstart) | 12 |
| equivalence outputs, node -> Mac | 101 |

27 empty git folders and 2 symlinks recreated; 2 tracked paths of unused repos (MALBO, AgentCAP) restored from their pins
(fairness log 90). Final delta (_jobs.csv, the 9-pair queue) goes with Prompt B; no new CSV since the transfer.

## Environments (Step 3): results/v2/B/env/ (mac_*.txt, node_*.txt)
Python 3.12.1 in all six venvs on both machines; every package at the Mac's exact version. Differences: torch is the
Linux +cpu build of the same version (main, agentopt, malbo: 2.15.0+cpu; scope: 2.6.0+cpu); llmselector and atlas
identical. BLAS: Apple Accelerate (Mac) vs OpenBLAS 0.3.34 (node). The Mac's live malbo venv has python-dotenv 1.2.4,
missing from results/v2/B/envs/malbo.txt (node copies the live venv).

## Smoke tests (Step 4): results/v2/B/node_checks/summary.txt

| check | Mac | node |
|---|---|---|
| repo tests (same commit) | 310 passed, 1 skipped | 309 passed, 1 skipped, **1 failed**: test_cache.py::test_thread_pool_speedup (wall-clock 32-thread speedup 10.1x < 15x; online labeler, unused offline; not edited) |
| agentopt tests | 432 passed | 432 passed |
| CC-Gittins vs paper (within 0.01) | PASS | PASS, numbers identical to the Mac |
| SCOPE RandomSearcher seed 42 | 10/10 identical | 10/10 identical |
| LLMSelector quickstart | 0.954167 | 0.954167, same allocation |
| cc_gittins_3d SECONDARY identity | PASS 6/6 | PASS 6/6 (and = the Mac's batch files) |
| API call from the node | - | fails loudly (connection refused) |

The known false positive of test_v2_driver.py (fairness log 47) did not fire at this commit (hash-dependent).

## Cross-machine equivalence (Step 5): results/v2/B/equivalence/ (sample.csv fixed before any node run; compare.csv)
84 jobs, 99 files: 88 byte-identical, 1 within 1e-9, 10 mismatch. Rule (fairness log 88): any mismatch -> all jobs of that
method on the node.

| method | sampled files | identical | within 1e-9 | mismatch | decision |
|---|---|---|---|---|---|
| agentopt ape_k, ape_k_3d, cc_gittins, cc_gittins_3d, cohv_ucb, copsi, ege_sh, ege_sh_3d, ege_sr, ege_sr_3d, random_configurations(_3d), random_questions(_3d) | 3 each | 3 each | 0 | 0 | keep Mac results; node runs the rest |
| llmselector official_no_diagnoser | 3 | 3 | 0 | 0 | keep Mac; node runs the rest |
| malbo botorch_qlogehvi | 3 | 3 | 0 | 0 | keep Mac; node runs the rest |
| scope AbacusOptimizer, LLMSelectorOptimizer, RandomSearcher, SafeOptimizer | 3 each | 3 each | 0 | 0 | keep Mac; node runs the rest |
| scope BayesianOptimizer | 3 | 2 | 1 (2.8e-14) | 0 | keep Mac; node runs the rest |
| AgentQO + 4 references | 3 each | 3 each | 0 | 0 | keep Mac |
| split confirmation (AQ-full, AQ-split) | 6 | 6 | 0 | 0 | keep Mac |
| **agentopt qnehvi** | 3 | 0 | 0 | 3 | **all jobs on the node** (28 Mac files superseded) |
| **agentopt qnehvi_3d** | 3 | 0 | 0 | 3 | **all jobs on the node** (28 superseded) |
| **agentopt cost_aware_qnehvi** | 3 | 1 | 0 | 2 | **all jobs on the node** (28 superseded) |
| **scope ConfigOptimizer** | 3 | 2 | 0 | 1 | **all jobs on the node** (45 superseded) |
| **scope SCOPEOptimizer** | 3 | 2 | 0 | 1 | **all jobs on the node** (45 superseded) |

Mismatches are different recommended plans (and their costs), in the GP/BoTorch-based methods; most likely BLAS-level
floating point. No code changed.

## Answered by the PI (2026-12-12, "go" for Prompt B): fairness log 93 (A), 94 (B), 95 (C)

## SCOPE reproduction verdicts (fairness log 111, 112; results/v2/B/reproduction_checks.md)
| seed | machine | identical in order | stops | best truly feasible cost |
|---|---|---|---|---|
| 42 | node | 101 of 101 | finished | 0.00076945024 = published |
| 44 | node | first 65, no difference | step 66: config not in their cache | n/a (does not complete; published run has 101) |
| 46 | node | first 10; 11th same config, timestep 4,589 vs 5,057 | step 11: config not in their cache | n/a (does not complete; published 89) |
| 42 | Mac | 101 of 101 | finished | 0.00076945024 = published |

Node verdict (governs): **PARTIAL**: seed 42 identical; seeds 44 and 46 identical for the first 65 and 10 recommendations,
diverged at steps 66 and 11 (numerical, consistent with entry 97); continuation impossible offline because the authors'
cache lacks the needed config. Label of every SCOPE-repo result.

## SCOPE Mac vs node, equivalence sample (fairness log 100; results/v2/B/equivalence/scope_mac_vs_node.csv)
21 jobs x 10 budget rows: 200 of 210 rows identical in HV and pick. SCOPEOptimizer math_tiers: same recommendations, HV and
pick; only the reported spend differs (9.65 vs 9.47, -1.9%). ConfigOptimizer code_c15_7 at budget 0.3: HV 0.8995 vs 0.8850;
picks differ (ref_free: feasible on the Mac, infeasible on the node); natural budget: same HV, different infeasible picks.

## SCOPE footnote (fairness log 114; wherever SCOPE results appear)
"Reproduction PARTIAL: seed 42 identical to the authors' published run (101/101, equal best feasible cost, on both
machines); seeds 44/46 identical for the first 65/10 recommendations, then diverge numerically (entry 97); continuation
impossible offline because the authors' cache lacks the needed configs. Cross-machine sensitivity: 200/210 sampled rows
identical (entry 100)."

## Backups (fairness log 114)
At each sync, only if the Mac has > 30% free memory and normal pressure; otherwise skipped, logged, retried next sync.
A BACKUP WARNING line appears here if no complete verified backup exists for 24 h. Last verified: 2026-12-19 09:07 Mac time, baselines_backup_20261219T060514 (56,720 files; manifest covers every file). Coverage gap fixed (fairness log 194): backups before it lacked results/v2/review, P6, n1_n3, deploy, interaction; this one has them (42/911/3/13/3 files, equal to the Mac). It holds the corrected DEPLOY text under superseded/mac_registered only (fairness log 195); the next backup has it at its path.

- SSK FULL, Phase 1 done (2026-12-20, fairness log 212): deleted only baselines_backup_20261212T201139_INCOMPLETE_not_verified
  (all 6,338 files in 20261219T170731 by content); space guard in backup.sh, backup_topup.sh and both syncs (stop below 2x the
  bytes to copy, counting 128 KB blocks and ._ files; commit bc2b7dfd8). baselines_backup_20261219T170731 REPAIRED AND VERIFIED:
  the 36 deploy2 reruns evals.csv files zero-filled by the full drive rewritten from the Mac (Mac = node sha256); full shasum -c
  61,682/61,682 OK; the 3,410 second-sync files 3,410/3,410 equal to the node; plus _snapshot_extras/ (163 file copies found
  only in older snapshots, own checksum list, 163/163 OK). SSK free 3.8 GB. No other snapshot deleted; waiting for the PI.
  Audit tables: third_party/.work/transfer/ssd_audit_20261220/.

- SSK Phase 2 done (2026-12-20, fairness log 213): deleted the 34 older snapshots; kept baselines_backup_20261219T170731
  (61,682/61,682 OK, _snapshot_extras 163/163 OK) and baselines_backup_20261219T101925 (rollback, 58,280/58,280 OK). SSK free
  296 GB. Found: the lease response tables (results/v2/X*, P0-P5, P6_X, FINAL_early; 53,695 files on the Mac) are NOT in
  backup.sh's list; 53,684 of them are on the SSK only inside AgentQO_results / AgentQO_Result_lease_AS_IS, 11 files (0.14 GB)
  are on the Mac only. No analysis reads the SQLite generation caches (only the GPU generation runners do). Waiting for the PI.

## Waiting for the PI
- Nothing now. Entry 140 decided: option (b) (fairness log 142); ege_sr_3d rule (143); extended Mac vs node check (144).

## Load rule and audit (pre-registered: fairness log 107, 108; first application: 109)
- Audit: all output files count (node 5,952 PRIMARY + 58 SECONDARY; Mac 5,950 + 37); nothing moved. Runs at every sync
  on both machines.
- Load table (results/v2/B/load_cap_table.csv): 16 capped pairs, 58 seeds; in every pair all seeds completed the same
  number of budgets (loads 13-43); none flagged yet. Applied per pair when all its seeds have ended, at <= 8 jobs.

## Memory and reruns (fairness log 105, 106)
- 20:52 UTC: the governor killed ege_sr_3d math_tiers s5 at 5% free (rerun later). cc_gittins_3d reaches 31-37 GB per job
  inside the 1-hour cap (not 7-14 GB); the heavy session now runs 1 job at a time (no wall-time cost).
- Pending rerun passes (technical): done for ege_sr_3d math_tiers s5 (ok, 2,060 CPU s); cc_gittins_3d s5 on the 3
  large settings (heavy pass after heavy ends; partial files of the interrupted jobs are in quarantine).
- Load observation: per CPU second, cc_gittins_3d does more work on a quiet node (memory 31-37 GB vs 18 GB at the cap),
  but every seed 0-4 completed the same 4 budgets either way; no cap outcome differs.
- Exploratory 4-hour cap (entry 103), revised memory estimate: about 37 GB per CPU-hour on a quiet node, so about 150 GB
  at 4 h if linear (80% of RAM). Runs 1 at a time as decided; the governor kills it above 85% (159 GB), and it is then
  reported as "exploratory: did not finish (memory)" with its peak.

## Fixed today (technical; fairness log 102-104, 106)
- Runner: an interrupted SECONDARY seed (here a Ctrl-C) filed its partial rows; now only ok or capped seeds are filed.
- Runner: a SIGXCPU kill read as 3,599.9 CPU s was labeled "exit -24" (2 SECONDARY jobs); now always the cap; earlier
  "exit -24" rows count as caps. No PRIMARY seed 0 was affected.
- Sync: an ssh in the manifest loop swallowed the manifest; the 10:04 and 13:28 syncs were incomplete (nothing lost or
  overwritten); fixed (ssh -n), the 13:48 sync copied everything.
- _jobs_host.csv on the node: header at line 332 (runners started together); rows intact; read with fixed columns.

## Decided (2026-12-12; fairness log 79-86)
- cc_gittins_3d SECONDARY: read-only pass-through wrapper approved; identity test PASS (6/6 byte-identical), kept (85).
  run_baselines.py --secondary (separate commit, 7 tests pass) keeps completed budgets of capped jobs and runs
  PRIMARY-skipped seeds into raw_parts_secondary only; PRIMARY unchanged (86). Use --secondary on Chameleon.
- Big-machine queue: method code unchanged; a job that does not fit the node is "did not run: memory" with its
  estimated need (80). cost_aware_qnehvi on the large tables: Chameleon (81).
- Time cap: PRIMARY = the registered rule; SECONDARY = completed budgets of capped jobs and all 20 seeds after a capped
  seed 0, a labeled deviation favouring the baselines; CPU seconds reported per job for every method (82).
- Governor: batch jobs first, SCOPE last (83). Chameleon: report the node's exact RAM first; under about 160 GB the
  complex_q15_7 qNEHVI jobs run one at a time, alone (84).
- qnehvi/qnehvi_3d and every HEAVY cc_gittins_3d job go to Chameleon; no exception to the Mac's memory limits.
- Spotlight: the PI handles it. --jobs 6 with the mode gate stays; day mode tonight.

## The 23:35 freeze, in short (fairness log 74, 75, 78)
Three agentopt seed-0 jobs, all in their 5% budget, held about 104 GB on the 18 GB Mac: qnehvi x3_cross_family (peak 46.8),
qnehvi math_tiers (44.6), qnehvi_3d math_tiers (35.3). The cause is inherent to their qNEHVI as implemented (it scores all P
plans against all P plans at once, about P^3 memory), not our adapter. Time cap: now 1 CPU-hour, single-threaded, for every
method (fairness log 73, 77).

## Governor actions (appended automatically; none so far)

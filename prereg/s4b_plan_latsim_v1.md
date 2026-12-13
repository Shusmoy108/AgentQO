# S4b: plan search with latsim placement (DRAFT v1, NOT TAGGED)

Status: draft for PI approval (2026-12-13). Not tagged, nothing run. After approval: tag `prereg-s4b-v1`, push, run via
detach.sh at nice 10 after item 3, back up, commit, report. Decisions D1-D4 (STATUS.md) are open; the text below uses
the recommended option of each and names the alternative.

## Background

Registered S4 (docs/search_prereg.md, tag `search-prereg-20261117T2127Z`, commit d8ecb44) FAILED: joint vs plan-first,
hv3 ratio, W/T/L 7/22/26 over 55 cells (11 settings x 5 budgets). An exploratory redesign (commit 5572a92e, not
registered; results/search/exploratory/EXPLORATORY.md, "S4 redesign") counted the budget in plans and scored every
verified plan at both placements with latsim's predicted p95 at no budget cost: joint vs plan-first W/T/L 17/32/6 (true
latency), 21/29/5 (latsim latency everywhere). S4b tests that design as a registered test.

## Arms (all wrap the search code at commit 5572a92e, extracted with git archive and imported from a scratch folder; no edits)

- **P (plan-first, as in S4):** `run_surrogate_search(s, B, rng, "pairwise_corrected_m3")`: 2-objective NSGA-II
  (accuracy, API cost) with the pairwise-corrected surrogate (m = 3); its B verified plans.
- **J (joint, as in S4):** `METHODS_3D["joint_nsga2_pairwise_m3"]`: 3-objective NSGA-II over plan + placement gene;
  the budget counts distinct (plan, placement) items; pair plans timed at placement separate.
- **L (plans-only joint, as in the exploratory code):** `run_s4_plans_only(s, B, rng, "joint")`: the same 3-objective
  NSGA-II over plan + placement gene (latency objective = latsim frozen pred_p95), verifying distinct PLANS in its
  3-objective surrogate order until B plans are verified.
  (D1: this is what produced 17/6. It differs from the wording "each plan's best placement from latsim as the latency
  objective": the placement is a gene of the search, not a per-plan minimum.)

## Scoring (D2; recommended: the redesign's accounting for every arm)

Each arm's distinct verified plans are scored at both placements (separate, shared), latency at no budget cost, exactly
as the redesign scored its two arms. Alternative: P and J scored as registered in S4 (each verified (plan, placement)
item at its own placement only), L as in the redesign; then L vs P also credits L with the free second placement (for
the same plans, L's point set contains P's), so it would not isolate the search.

Metric (as S4): hv3 ratio = hv3(accuracy, API cost, p95) of the scored points / hv3 of every (plan, placement) point of
the setting, reference (max cost, max p95 over all points of the setting at that load, accuracy 0).

Tie rule (as S4): per cell (setting x load x budget), the paired difference over the 30 seeds; WIN if its mean > tau =
0.0134 HV ratio and its 95% t CI excludes 0; LOSS symmetric; otherwise TIE.

## Data

PRIMARY (only data the exploratory redesign did not use; step 0(c)):
- Settings: math_q15_7, hotpot_q15_7, math_granite, math_phi (the settings X1b timed).
- Loads K = 4, 8, 32 (X1b). Latency truth: X1b p95 (mean of its 2 repeats) per (plan, placement, K) where X1b timed the
  plan: 16 of 64 plans per placement and K on the three math settings, 11 of 32 on hotpot_q15_7; every other plan:
  latsim rev1 pred_p95 at that K (D4; rev1 is the registered held-out version for X1b; frozen is the alternative).
- Latency inside the searches (D3; recommended: the code as is): latsim frozen pred_p95 at K = 16, as in S4 and the
  redesign (the search does not know the test load). Alternative: the same frozen tag at the test K.
- Accuracy and API cost: as S4 (eval accuracy, h3_plans.csv; API cost, P6 plan_costs.csv).
- Budgets 1, 2, 5, 10, 20% of the plan space, minimum 4 plans (64 plans: 4, 4, 4, 6, 13; 32 plans: 4, 4, 4, 4, 6).
  Seeds 0-29, numpy default_rng(seed), the same seed for every arm.
- 60 cells (4 settings x 3 loads x 5 budgets), counted as S4 counted its cells. Budgets that round to the same B give
  identical runs and scores: 27 of the 60 cells duplicate another cell (reported alongside). With D3 as recommended,
  the runs are also identical across loads; only their scoring differs.

Not independent in full, stated plainly: the latency loads are new, but accuracy and API cost are the same eval data
the redesign used, and the 4 settings are among its 11. This is a test on held-out LATENCY data, not a fully
independent confirmation.

## Hypotheses and decision rules

- **PRIMARY (S4b): L vs P** on the PRIMARY data. HOLDS if L has more wins than losses AND a two-sided exact sign test
  on the non-tied cells gives p < 0.05. Otherwise NOT HELD. W/T/L reported, not only the verdict.
- Secondary: L vs J, same rule.
- Secondary, labeled "not independent of the exploratory result": L vs P and L vs J on ALL data: the 11 registered
  settings at K = 16 with S4's latency truth (X1 + X1_vmB measured where timed, else latsim frozen), plus the PRIMARY
  data.
- Secondary, measured only: the PRIMARY comparisons with hv3 over the plans X1b timed (scored points and reference
  front both restricted to them).
- Secondary, held-out accuracy: the PRIMARY comparisons with X2 accuracy (math_q15_7, hotpot_q15_7, math_granite,
  math_phi: all plans) in place of eval accuracy.

## Stated in advance

- Most cells may be ties (32 of 55 in the redesign). The searches are nearly deterministic on 32/64-plan spaces
  (50-generation archives cover the space), so CIs are near 0 and tau decides most cells.
- 66-75% of the latency truth is latsim rev1, and L's search uses latsim frozen; agreement between the two versions can
  favor L. The measured-only secondary shows this.
- Reproduction gate before any S4b score: the redesign (job_s4_redesign at 5572a92e) rerun on the 11 settings must
  reproduce results/search/exploratory/s4_redesign_plans_only.csv bit for bit; otherwise stop and report.
- No model calls; offline replay of recorded data only. Every deviation goes to the fairness log before its result is
  read.

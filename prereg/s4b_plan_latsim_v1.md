# S4b: plan search with latsim placement (v1, REGISTERED)

Status: approved by the PI 2026-12-13 (with the distinct-cell rule and the load note); tagged `prereg-s4b-v1` before any
S4b code or run. Runs via detach.sh at nice 10 after item 3; back up, commit, report.

## Background

Registered S4 (docs/search_prereg.md, tag `search-prereg-20261117T2127Z`, commit d8ecb44) FAILED: joint vs plan-first,
hv3 ratio, W/T/L 7/22/26 over 55 cells (11 settings x 5 budgets). An exploratory redesign (commit 5572a92e, not
registered; results/search/exploratory/EXPLORATORY.md, "S4 redesign") counted the budget in plans and scored every
verified plan at both placements with latsim's predicted p95 at no budget cost: joint vs plan-first W/T/L 17/32/6
(true latency), 21/29/5 (latsim latency everywhere). S4b tests that design as a registered test.

What kind of test this is: the latency loads are new (X1b, K = 4, 8, 32; never used by the redesign), but accuracy and
API cost are the same eval data the redesign used, and the 4 settings are among its 11. This is a held-out-LATENCY
test, not an independent confirmation.

## Arms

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

## Scoring (identical for P, J and L)

Each arm's distinct verified plans are scored at both placements (separate, shared), latency at no budget cost, so the
comparison isolates the search. Metric (as S4): hv3 ratio = hv3(accuracy, API cost, p95) of the arm's scored points /
hv3 of every (plan, placement) point of the setting at that load; reference (max API cost, max p95 over all points of
the setting at that load, accuracy 0). Accuracy: eval (h3_plans.csv); API cost: P6 plan_costs.csv (as S4).

Tie rule (as S4): per cell (setting x load x budget), the paired difference over the 30 seeds; WIN if its mean > tau =
0.0134 HV ratio and its 95% t CI excludes 0; LOSS symmetric; otherwise TIE.

## Data and latency truth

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

## Hypotheses and decision rules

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

## Stated in advance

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

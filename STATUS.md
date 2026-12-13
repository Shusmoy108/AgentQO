# STATUS (updated 2026-12-13 11:40 CST)

Branch baselines-icml. Prompt B is running on the node since 09:53 CST (15:53 UTC), commit a5d7ed6. PI decisions A, B, C
and the run configuration are logged in fairness log 93-96 (before launch). Commands: CHAMELEON_RUNBOOK.md.

## Running now (node; 8 jobs; free RAM 66-84%)
- heavy: cc_gittins_3d, 1 at a time (25 jobs left incl. the 3 s5 technical reruns).
- qn729: qnehvi, qnehvi_3d, cost_aware_qnehvi on math_tiers and x3_cross_family, 2 at a time (70 jobs left).
- item3 (EXPLORATORY, fairness log 119): recorder for CC-Gittins 2-obj, MALBO, SCOPE, LLMSelector (1,080 jobs, ~44
  CPU-h), 5 at a time, nice 10, starts only with no governor hold and free RAM >= 40%; the governor kills recorder jobs
  first under pressure. Self-check (entry 72) on the first 22 outputs: all equal their batch rows.
- governor (restarted 11:12 CT at 4feb9d2: also watches recorder jobs). Mac: nothing of AgentQO runs.

## Prompt B milestones
| milestone | state |
|---|---|
| A. node SCOPE reproduction (42, 44, 46) | done: PARTIAL (42 identical 101/101; 44 identical 65, 46 identical 10, then cache gaps); fairness log 112 |
| C. determinism check | done: 45/45 byte-identical (fairness log 97) |
| light batch | done 13:2x CST; synced (3,193 files verified) and backed up (10,644 files verified), fairness log 104 |
| cap confirmations (capq) | done 06:00 CT; rule 107: none flagged; pressure-killed job rerun ok (fairness log 118) |
| cc_gittins_3d, qNEHVI 729 | running; every seed 0 final: time cap at default QoS except ege_sh_3d complex_q15_7 s0 ok (1,728 CPU s) |
| SCOPE batch | done (6,915 jobs ok); COUNTED in HB1-HB4 with the footnote of fairness log 114 |
| ConfigOptimizer reproduction (node) | done: PARTIAL (46 identical 8/8; 42/44 identical for 10/14, then cache gaps); fairness log 116 |
| complex_q15_7 qNEHVI (alone) | last |
| analyze.py, fidelity, reproduction checks, errors, CPU seconds | after the batch |
| item 3 part 1 (light methods; exploratory) | running since 11:12 CT, ends ~20:30 CT (fairness log 119) |
| item 3 part 2 (cc_gittins_3d) | waiting: decision 5 below |
| S4b steps 0-1 (read-only; draft) | done 2026-12-13: below; prereg/s4b_plan_latsim_v1.md, NOT tagged; waiting for approval |
| exploratory 4-hour cap, cc_gittins_3d seeds 0-1 (seed 0 only if < 26 h left), 1 at a time | LAST on the node; synced and backed up before Dec 18 18:00 CT (fairness log 101, 103) |

## Schedule (2026-12-13 11:40 CT; target: synced and backed up by Dec 18 18:00 CT; lease ends Dec 19 00:43 CT)
Every heavy and qNEHVI job so far ran to the 1-hour cap (~1 h wall each); estimates assume that.
| step | jobs | projected finish (CT) |
|---|---|---|
| item 3 part 1 (light methods, 5 at a time) | 1,080 (~44 CPU-h) | Dec 13 ~20:30 |
| cc_gittins_3d (1 at a time), incl. the 3 s5 technical reruns | 25 | Dec 14 ~12:30 |
| qNEHVI 729 (2 at a time) | 70 | Dec 14 ~22:30 |
| rule 107 for those pairs (<= 8 jobs; count unknown until they end) | est. <= 10 | Dec 15 ~04:30 |
| complex_q15_7 qNEHVI (one at a time, alone) | 60 | Dec 17 ~16:30 |
| rule 107 for those pairs (alone) | est. <= 6 | Dec 17 ~22:30 |
| final registered sync + verified backup | | Dec 18 ~00:30 |
| analysis on the Mac (HB1-HB4, fidelity, reproduction, errors, CPU s per method) | | Dec 18 ~04:30 |
| item 3 part 2 (cc_gittins_3d, 140 jobs, 1.7 CPU-h) + scoring (baseline_curse.py) | | any time before the alone phase, ~2 h |
| 4-hour exploratory (entry 101/103), after the registered batch | 6 x 4 h, 1 at a time | see below |
- Registered work: done ~Dec 18 04:30 CT with analysis, ~13 h before the deadline.
- 4-hour exploratory: the batch ends ~Dec 17 22:30 CT with ~26.2 h of lease left, so by the 26-h rule seeds 0-1 run.
  Seed 0 (3 jobs) ends ~Dec 18 10:30 CT; seed 1 math_tiers ~14:30; the last 2 seed-1 jobs (~18:30, ~22:30) MISS the
  18:00 CT sync. A slip of ~15 min flips the rule to seed 0 only. Nothing registered misses.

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

## S4b step 1: draft registration (prereg/s4b_plan_latsim_v1.md; NOT tagged)

Status: draft for PI approval (2026-12-13). Not tagged, nothing run. After approval: tag `prereg-s4b-v1`, push, run via
detach.sh at nice 10 after item 3, back up, commit, report. Decisions D1-D4 (STATUS.md) are open; the text below uses
the recommended option of each and names the alternative.

#### Background

Registered S4 (docs/search_prereg.md, tag `search-prereg-20261117T2127Z`, commit d8ecb44) FAILED: joint vs plan-first,
hv3 ratio, W/T/L 7/22/26 over 55 cells (11 settings x 5 budgets). An exploratory redesign (commit 5572a92e, not
registered; results/search/exploratory/EXPLORATORY.md, "S4 redesign") counted the budget in plans and scored every
verified plan at both placements with latsim's predicted p95 at no budget cost: joint vs plan-first W/T/L 17/32/6 (true
latency), 21/29/5 (latsim latency everywhere). S4b tests that design as a registered test.

### Arms (all wrap the search code at commit 5572a92e, extracted with git archive and imported from a scratch folder; no edits)

- **P (plan-first, as in S4):** `run_surrogate_search(s, B, rng, "pairwise_corrected_m3")`: 2-objective NSGA-II
  (accuracy, API cost) with the pairwise-corrected surrogate (m = 3); its B verified plans.
- **J (joint, as in S4):** `METHODS_3D["joint_nsga2_pairwise_m3"]`: 3-objective NSGA-II over plan + placement gene;
  the budget counts distinct (plan, placement) items; pair plans timed at placement separate.
- **L (plans-only joint, as in the exploratory code):** `run_s4_plans_only(s, B, rng, "joint")`: the same 3-objective
  NSGA-II over plan + placement gene (latency objective = latsim frozen pred_p95), verifying distinct PLANS in its
  3-objective surrogate order until B plans are verified.
  (D1: this is what produced 17/6. It differs from the wording "each plan's best placement from latsim as the latency
  objective": the placement is a gene of the search, not a per-plan minimum.)

### Scoring (D2; recommended: the redesign's accounting for every arm)

Each arm's distinct verified plans are scored at both placements (separate, shared), latency at no budget cost, exactly
as the redesign scored its two arms. Alternative: P and J scored as registered in S4 (each verified (plan, placement)
item at its own placement only), L as in the redesign; then L vs P also credits L with the free second placement (for
the same plans, L's point set contains P's), so it would not isolate the search.

Metric (as S4): hv3 ratio = hv3(accuracy, API cost, p95) of the scored points / hv3 of every (plan, placement) point of
the setting, reference (max cost, max p95 over all points of the setting at that load, accuracy 0).

Tie rule (as S4): per cell (setting x load x budget), the paired difference over the 30 seeds; WIN if its mean > tau =
0.0134 HV ratio and its 95% t CI excludes 0; LOSS symmetric; otherwise TIE.

### Data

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

### Hypotheses and decision rules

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

### Stated in advance

- Most cells may be ties (32 of 55 in the redesign). The searches are nearly deterministic on 32/64-plan spaces
  (50-generation archives cover the space), so CIs are near 0 and tau decides most cells.
- 66-75% of the latency truth is latsim rev1, and L's search uses latsim frozen; agreement between the two versions can
  favor L. The measured-only secondary shows this.
- Reproduction gate before any S4b score: the redesign (job_s4_redesign at 5572a92e) rerun on the 11 settings must
  reproduce results/search/exploratory/s4_redesign_plans_only.csv bit for bit; otherwise stop and report.
- No model calls; offline replay of recorded data only. Every deviation goes to the fairness log before its result is
  read.

## Node inventory (Step 1)
CHI@TACC compute_cascadelake_r (PI: c06-19; OS hostname `agentqo-test`), lease ends 2026-12-19 00:43 CT.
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
A BACKUP WARNING line appears here if no complete verified backup exists for 24 h. Last verified: 2026-12-13 07:50 CT (28,159 files, incl. SECONDARY, node logs, .repro_node).

## Waiting for the PI
1. S4b D1 (arm L): L = the exploratory code's arm (3-objective NSGA-II with a placement gene, verifying distinct plans),
   which produced 17/6, rather than "each plan's best placement as the latency objective". Recommended: as the code.
2. S4b D2 (scoring): every arm's verified plans at both placements (the redesign's accounting; recommended), or P and J
   as registered in S4 (then L vs P also credits L's free second placement).
3. S4b D3 (latency inside the searches): latsim frozen K = 16 as in the code (recommended), or the frozen tag at the
   test K.
4. S4b D4 (latency truth for plans X1b did not time): latsim rev1 at the test K (recommended), or frozen. Then approve or
   edit the text; I tag prereg-s4b-v1 only after that.
5. Item 3 part 2 (cc_gittins_3d): it does NOT depend on the running jobs. Item 3 takes only PRIMARY 10% rows; on
   complex_q15_7 and math_tiers cc_gittins_3d hit the cap (no PRIMARY 10% row, so not in item 3), and x3_cross_family is
   not an item-3 setting. Its 140 jobs (7 settings, 1.7 CPU-h) have final inputs. Start now? (Entry 72 has no qNEHVI
   part.)
6. 4-hour exploratory: 2 of its 6 jobs would miss the 18:00 CT sync (schedule above). Options, registered work first:
   (a) keep the plan: seed 0 plus the seed-1 job that ends before 18:00 CT; the rest is "exploratory: not run (lease)";
   (b) speed up the registered batch so it starts ~1-2 days earlier (each changes a standing rule):
       - cost_aware_qnehvi (peak 5 GB on the 729 tables, LIGHT by memory) in its own slots instead of the 2-slot qn729
         rotation (qn729 ~35 h -> ~24 h), and its 20 complex_q15_7 jobs alongside the alone phase if their seed 0 stays
         under 6 GB (alone phase ~60 h -> ~40 h);
       - complex_q15_7 qnehvi/qnehvi_3d 2 at a time if their seed-0 peak is under ~70 GB (two under 80% of RAM);
       - cc_gittins_3d 2 at a time once qn729 is done (peak 52 GB);
       with all three, the registered batch would end ~Dec 16 and all 6 exploratory jobs fit;
   (c) a second short lease (~1 day, one node) for the exploratory run (or the alone phase, if it slips).
   Recommended: (b), first bullet (memory-safe), plus measuring the complex_q15_7 seed-0 peaks for the second.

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

# STATUS (updated 2026-12-13 07:55 CST)

Branch baselines-icml. Prompt B is running on the node since 09:53 CST (15:53 UTC), commit a5d7ed6. PI decisions A, B, C
and the run configuration are logged in fairness log 93-96 (before launch). Commands: CHAMELEON_RUNBOOK.md.

## Running now
- Node (46 jobs at most, one per physical core, fairness log 96a): governor; SCOPE reproduction seeds 42, 44, 46 (entry
  93); determinism runs rep1 and rep2 (entry 95), then the light batch (llmselector, agentopt, malbo; 30 slots); qn729
  (qnehvi, qnehvi_3d, cost_aware_qnehvi on math_tiers and x3_cross_family, 2 at once); heavy (cc_gittins_3d queued pairs,
  3); capq (the pairs capped on the Mac under background QoS: ape_k, ape_k_3d, ege_sh_3d, ege_sr_3d; 8).
- Waiting by rule: the SCOPE batch (after the node SCOPE verdict, PASS only); the complex_q15_7 qNEHVI jobs (last, alone).
- Mac: the SCOPE seed-42 rerun (pid 99385, additional evidence, entry 93) and the governor (pid 16125).
- Moved before the node batch (never deleted): the Mac files of qnehvi, qnehvi_3d, cost_aware_qnehvi (28 each),
  ConfigOptimizer and SCOPEOptimizer (45 each) -> third_party/.work/superseded/mac_<method>/ on both machines.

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
| item 3 (exploratory, entry 72) | after that |
| S4b steps 0-1 (draft, then wait) | after item 3 |
| exploratory 4-hour cap, cc_gittins_3d seeds 0-1 (seed 0 only if < 26 h left), 1 at a time | LAST on the node; synced and backed up before Dec 18 18:00 CT (fairness log 101, 103) |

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
- Nothing now.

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

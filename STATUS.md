# STATUS (updated 2026-12-12 10:00 CST)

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
| A. node SCOPE reproduction (42, 44, 46) | 46 done (below); 42, 44 running |
| C. determinism check | done: 45/45 byte-identical (fairness log 97) |
| light batch | running since 10:03 CST |
| cap confirmations, cc_gittins_3d, qNEHVI 729 | running |
| SCOPE batch | waits for the node verdict |
| complex_q15_7 qNEHVI (alone) | last |
| analyze.py, fidelity, reproduction checks, errors, CPU seconds | after the batch |
| item 3 (exploratory, entry 72) | after that |
| S4b steps 0-1 (draft, then wait) | last |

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

## Node SCOPE reproduction, interim (2026-12-12 11:15 CST; fairness log 93, 98)
- Seed 46 (node): first 10 recommendations identical to the published SCOPEOptimizer++_text-to-sql_46.json (timestep and
  config); the 11th has the same config at timestep 4,589 vs 5,057 published; at iteration 11 the run then asks for a
  config that is not in their released cache ({gemini-2.5-flash-lite, gemini-2.5-flash-lite, gemini-3-flash, gemma-3-12b},
  32 queries), so it stops (NOT IN CACHE) with 11 recommendations vs 89 published. The first attempt (crashed only when
  saving, entry 98) stopped at the same point, so this is repeatable on the node. Best truly feasible cost: 0.002339 (ours,
  11 recs) vs 0.003994 published for the non-++ file (scope_repro's built-in line; scope_compare is the governing check).
- So the node verdict cannot be PASS (entry 93: PASS needs all three seeds identical in order). Seeds 42 and 44 are still
  running; the final verdict and evidence follow when they end. By the rule, the SCOPE batch then waits for the PI.

## Waiting for the PI
- Nothing now. Note (fairness log 93): the earlier SCOPE rule names PASS and PARTIAL only; I report a run that cannot
  finish from their cache as FAIL (could not reproduce). Note (entry 96a): I run 46 jobs at once, not 92, so two jobs
  never share a physical core (CPU-cap fairness); the qNEHVI memory limit sets the wall time either way.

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

# STATUS (updated 2026-12-12 08:30 CST)

Branch baselines-icml. Details: CHAMELEON_RUNBOOK.md (node commands, prepared), fairness log 87-92, RUNNING.md.
Steps 0-5 of the Chameleon move are done, Step 6 is prepared, **nothing is launched on the node. Waiting for "go" (Prompt B).**

## Running now
- Mac: only the SCOPE seed-42 reproduction rerun (pid 99385, healthy, Iter 47+ of 100, about 0.7 GB; about 7 h left) and
  the memory governor (pid 16125). The batch, backup loop and watcher are stopped (fairness log 90). When the rerun
  FINISHES: scope_compare.py 42 and the PASS/PARTIAL rule of fairness log 63.
- Node: nothing (setup and checks only).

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

## Run configuration (Step 6, prepared, not launched): CHAMELEON_RUNBOOK.md, fairness log 89
92 jobs at most (nproc - 4): light batch 88 + qNEHVI 729-plan 2 (floor(0.7 x 187 / 55)) + HEAVY/queued 2; complex_q15_7
qNEHVI jobs last and alone (or "did not run: memory"). Node governor: no start < 20% free, kill a job > 85% RAM, kill the
newest < 10% free. 1 CPU-hour RLIMIT_CPU, single-threaded, default priority, --secondary. Results back every 6 h and at
milestones by scripts/baselines/sync_from_node.sh (Mac-driven, sha256-verified, never overwrites), then backup.sh.
Queue for the node: 12 big-machine pairs (CHAMELEON_QUEUE.md) + 9 pairs capped today at background QoS on the Mac
(default-QoS confirmation, fairness log 87, 90) + the 5 rerun-all methods above + every remaining light job.

## Waiting for the PI
1. **"go" for Prompt B.**
2. SCOPEOptimizer is not identical across machines, so all its production jobs will come from the node. Its seed-42
   reproduction check is finishing on the Mac as asked. Should the seed-42 check also be repeated on the node (where
   SCOPEOptimizer's results will come from) before the SCOPE family runs, or does the Mac check stand?
3. CPU cap across machines: the methods kept from the Mac will have some jobs from each machine. Their outputs are
   identical, but CPU seconds per job differ by machine, so a job near the 1-hour cap could be capped on one and not the
   other. Only weak data so far: copsi complex_q15_7 s0 used 0.79x the Mac's (background-QoS) CPU time; ege_sr_3d
   math_tiers s0 used 1,913 CPU s on the node vs 1,740 s wall on the Mac (its CPU not logged). Accept as is (machine and
   CPU seconds are recorded per job in _jobs_host.csv / the logs), or add a rule now (e.g., a kept-method job within
   10% of the cap on either machine is rerun on the node)?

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

# STATUS (updated 2026-12-12 01:01 CST)

Branch baselines-icml. Details: RUNNING.md, results/v2/B/fairness_log.md (73-78 new since the freeze),
results/v2/B/reproduction_checks.md. Rules for every session: .claude/CLAUDE.md (local, not committed).

## Now (PI decision: the remaining batch moves to Chameleon; this Mac is free for other development)
- Running: ONLY the SCOPE seed-42 reproduction rerun, from scratch (pid 99385, background QoS, about 0.7 GB), and the memory
  governor (pid 4742: start nothing below 40% free RAM; act below 20% or critical; if it acts it also stops the SCOPE
  rerun and writes a line at the end of this file). Memory pressure: normal, about 79% free, no swap.
- SCOPE rerun estimate: it needs about 4-5 CPU hours and has had 25-60% of one core at background priority, so it should
  finish in about 8-20 h (between about 09:00 and 21:00 today). scope_compare.py 42 runs only after it FINISHES.
- Stopped cleanly at 00:52-00:54: the batch (relaunched 00:50, nothing finished), the backup loop, the watcher. Two empty
  .part files were quarantined (third_party/.work/quarantine/stopped_for_chameleon_20261212/). Fairness log 76.

## Finished (results on the Mac, backed up)
- 3,062 baseline jobs ok (results/v2/B/raw/_jobs.csv; per-job CSVs in third_party/.work/raw_parts/). The core group is complete
  on all 17 settings (20 seeds each, LLMSelector's single job included), except cc_gittins_3d on math_tiers,
  x3_cross_family and complex_q15_7 (0 of 20 each: previously wall-capped by swap starvation; they rerun under the CPU cap).
- Backup /Volumes/Shusmoy/AgentQO/baselines_backup_20261211T234548: 7,246 files, shasum -c OK on the copy and on the source;
  the manifest covers every real file (7,246 = 7,246, ._ files excluded). Future backups use cp -RX (no ._ files).
- Split confirmation (registered verdicts final) and exploratory E1-E6: unchanged (fairness log 66-71).

## Left for Chameleon (3,480 batch jobs, about 143 CPU-hours at the old per-job speed; the SCOPE-repo optimizers come on top)
| class | jobs | est. CPU-h | what |
|---|---|---|---|
| LIGHT (< 6 GB) | 2,772 | about 23 | every method on the 14 settings with 32-64 plans |
| HEAVY (6-14 GB) | 60 | 7-60 | cc_gittins_3d on math_tiers, x3_cross_family, complex_q15_7 (8.8-13.8 GB measured); lower bound scaled from the small tables, upper bound if every job uses its full CPU hour |
| OVER 14 GB | 120 | about 42 | qnehvi and qnehvi_3d on the 3 large tables: 35-47 GB measured at 729 plans; about 100-130 GB estimated at 1,024 plans |
| unmeasured, large tables | 528 | about 71 | ape_k(_3d), ege_sh/sr(_3d), copsi, cohv_ucb, cost_aware_qnehvi on the 3 large tables; cost_aware_qnehvi uses the same qNEHVI acquisition (3.6 GB seen at 1% only), so treat it as possibly OVER 14 |
On this Mac the HEAVY class alone, serially at night, would be about 2-15 nights; the OVER-14 class cannot run here at all.
So the heavy plus big-machine work is large: a big-memory node is needed. Sizing goes in CHAMELEON_RUNBOOK.md.
Then: item 3 (fairness log 72) after the batch; S4b steps 0-1 as a draft.

## The 23:35 freeze (fairness log 74, 75, 78)
- Three batch jobs held about 104 GB on the 18 GB Mac. The exact jobs, all seed 0 and all in their 5% budget (1% finished):
  agentopt **qnehvi x3_cross_family** (pid 30298, 43.9 GB, peak 46.8), agentopt **qnehvi math_tiers** (30284, peak
  44.6), agentopt **qnehvi_3d math_tiers** (30294, peak 35.3). Every other job was at 3.6 GB or less; this agent session and
  Terminal were under 0.1 GB. The same qnehvi jobs were running at the 13:46 restart.
- Why: (b) inherent to the method as its authors implemented and configured it, NOT our adapter. Their qNEHVI scores all P
  remaining arms in one batched BoTorch call against a baseline of all P arms, so memory grows with about P^3. P is 32-64
  on 14 settings (finished in about 200 s), 729 on math_tiers and x3_cross_family, and 1,024 on complex_q15_7. It starts at
  5% because the 4-per-arm warm start (2,916 cells) exceeds the 1% budget (1,458). Our adapter loads the table once and uses
  no pool, no threads and no pairwise structures.
- Time cap: now 1 CPU-hour for every method (fairness log 73, 77). Every job is single-threaded (checked per environment:
  torch intra-op 1, BLAS 1). No method starts subprocesses on our code paths. LLMSelector uses in-process Python threads,
  which RLIMIT_CPU sums.

## Waiting for the PI
1. **Big-machine queue** (results/v2/B/raw/_big_machine_queue.txt: qnehvi and qnehvi_3d on math_tiers and x3_cross_family;
   complex_q15_7 belongs there by the P^3 estimate). Confirm: run them unchanged on a node with at least about 192 GB of
   RAM (complex: about 100-130 GB per job, so one at a time). Or approve a memory-only change, scoring candidates in chunks
   with the same sampler: identical in exact arithmetic, but it changes their code path, so it would need a byte-identity
   check first. Or report them as "did not run: memory".
2. **cost_aware_qnehvi on the 3 large tables**: big-machine queue as well (same acquisition), or LIGHT/HEAVY until measured?
3. **CHAMELEON_RUNBOOK.md**: written tomorrow morning (read-only), covering all remaining batch jobs, item 3 and S4b.
4. **Spotlight** is reindexing after the crash (mds/mdworker at 50-100% CPU), which slows the SCOPE rerun and backups.
   Excluding /Volumes/Shusmoy and third_party/.work from Spotlight is a system setting: your call.

## Governor actions (appended automatically; none so far)

# STATUS (updated 2026-12-12 00:52 CST)

Branch baselines-icml. Details: RUNNING.md (PIDs, modes, resume), results/v2/B/fairness_log.md (73-75 are new),
results/v2/B/reproduction_checks.md. Standing rules for every session: .claude/CLAUDE.md (local, not committed).

## The 23:35 freeze: what happened (fairness log 74, 75)
- Mac: 18 GiB RAM, 11 cores (5 performance + 6 efficiency). At the freeze about 114 GB was in use, almost all swap.
- Cause: **agentopt qNEHVI on the two largest tables**. Jetsam reports of 23:19-23:23 show three batch jobs holding
  about 104 GiB. The most likely culprit: **qnehvi, x3_cross_family, seed 0, in its 5% budget** (1% done, 1,458 evals),
  at 43.9 GiB (peak 46.8). Next: qnehvi math_tiers s0 (peak 44.6 GiB) and qnehvi_3d math_tiers s0 (peak 35.3 GiB), both
  in the 5% budget. All other jobs were at 3.6 GiB or less; this agent session and Terminal were under 0.1 GiB.
- The 13:46 restart (entry 44: kernel watchdog panic) had the same qnehvi jobs running. At 20:28, before the 20:53
  stop, cc_gittins_3d on the three largest tables held 12.8-13.8 GiB per job.
- Now: those 4 qnehvi/qnehvi_3d pairs (80 jobs) are in the run-alone queue, not in the batch; a memory governor
  enforces free-memory limits and a 16 GiB per-job limit; day/night modes.

## Time cap: now CPU time (fairness log 73, a DEVIATION)
- The registered 1-hour cap was wall-clock. All 9 time-capped jobs (cc_gittins_3d s0-s2 on math_tiers, x3_cross_family,
  complex_q15_7) were swapping: about 1,300 CPU seconds used after about 54 wall minutes. Now: 1 hour of CPU time for every
  method. Those 9 and their 65 skipped seeds rerun now. A CPU cap reached under background QoS is not final; it is
  decided by a run at default QoS, alone. AgentQO: all 340 jobs use at most 4.82 CPU s, so nothing changes for it.

## Running (day mode, since 00:50)
- Batch, non-SCOPE (pid 99383): 3,062 jobs ok before; 3,400 left in the batch plus 80 in the run-alone queue.
- SCOPE seed-42 reproduction rerun from scratch (pid 99385). Governor 99381, watcher 99389, backup loop 99387.
- Post-freeze backup: /Volumes/Shusmoy/AgentQO/baselines_backup_20261211T234548 (7,246 files, shasum -c OK on the copy and on
  the source). 10 .part files quarantined in third_party/.work/quarantine/interrupted_20261212/.

## Estimated finish (rough, +-50%)
About 172 job-hours left at the old per-job speed. Efficiency cores roughly halve that speed. The first block is the 60
cc_gittins_3d jobs on the 3 largest tables (up to 1 CPU hour each, about 14 GiB each), which the governor lets run only one
at a time, in any mode.
- Day mode throughout (2 jobs): about 9-10 days (around Dec 21-22).
- Night mode throughout (6 jobs): about 6-7 days (around Dec 18-19). Night only at night: about 8 days.
- SCOPE seed-42 rerun: about 8-12 h at background priority (around 09:00-13:00 today); the batch does not wait for it.
- Not included: the run-alone queue (80 qnehvi jobs, see decision 1).

## Next, by rule
- SCOPE seed-42 done -> scope_compare.py 42 -> PASS (provisional) and seeds 44, 46, or PARTIAL and wait (rule of entry 63).
- Batch done and seed 42 resolved -> item 3 (fairness log 72) -> S4b steps 0-1 as a draft for approval.

## Waiting for the PI
1. **qNEHVI run-alone (80 jobs).** Alone, these jobs still reach 35-47 GiB in the 5% budget and grow further at 10% and
   30%. The 16 GiB rule will kill them even when they run alone. Options: (a) let the run-alone pass exceed 16 GiB (heavy
   swap on this Mac; risk of another freeze; internal disk has 73 GiB free); (b) report qnehvi and qnehvi_3d on math_tiers
   and x3_cross_family as "did not run: memory" in summary.md; (c) another machine.
2. **cc_gittins_3d on the 3 largest tables (60 jobs, about 14 GiB each)** comes first and blocks the batch to about one
   job at a time for days. Option: move these 3 pairs to the run-alone queue too, so the rest of the batch runs 2 or 6 at a
   time now. The cost: their results arrive last.
3. **Spotlight** is indexing the backup drive and the repo after the crash (mds/mdworker at 50-100% CPU), which slows
   backups (the post-freeze one took about 1 h). Excluding /Volumes/Shusmoy and third_party/.work from Spotlight is your
   call: it is a system setting outside AgentQO.
4. Batch pool: you asked for `--jobs 2`; it runs `--jobs 6` with the mode gating it to 2 in day mode, so night mode can use
   6 without a restart (fairness log 75). Say if you want a literal `--jobs 2` (night mode would then need a restart).

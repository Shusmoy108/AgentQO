# STATUS (updated 2026-12-12 01:06 CST)

Branch baselines-icml. Details: RUNNING.md (PIDs, modes), CHAMELEON_QUEUE.md (the jobs that move), fairness log 73-79,
reproduction_checks.md. Rules for every session: .claude/CLAUDE.md (local, not committed).

## Running now (DAY mode, light jobs only; another development session uses this Mac overnight)
- Batch, LIGHT jobs only (pid 16127, since 01:04; --jobs 6 gated to 2): 3,240 jobs. At background priority, 2 at a time,
  about 2.5-3 days (about 76 CPU-hours at the old per-job speed). 3,062 jobs were done before.
- SCOPE seed-42 reproduction rerun, from scratch since 00:50 (pid 99385, about 0.7 GB): about 8-20 h. When it FINISHES:
  scope_compare.py 42 and the rule of fairness log 63 (PASS provisional -> seeds 44 and 46; PARTIAL -> evidence here, wait).
- Memory governor (pid 16125): start nothing below 40% free RAM; below 20% or critical, kill the newest batch job; any
  job above 6 GB is killed and its pair joins the Chameleon queue. SCOPE is stopped only if memory stays critical with no
  batch job left. Every action is appended at the end of this file with the time and free RAM.
- Backup loop (pid 16129, every 8 h, cp -RX) and watcher (pid 16131).

## Moves to Chameleon (setup 2026-12-12 06:00): CHAMELEON_QUEUE.md
240 jobs = 12 pairs x 20 seeds, all agentopt on math_tiers, x3_cross_family, complex_q15_7:
- qnehvi, qnehvi_3d: 45-55 GB / 35-45 GB per job at 729 plans, 100-150 GB at 1,024 (est.). CPU cap expected.
- cc_gittins_3d (HEAVY, 7-14 GB), including all 9 wall-capped reruns. 0.4-1 CPU-hour each.
- cost_aware_qnehvi (precaution, same qNEHVI acquisition): >= 3.6 GB, later budgets unmeasured. CPU cap likely.
- Node: at least 192 GB RAM (one 1,024-plan qNEHVI job at a time), 256 GB or more better.

## Waiting for the PI
1. **SECONDARY capture for cc_gittins_3d (fairness log 82).** cc_gittins_3d runs once to its own stop and its budget rows
   exist only at the end, so a capped job's completed budgets can be captured only with a pass-through wrapper around its
   internal functions (no file of theirs edited; the same kind as the winner's-curse recorder of fairness log 72). Per your
   condition this is NOT done. Allow the wrapper, or keep SECONDARY for cc_gittins_3d to "seeds 1-19 run after a capped
   seed 0" only? (The per-budget methods qnehvi, qnehvi_3d and cost_aware_qnehvi need no wrapper: their completed budgets
   are already flushed to the .part; only run_baselines.py, ours, changes, before the Chameleon run.)

## Decided (2026-12-12; fairness log 79-84)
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

# STATUS (updated 2026-12-11 23:24 CST)

Updated after each milestone (SCOPE seed-42 comparison, SCOPE 44/46, batch end, item 3). Branch baselines-icml.
Details: RUNNING.md (PIDs, resume commands), results/v2/B/fairness_log.md, results/v2/B/reproduction_checks.md.

## Finished
- Split confirmation (prereg-split-v1): full run 180/180 ok, 0 errors; registered verdicts final. HS1 not held
  (HS1a held: failure AQ-split 16.1% vs AQ-full 36.7%, McNemar p = 3.0e-9; HS1b not held: median extra-cost share 100%).
  HS1-B held (bias_A +5.20 [+4.49, +5.96], bias_B +0.15 [-0.42, +0.73]); not held without MATH-500.
  results/split_confirmation/summary.md (fairness log 66-70).
- Exploratory: E1-E6, confound check with threats section (fairness log 71): E6 within-run selection effect
  +5.05 [+4.24, +5.90]; new-problem scoring confounded by run-to-run shifts of 1-2.6 points and by max-model-len
  8192 -> 4096 in 3 settings (Phi about +4 points for cheap plans).

## Running
- Baseline batch, non-SCOPE (pid 26534): 3,061 jobs ok, 15 exit 1, 9 time cap, 65 skipped after a capped seed 0.
- SCOPE seed-42 reproduction rerun (pid 26531): Iter 52 of 100.
- 8-hour verified backup loop (pid 26537).

## Next, by rule
- SCOPE seed-42 done -> scope_compare.py 42. Match -> PASS (provisional), seeds 44 and 46 detached, SCOPE batch jobs
  labeled provisional. No match -> PARTIAL with evidence here, and wait for the PI.
- Batch done and seed 42 resolved -> item 3 (baselines' winner's curse, fairness log 72): baseline_record_all.py,
  then baseline_curse.py.

## Waiting for the PI
- Nothing.

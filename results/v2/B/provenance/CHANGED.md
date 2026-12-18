# Every number that changed in the node reruns (fairness log 158-168)

No registered verdict changed. Old = the committed (Mac or lease-VM) output; new = the node output the paper uses.
Changes up to 1e-9 (floating-point rounding, max 2.2e-16 in P6, 4e-10 in latsim) are listed per file in
<group>/compare.csv and not repeated here. Timing columns (wall_s, abacus_dp_s, abacus_layers_s), absolute paths,
generation times and commit lines are not results and are left out.

## Baseline batch (fairness log 158; results/v2/B/node_rerun/compare.csv)
- BayesianOptimizer (SCOPE repo): 45 rerun, 24 identical, 8 within 1e-9 (usd_spent ~1e-13), 13 differ (plans chosen
  or usd_spent; e.g. math_tiers s0 eps 0.05: 0.941 USD, math_q15_7 s0 eps 0.05: 0.808 USD; old/new per row in compare.csv).
  The 9 merged scope_BayesianOptimizer/<setting>.csv files follow. Every other method: identical.

## latsim rev2 (groups latsim_rev2, latsim_report)
The rev2 refit (agentqo.latsim.rev2, a16 least-squares) stops after 26 function evaluations on the node, 27 on the Mac.
| quantity | old | new |
|---|---|---|
| a16_fit mean_log_residual_fitted | -0.004998 | -0.004969 |
| a16_fit rmse_log_fitted | 0.1109749 | 0.1109751 |
| pair beta shared Qwen2.5-14B -> Qwen2.5-7B | 1.764474 | 1.764447 |
| pair beta shared Qwen2.5-1.5B -> Qwen2.5-14B | 0.860628 | 0.860829 |
| pair beta shared Qwen2.5-7B -> Qwen2.5-14B | 1.121867 | 1.122049 |
| pair beta shared Qwen2.5-14B -> Qwen2.5-1.5B | 2.593836 | 2.594073 |
| rev2 predictions (p50/p95, seconds) | | max change 0.0166 |
| rev2 X1 per-plan errors | | max change 0.0027 |
| rev2 X1 by plan type / by setting / pooled | | max change 8.1e-5 / 6.3e-5 / 1.05e-5 |
| compare/X1_by_setting.csv (rev2 columns) | | max change 4.6e-5 |
| report_tables.md (3-decimal cells) | | max change 0.001 |
rev2's X1b tables, and every frozen and rev1 table: within 1e-9. Old/new per cell: latsim_report/compare.csv and
node_outputs/.

## latsim frozen and rev1 predictions (not paper numbers themselves)
- frozen predictions: 7 of 32,535 p50/p95 values change by up to 1.3e-7 s (relative 7e-8).
- rev1 predictions: 7 p50 and 21 p95 values change by up to 9.7e-7 s (relative 4.4e-7).
Every fidelity table built from them is within 1e-9.

## Search
- results.csv (registered S1-S4 runs): hv_ratio, hv3_ratio, igd, regret, n_verified identical in all 28,050 runs;
  surrogate_rho (a diagnostic of the surrogate) changes in 64 runs of nsga2_active_m3 (complex_q15_7, math_tiers),
  max 0.0046 (math_tiers B 20% seed 11: 0.901106 -> 0.896532); summary means of surrogate_rho by at most 0.00015.
- Interaction sweep (SIMULATED, exploratory): nsga2_active's verified plans differ in 287 of 10,800 runs (hv_ratio max
  0.255 in one run); 15 rows of the other methods move with the best-known front of their instance.
  SCALABILITY_INTERACTION.md: cells by at most 0.007 (e.g. 20 agents x1: +0.008 -> +0.001); all 120 W/T/L labels unchanged.
- Next-best fairness check (SIMULATED, exploratory): 305 of 12,600 runs; FAIRNESS_NEXTBEST.md cells by at most 0.007;
  all 240 W/T/L labels unchanged.
- S6(b) (registered, SIMULATED): nsga2_active differs in 51 of 1,680 runs. Cells (active mean / CI low / CI high):

| agents | scale | B | old active | new active | old CI | new CI | decision (old = new) |
|---|---|---|---|---|---|---|---|
| 20 | 1 | 100 | 0.885531 | 0.885937 | [0.009473, 0.040112] | [0.009504, 0.040891] | fail |
| 20 | 1 | 200 | 0.914960 | 0.915607 | [0.025153, 0.061318] | [0.025376, 0.062387] | PASS |
| 20 | 2 | 100 | 0.850727 | 0.850818 | [0.019289, 0.058882] | [0.021119, 0.057233] | PASS |
| 20 | 2 | 200 | 0.888510 | 0.888670 | [0.037100, 0.084263] | [0.037446, 0.084238] | PASS |
| 30 | 1 | 100 | 0.855074 | 0.855233 | [-0.010893, 0.019626] | [-0.010517, 0.019568] | fail |
| 30 | 1 | 200 | 0.906438 | 0.906466 | [0.030767, 0.070271] | [0.030776, 0.070318] | PASS |
| 30 | 2 | 100 | 0.821051 | 0.821774 | [0.004960, 0.040915] | [0.005635, 0.041685] | fail |
| 30 | 2 | 200 | 0.890689 | 0.890461 | [0.057883, 0.111591] | [0.057596, 0.111422] | PASS |

S6(b): 5 of 8 cells PASS, PARTIAL, as registered (tau = 0.0134).
- Figures: re-drawn with matplotlib 3.11.2 (the committed ones were drawn with 3.10.3); same data.

## Reproduction checks (third_party/.repro_node)
- Atlas's own check: 19 of 25 files match on the node (20 of 25 on the Mac); the extra differing file is
  VIC_profiling_cost.csv.

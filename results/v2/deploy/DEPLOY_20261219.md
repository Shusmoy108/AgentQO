# End-to-end deployment cost: registered analysis prereg-deploy-v1 (2026-12-19)

Registration: prereg/deployment_cost.md, tag prereg-deploy-v1 on commit cbf4ceccb, amended before tagging per the PI's option B
(fairness log 186, 187). Run: scripts/v2/deploy_cost.py at commit bae67c8ac on the Chameleon node (host agentqo-test,
Intel Xeon Gold 6240R @ 2.40GHz, 187 GiB), 2026-12-19 UTC. The first run crashed in the SCOPE best-eps step, after the
deployments were computed and before anything was written or printed. Fixed as fairness log 188 (technical), then rerun.
Exit 0, no comparator crashed (crashes.txt).
Every number below comes from the node's files in results/v2/deploy/: tests.csv, methods.csv, per_cell.csv, deployments.csv,
excluded_cells.csv and s6_latsim_throughput*.csv. Each file's first line records host, CPU, commit and tag.

Grid: 6 settings x 16 requirement cells x 20 seeds = 1,920 deployments per method and budget. No cell was excluded: some
(plan, placement) pair meets both limits in every cell, for eval truth and for new-split truth.
The frozen latsim p95 reproduced results/latsim/predictions.csv exactly for every (plan, placement), as the script checks.

## 1. Registered verdicts, primary budget 10%

D1 = mean log(cost_AgentQO / cost_B) over cells where both deployments are feasible; % = exp(D1) - 1.
D2 = AgentQO's feasible rate minus B's. Intervals: 95%, cluster bootstrap over (setting, seed), 10,000 resamples.

| comparator | both feasible | D1 (%) | D1 95% CI (log) | D1 holds | feasible AgentQO / B | D2 (pts) | D2 95% CI (pts) | D2 holds | DEP |
|---|---|---|---|---|---|---|---|---|---|
| CC-Gittins 2 obj. | 1588 | -1.6 | [-0.038, +0.005] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| CC-Gittins 3 obj. | 1588 | -0.2 | [-0.022, +0.017] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| MALBO | 1588 | -8.2 | [-0.114, -0.056] | yes | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| SCOPE eps 0.01 | 1588 | +15.5 | [+0.113, +0.177] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| SCOPE eps 0.02 | 1588 | +15.5 | [+0.113, +0.177] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| SCOPE eps 0.05 (= best eps) | 1588 | +16.2 | [+0.120, +0.182] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| LLMSelector | 1588 | +1.0 | [-0.031, +0.052] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| APE-k 3 obj. | 1588 | +0.6 | [-0.014, +0.027] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| random questions | 1588 | -0.5 | [-0.026, +0.014] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | **fails** |
| best baseline (after the fact; not tested) | 1588 | +18.1 | [+0.140, +0.196] | no | 82.7 / 100 | -17.3 | [-21.9, -13.1] | no | fails |

**DEP fails against every comparator at 10%. Under the registration, no overall claim can be made.**
D1 holds only against MALBO. D2 fails against all of them.

Budget 5% (secondary): the same picture. AgentQO is feasible in 73.1% of deployments and every baseline in 100%:
D2 = -26.9 pts [-32.3, -21.5]. D1 holds only against MALBO (-10.0%, [-0.138, -0.074]). Against SCOPE it is +15.0%
(every eps; best eps the same). The others lie between -1.0% and +0.3%, and no CI excludes 0. DEP fails against all.

Why D2 fails. Under option B every baseline chooses with true accuracy, true p95 and true cost, so it is feasible in 100% of
deployments by construction. Its fallback, all-large, meets both limits in every cell. AgentQO chooses with its own
estimate (est) and latsim. All 332 of its infeasible deployments at 10% (516 at 5%) are plans it reported, not fallbacks.
Its feasible rate is the same at every latency ceiling c and rises with d: 75.8 / 80.8 / 85.0 / 89.2% for
d = 1.34 / 3 / 5 / 10. So the failures come from the accuracy floor: est puts the chosen plan above the floor and its true
accuracy is below it. Feasible rate by setting (10%): hotpot_iso 87.5, hotpot 63.8, math_granite 75.0, math_phi 91.2,
math_q15_7 88.8, math_q3_14 90.0%.

## 2. Cost / oracle and fallback (primary)

| method | 10%: feasible | cost/oracle (all) | cost/oracle (feasible) | fallback | 5%: feasible | cost/oracle | fallback |
|---|---|---|---|---|---|---|---|
| AgentQO | 82.7% | 1.227 | 1.199 | 24.0% (461) | 73.1% | 1.238 | 23.9% (458) |
| CC-Gittins 2 obj. | 100% | 1.230 | 1.230 | 24.5% (470) | 100% | 1.190 | 37.2% (714) |
| CC-Gittins 3 obj. | 100% | 1.205 | 1.205 | 30.4% (583) | 100% | 1.188 | 36.2% (696) |
| MALBO | 100% | 1.305 | 1.305 | 21.8% (418) | 100% | 1.298 | 39.2% (752) |
| SCOPE eps 0.01 / 0.02 / 0.05 | 100% | 1.020 / 1.020 / 1.015 | same | 0% (0) | 100% | 1.020 (each) | 33.3% (640 each) |
| LLMSelector | 100% | 1.193 | 1.193 | 61.3% (1176) | 100% | 1.196 | 64.4% (1237) |
| APE-k 3 obj. | 100% | 1.211 | 1.211 | 16.4% (314) | 100% | 1.211 | 19.4% (372) |
| random questions | 100% | 1.230 | 1.230 | 16.6% (319) | 100% | 1.210 | 28.4% (546) |
| best baseline (after the fact) | 100% | 1.000 | 1.000 | 54.0% | 100% | 1.000 | 63.5% |

**SCOPE fallbacks (amendment 4).** At 5%, 40 of SCOPE's 120 runs per eps have an empty recommendation list. Across all
3 eps that is 120 of 720 rows (2 budgets x 3 eps x 120), all at 5%. Each falls back to all-large in all 16 cells:
640 of 1,920 deployments per eps, 1,920 of 5,760 over the three eps. These are all of SCOPE's fallbacks.
At 10%, no SCOPE list is empty and SCOPE never falls back. Over both budgets, 1,920 of SCOPE's 11,520 deployments are fallbacks.

## 3. Also reported, not tested (10% unless stated)

**S1, equal information** (AgentQO also chooses by true accuracy, true placement and true cost; compares only the plan sets).
Both methods are then 100% feasible, so D2 = 0 [0, 0] against every comparator.

| comparator | D1 10% (%) | CI hi | DEP 10% | D1 5% (%) | CI hi | DEP 5% |
|---|---|---|---|---|---|---|
| CC-Gittins 2 obj. | -3.7 | -0.017 | holds | -1.7 | +0.001 | fails |
| CC-Gittins 3 obj. | -1.8 | +0.001 | fails | -1.6 | +0.004 | fails |
| MALBO | -9.0 | -0.066 | holds | -9.1 | -0.065 | holds |
| SCOPE eps 0.01 / 0.02 | +14.0 | +0.160 | fails | +12.6 | +0.147 | fails |
| SCOPE eps 0.05 (= best eps) | +14.5 | +0.164 | fails | +12.6 | +0.147 | fails |
| LLMSelector | -0.0 | +0.038 | fails | -1.4 | +0.026 | fails |
| APE-k 3 obj. | -2.3 | -0.001 | holds | -3.6 | -0.012 | holds |
| random questions | -3.7 | -0.018 | holds | -3.3 | -0.012 | holds |
| best baseline (after the fact) | +16.1 | +0.174 | fails | +14.7 | +0.162 | fails |

**S2, naive placement for baselines** (the baseline always deploys on one fixed placement; AgentQO as in the primary).
- Always separate: baselines are 99.2-100% feasible, so D2 fails against all.
  D1 holds against CC-Gittins 2 obj. (-3.5%), CC-Gittins 3 obj. (-2.7%), MALBO (-13.3%), APE-k (-2.4%) and random (-2.3%).
  It does not hold against LLMSelector (-4.4%, CI hi +0.002) or SCOPE (+13.3 to +13.8%). DEP holds against none.
- Always shared: baselines are 60.8-95.8% feasible.
  D2 holds against all except SCOPE: lower bounds +11.3 to +15.5 pts for CC-Gittins 2 and 3 obj., MALBO, APE-k and random,
  and -1.4 pts for LLMSelector. SCOPE: lower bound -17.9 / -16.5 pts.
  D1 holds against none: MALBO -1.4% (CI hi +0.014); the others +1.4 to +16.1%. DEP holds against none.

**S3, accuracy truth on new problems** (5 settings, without math_q3_14). AgentQO 84.6% feasible against 96.3-100% for the baselines.
D1 holds only against MALBO (-5.0%). SCOPE is +18.8 to +19.2%. DEP holds against none.

**S4, AgentQO safe mode** (the split-confirmation pick, ref all-large, estimate B_acc; 5 settings, 200 runs, every run with a pick).
AgentQO is 100% feasible, so D2 = 0.
DEP holds against CC-Gittins 2 obj. (-12.5%), CC-Gittins 3 obj. (-10.6%), MALBO (-15.2%), LLMSelector (-5.3%),
APE-k (-11.2%) and random questions (-12.6%). It fails against SCOPE (+8.8%, every eps) and the best baseline (+8.8%).

**S5, same deployment / both all-large** (primary, 10%):

| comparator | same (plan, placement) | both all-large |
|---|---|---|
| CC-Gittins 2 obj. | 37.0% | 15.8% |
| CC-Gittins 3 obj. | 36.6% | 17.0% |
| MALBO | 15.8% | 17.0% |
| SCOPE (each eps) | 20.0% | 24.0% |
| LLMSelector | 18.5% | 20.1% |
| APE-k 3 obj. | 37.5% | 15.8% |
| random questions | 43.4% | 18.2% |
| best baseline | 23.1% | 23.7% |

**S6, latsim throughput error** (predicted = K / predicted mean, Little's law; |pred/meas - 1|):

| setting | separate: mean error | within 10% | median pred/meas | shared: mean error | within 10% | median pred/meas |
|---|---|---|---|---|---|---|
| hotpot_iso_q15_7 | 0.058 | 87.5% | 1.027 | 0.036 | 93.8% | 0.979 |
| hotpot_q15_7 | 0.076 | 75.0% | 1.001 | 0.076 | 71.9% | 0.926 |
| math_granite | 0.313 | 0% | 1.281 | 0.178 | 10.9% | 1.174 |
| math_phi | 0.282 | 0% | 1.282 | 0.118 | 45.3% | 1.105 |
| math_q15_7 | 0.305 | 0% | 1.291 | 0.158 | 15.6% | 1.150 |
| math_q3_14 | 0.289 | 0% | 1.284 | 0.127 | 40.6% | 1.110 |

**Per-setting D1 signs** (primary, 10%; mean log ratio over both-feasible cells; negative = AgentQO cheaper):

| comparator | hotpot_iso | hotpot | math_granite | math_phi | math_q15_7 | math_q3_14 | negative |
|---|---|---|---|---|---|---|---|
| CC-Gittins 2 obj. | -0.098 | -0.008 | -0.069 | -0.020 | +0.051 | +0.038 | 4/6 |
| CC-Gittins 3 obj. | -0.061 | +0.047 | -0.055 | -0.027 | +0.045 | +0.042 | 3/6 |
| MALBO | -0.045 | -0.019 | -0.134 | -0.159 | +0.016 | -0.157 | 5/6 |
| SCOPE eps 0.01 / 0.02 | +0.004 | +0.172 | +0.169 | +0.154 | +0.438 | -0.059 | 1/6 |
| SCOPE eps 0.05 (= best eps) | +0.004 | +0.172 | +0.169 | +0.154 | +0.438 | -0.027 | 1/6 |
| LLMSelector | -0.022 | +0.090 | -0.064 | +0.015 | +0.208 | -0.156 | 3/6 |
| APE-k 3 obj. | -0.049 | +0.057 | -0.127 | +0.010 | +0.088 | +0.050 | 2/6 |
| random questions | -0.042 | +0.067 | -0.095 | +0.000 | +0.005 | +0.039 | 2/6 |
| best baseline | +0.004 | +0.172 | +0.169 | +0.154 | +0.438 | +0.065 | 0/6 |

Per-cell tables by d and c, for every variant, budget and method: per_cell.csv.

## 4. Flags

1. **The registered claim fails.** DEP fails against all 7 comparators at 10% and at 5%. The failing part is D2.
   Option B gives baselines true accuracy, so they are 100% feasible by construction. AgentQO's est-based choices are
   below the floor in 17.3% of deployments (10%) and 26.9% (5%). This is the cost of choosing on estimates against
   competitors given perfect information. The registration states that this favors the baselines.
2. **SCOPE is cheaper than AgentQO in every variant**: by 14-16% in the primary, 14.5% in S1 and 8.8% in S4. With true
   accuracy, SCOPE deploys at 1.5-2% above the oracle. At 10%, SCOPE's list of every plan recommended so far is long:
   mean 11.1 plans per run, max 59, against AgentQO's 5.6. Choosing by true accuracy from a long list comes close to the
   oracle. This is the registered rule, applied as written.
3. **AgentQO's own plan set (S1) beats 4 of 7** on cost at 10%: CC-Gittins 2 obj., MALBO, APE-k and random. Under equal
   information it does not beat CC-Gittins 3 obj., LLMSelector or SCOPE. Not a registered test.
4. **Safe mode (S4) passes DEP against 6 of 7** (all but SCOPE): 100% feasible and 5-15% cheaper. Not a registered test.
5. **latsim overpredicts throughput on math**: median +28-29% on separate GPUs, with no plan within 10%; +11-17% on shared.
   On HotpotQA it is within about 8%. AgentQO's predicted costs on math are therefore too low. That affects which placement
   it chooses. It does not affect feasibility: AgentQO's feasible rate does not depend on the latency ceiling.
6. Leave one setting out (10%, primary): D1 against MALBO holds in 6/6, against CC-Gittins 2 obj. in 2/6, and against
   every other comparator in 0/6. Without cells where B fell back, D1 also holds against LLMSelector (-15.4%),
   CC-Gittins 2 obj. (-3.8%) and 3 obj. (-3.0%). D2 still fails. Not registered.
7. Operational: the first run crashed (pandas groupby.apply drops the grouping column; fairness log 188). Nothing was
   written or printed before the crash, and the rule did not change. The node keeps its pre-rewrite copies of the old
   tags (fairness log 175), so only prereg-deploy-v1 was fetched; the node checkout is at origin/baselines-icml.

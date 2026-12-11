# Baseline comparison: registered hypotheses

Registered 2026-12-11, with the tag `prereg-baselines-v1`, before any method (AgentQO included) ran on the replay
tables. AgentQO is frozen in `prereg/agentqo_frozen_config.yaml`. Anything not listed here is **exploratory**.

## What was already known
The recorded data existed and had been analysed before this registration: H1-H8, S1-S6 and X1-X11, including all 17
settings' plan accuracies. tau = 1.34 points and the search settings come from that work, so AgentQO has a home advantage
on every setting except the two X11 tasks, whose AgentQO tests were registered before their data existed. The scale of the
tables (plans, problems, cheapest and costliest plan, cost of n+1 runs) was inspected while planning this comparison.
No baseline had been run on them. The code in this commit ran on toy tables only.

## Common rules
- Settings: the 17 in `agentqo/baselines/tables.py` (`SETTINGS`). New-problem settings: 9. X11 subset: math500_q15_7, code_c15_7.
- Budget unit: one distinct plan x problem evaluation on the eval split. A repeat of the same cell is free, for everyone.
  A budget of b% is b% of plans x eval problems. All evaluations a method asks for are charged, setup included.
- A method that runs past the budget is stopped there and answers with what it had recommended by then.
- Seeds 0-19 for every stochastic method.
- A method's answer is the set of plans it recommends. It is scored on the plans' full eval accuracy and cost.
  For constrained optimizers (SCOPE and the SCOPE-repo versions) it is every plan recommended so far (generous), for each eps in
  {0.01, 0.02, 0.05}; each eps counts as a separate baseline, so "best baseline" takes the best eps.
- Methods with their own stopping rule (LLMSelector, SCOPE) are also reported at natural stopping cost; in HB1 they are
  eligible at a budget only with what they had within it.
- Hypervolume: 2 objectives, reference = 1.1 x the costliest plan's cost, accuracy 0. 3 objectives: also 1.1 x the largest
  measured p95 in the group. Secondary column: the repo's earlier definition (1.0 x). Ratio = to the exhaustive eval front.
- A baseline whose own published result cannot be reproduced is left out (results/v2/B/reproduction_checks.md).
- CIs: 10,000 bootstrap resamples of settings and seeds, seed 0. PASS/FAIL uses the point estimates.

## HB1 (accuracy-cost search)
At budgets of 5% and 10% of exhaustive plan x problem evaluations, AgentQO's verified front reaches a mean hypervolume
ratio within 0.02 of the best baseline in at least 70% of settings.
- Mean over 20 seeds. "Best baseline" is picked per setting and budget among ALL non-AgentQO methods, the fixed references
  (all_small, all_large, structural rule, random search) included. PASS needs at least 70% at 5% and at 10%.
- The structural rule evaluates nothing; its answer is all of its prefix plans. Also reported without the references.

## HB2 (placement-aware latency)
With the same plan selector, fronts chosen with latsim latency have higher hypervolume, scored on MEASURED p95 only, than
fronts chosen with (a) Atlas's own latency estimate and (b) isolated mean per-call latency, in at least 70% of
setting x placement groups with measured data.
- Groups: the 14 X1 groups (K = 16; separate, shared). Candidates: the group's measured plans. Selector: the 3-objective
  Pareto set on (eval accuracy, cost, estimated p95). Strictly higher; ties do not count. PASS needs both (a) and (b).
- Atlas: its stage-profile composition with its default percentile, p99. Profiles: isolated (separate-GPU) calls at K = 16, in
  `results/v2/B/tables/isolated_profiles.parquet`. X1b (K = 4, 8, 32), p95 profiles and "all plans selected, unmeasured ones
  dropped" are exploratory.

## HB3 (new problems)
For the pick "highest eval accuracy with cost <= c", c in {30, 50, 70}% of the extra cost of all_large over all_small,
AgentQO with split confirmation has lower mean regret on new problems than every baseline's pick, pooled over settings with
new-problem data.
- Each method picks from its own recommended set at the 10% budget (natural-stop methods at their stop: LLMSelector,
  SCOPE). Every method's recommended plans get the full eval set for the pick, free of charge; AgentQO splits it in halves. With no
  plan within the cap the pick is all_small. Costs are true eval mean costs; all_large means every agent at `large`.
- Regret = the best new-problem accuracy among plans within the cap, minus the pick's. Mean over settings, caps and seeds.
- Baselines: every non-AgentQO method, references included.

## HB4 (which agent to upgrade)
UV top-k (n+1 runs on all eval problems) has regret on new problems <= exact Shapley top-k + tau (1.34 points) for
k = 1, 2 in every new-problem setting. Ties in workflow order. Three-tier settings use small and large only. k = 3 is
exploratory.

## Reporting
Every HB is reported pooled and separately for the X11 tasks (math500_q15_7, code_c15_7). HB2 has no measured latency for
them, so its X11 row is "not testable". All results are reported, losses and ties included.

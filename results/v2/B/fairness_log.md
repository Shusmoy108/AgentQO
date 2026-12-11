# Fairness log

Every deviation, chosen default, failed reproduction, skipped setting, label, and anything that could favor or disfavor a
method. "Favors" says who benefits.

## Before the registration (2026-12-11)
| # | What | Why | Favors |
|---|---|---|---|
| 1 | Branch `baselines-icml` = origin/main plus one squash commit of v2-search, v2-lease1 and v2-latsim. | main lacked the v2 code and results. | nobody |
| 2 | Hypervolume reference = 1.1 x the costliest plan's cost, accuracy 0 (3 objectives: also 1.1 x the largest measured p95), replacing "all_small cost x 1.1". | all_small is the cheapest plan in all 17 settings and the only one under 1.1 x its own cost, so every other plan would score zero. Decided by the author before any result. The repo's 1.0 x definition is a secondary column, for consistency with S1 (96-99%). | nobody |
| 3 | AgentQO's budget rule: singles and pairs use at most 50% of the budget, on one random subset of eval problems per seed; the rest checks plans. | n+1 full runs cost 10.9-18.8% of exhaustive in 14 of 17 settings, so AgentQO could not run at 1-10% otherwise. Decided by the author; a registered constant. Natural cost is a secondary exploratory row. | makes AgentQO noisier than its paper version |
| 4 | AgentQO uses no label files. Its UV, pair and cost terms come from charged eval-split evaluations. | The X5/X7 label runs used the same 200 problems that X11 scores, which would leak. | disfavors AgentQO |
| 5 | Home advantage: the AgentQO settings, including tau, come from earlier analyses of these tables. | Only the X11 tasks are free of it, hence the X11 rows. | favors AgentQO |
| 6 | A repeated plan x problem evaluation is free for every method. | Replay: the recorded answer is the same. | methods that repeat evaluations (Abacus, MALBO, LLMSelector) |
| 7 | Budgets are counted in plan x problem evaluations; dollars are recorded too. SCOPE-repo methods, which budget in dollars, are stopped at the evaluation count. | One accounting for all. Optimizers that prefer cheap plans get no extra evaluations for it. | disfavors SCOPE a little |
| 8 | Constrained optimizers are scored on every plan they recommended so far, and the best eps counts. | A one-plan answer has little hypervolume. | favors SCOPE-repo methods |
| 9 | Regret picks (HB3) see the full eval accuracy of the recommended plans, uncharged, for every method. | The registered rule says "highest eval accuracy". | nobody |
| 10 | The structural rule gets its whole prefix set for zero evaluations, and counts as a baseline in HB1 and HB3. | Strictest reading. | disfavors AgentQO |
| 11 | Isolated profiles are separate-GPU runs at K = 16, the load of the measurements they are scored against; K = 1 would be literally isolated. | Gives Atlas and the isolated mean the right load. | favors Atlas and the isolated mean |
| 12 | No separate-GPU run has complex_q15_7's agents: its profile is one pooled row per model (from math_q15_7), like Atlas's own `__llm__` fallback. math_tiers: its xl model's rows come from the math_q3_14 run. | Missing data. | disfavors Atlas and the isolated mean there |
| 13 | X6 latency (7 plans of math_q7_32) is not used in HB2. | No latsim prediction exists for it. | nobody |
| 14 | latency_s in the tables is the critical path of recorded batch-run call latencies, not a placement test. Used only as the third search objective. | That is what was recorded. Cached calls keep a latency. | nobody |
| 15 | Diagnoser mode of LLMSelector is not run, though its paper's main configuration uses a diagnoser. | It needs paid model calls. | disfavors LLMSelector |
| 16 | AgentCAP has no Shapley or role-bottleneck code; the textbook Shapley value is computed instead and labeled so. | Rule for AgentCARD. | nobody |
| 17 | LLAMBO (SCOPE repo) is skipped. | It calls the OpenAI API. | nobody |
| 18 | `run_abacus` in agentqo/search/methods.py is our own earlier reimplementation; not used. Abacus appears only as "Abacus (SCOPE-repo version)". | Abacus's own code waits for confirmation. | nobody |
| 19 | The archive drive path was not filled in and no such drive is mounted; nothing was missing from the repo. | | nobody |

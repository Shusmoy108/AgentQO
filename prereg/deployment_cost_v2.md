# Registered analysis: fair end-to-end deployment cost (prereg-deploy2-v1)

Disclosure. This test was registered AFTER the first deployment test (prereg-deploy-v1) failed, and after its exploratory equal-information sensitivity analysis (S1: AgentQO passed against 4 of 7 comparators) and the review-4 throughput analysis had been seen. It was designed to answer an internal review's request for a comparison with equal information. Its thresholds, grid, comparators and budgets are copied unchanged from prereg-deploy-v1, so that none of them is tuned to what was seen.

Data, truth, requirement grid, oracle, comparators, budgets (10% primary, 5% secondary), fallback rule and statistics: identical to prereg-deploy-v1, except as stated below. [No method is excluded. Step 3 (results/v2/deploy2/check_reruns.md, fairness log 206, 208): all 1,092 logging-only rerun jobs are byte-identical to their registered outputs (AgentQO 6, CC-Gittins 2-objective 120, CC-Gittins 3-objective 120, MALBO 120, SCOPE 360 over three epsilons, LLMSelector 6, APE-k 3-objective 120, random questions 2-objective 120, random questions 3-objective 120, not a comparator), and every log passes; the 37fdc87f0 LLMSelector reruns without the allocation trace are superseded and unused.]

Comparator "random questions" (PI, 2026-12-19, question 10): the 2-objective random-questions baseline (agentopt random_questions), exactly as in prereg-deploy-v1. The 3-objective variant (random_questions_3d) was rerun with logging but is not a comparator and is not analysed.

Equal information. Every method, AgentQO included, deploys with the same rule:
- Accuracy estimate of a plan = mean correctness over the (plan, problem) evaluations that method itself requested in that run (from the logs). Only plans the method reports at that budget can be deployed (front; for SCOPE and LLMSelector every plan recommended so far).
- Candidates = reported plans whose estimate meets the floor.
- Placement and cost for every method come from the same predictions: latsim's predicted p95 (frozen) must meet the ceiling, and predicted GPU cost = GPUs needed / predicted throughput, with predicted throughput = N / simulated makespan for the same finite batch (64 problems, 16 in flight). This throughput rule was chosen after the review-4 analysis showed K / mean was biased (disclosed).
- Deploy the candidate and placement with the lowest predicted cost; if none qualifies, deploy all-large with its placement chosen by the same rule.
So the methods differ only in which plans they report and how much they measured them.

Tests per comparator B, 10% budget (same as prereg-deploy-v1): D1, mean log cost ratio (AgentQO / B) over cells where both deployments are truly feasible, with the 95% cluster-bootstrap upper bound below 0; D2, feasibility difference AgentQO minus B with the lower bound at least -5 points. DEP2 holds against B if both hold. Every verdict is reported. No overall claim is made unless DEP2 holds against every included comparator.

Also reported, not tested: (T1) everyone uses true latency and true cost for placement (plan sets and accuracy estimates only); (T2) AgentQO's safe mode as its pick; (T3) the share of cells where methods deploy the same pair or all-large; (T4) per-setting D1 signs; and the 5% budget.

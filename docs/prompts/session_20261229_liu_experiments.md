document:
Experiments for Dr. Liu's review: E1-E7 and D1-D5, with three registered tests. Run on the node cc@129.114.109.73 only (key ~/.ssh/agentqo-user.pem); CPU only; no model calls. First save this whole prompt verbatim to docs/prompts/session_20261229_liu_experiments.md and commit it, so a /clear cannot lose it.

RULES (all session)
- Every number comes from the node. The Mac only stores, commits and pushes.
- Git: branch baselines-icml only. Never main, never force-push, never rewrite history. Push after every step listed under PUSH POINTS.
- Commit messages: plain and descriptive. NO AI attribution of any kind: no "Co-Authored-By" trailers naming Claude or Anthropic, no "Generated with Claude Code" lines, no emoji. Author: shusmoy108 as configured. Check this with git log before each push; if any attribution slipped in on an unpushed commit, amend it before pushing (never amend pushed commits).
- Never modify frozen AgentQO code, third-party code (pinned commits) or any registered output. New code goes in new modules; new outputs in results/v2/liu/.
- Every decision goes in the fairness log, with whom it favors, BEFORE its results are seen. Delete no results. A job is rerun only for a technical failure, logged before the rerun is seen.
- No secrets on the node; API-key variables unset; any model call must fail loudly.
- Single-threaded jobs (thread variables = 1), seeds 0-19, one-CPU-hour cap per job as before; record host, CPU and commit in every output.
- Lease ends Jan 5 16:27 Chicago time. Stop all runs by Jan 4 12:00 and copy results back.

STRICT ORDER
1. Implement and unit-test everything below on toy cases only. Compute no outcome on the real settings.
2. Commit prereg/liu_review_v1.md (the registration below; fill only bracketed items) and tag prereg-liu-v1; push the commit and the tag. Every analysis script must refuse to run unless HEAD contains the tag. Deadline: Dec 31 12:00 Chicago time; if not met, stop and report.
3. Run E1, then E2, then E3-E7 and D1-D5.
4. Final report and sync.

STEP 1 IMPLEMENT (before the tag)
- latsim-B and latsim-S token sources (E1), analytic-B, Atlas and summed latencies on the same pair lists.
- agentqo/baselines/agentqo_latency.py with AQ-L, AQ-L-LCB and AQ-U (E2), reusing frozen AgentQO's estimates and budget split by import, not by copy-and-edit.
- AgentQO-Enum (E3), the pair-choice variants (E5), the tolerance sweep wrapper (E7).
- Unit tests: (i) AQ-L with all predicted p95 equal and cost = token cost returns frozen AgentQO's plans on a toy case; (ii) the LCB rule tends to the mean rule as n grows; (iii) AQ-L's budget accounting equals frozen AgentQO's to the evaluation; (iv) AgentQO-Enum on a toy space returns the same front ordering as NSGA-II when NSGA-II visits every plan; (v) latsim-B equals frozen latsim on the probe plans themselves.
- Before tagging, write results/v2/liu/PRE_TAG.md: the prompt-token rule found for E1 (file and line), the unit-test results, the estimated node hours per experiment. Push it with the tag. Tag without waiting for me unless something in the registration cannot be implemented as written; then stop and report.

--- BEGIN REGISTRATION (prereg/liu_review_v1.md) ---
# Registration: experiments for Dr. Liu's review (prereg-liu-v1)

Disclosure. Written after every earlier result on these tables was seen, after Dr. Liu's comments (Dec 29) and after results/v2/review/FACTS_LIU_20261229.md, which found that (a) the frozen latsim predictions read each plan's own recorded token counts from its exhaustive quality run, for the same 64 problems that were timed; (b) P5 whole-plan runs are in latsim's fit, and 30 of the 938 X1 pairs were timed in P5; (c) tau = 1.34 came from a relative hypervolume change, not from accuracy noise; (d) the frozen AgentQO search uses accuracy and token cost only. tau = 1.34 points is kept unchanged as a prespecified tolerance wherever registered tests used it; E7 reports sensitivity.

## E1 latsim with budget-available inputs (REGISTERED: L1, L2)
latsim-B: the frozen latsim model and parameters, with per-call token counts taken only from the probe plans a budgeted method runs: all-small and every single upgrade (n+1 plans; 13 on the three-tier space; 11 on the 10-agent workflow).
- latsim-B (primary): for timed problem x, agent v at tier t uses the tokens of the probe plan where only v is at tier t (all-small when t is small), on problem x. Prompt tokens: if the workflow code inserts parents' outputs into v's prompt verbatim, v's prompt = the probe's prompt minus its parents' completion tokens in the probe plus its parents' completion tokens under the plan being predicted; otherwise the probe's prompt tokens. [Rule found, with file and line.] The probe runs on the 64 timed problems are reported as profiling cost ([n+1] x 64 evaluations per setting).
- latsim-S (strict): as latsim-B, but for timed problem x the probe tokens come from non-timed evaluation problem j(x), j a fixed random permutation (seed 0) of the non-timed evaluation problems, the same j(x) for every agent of x. No information from the timed problems.
- analytic-B: the analytic baseline with the same token source as latsim-B wherever it uses tokens.
Test set: the 908 K=16 X1 pairs not timed in P5 (primary); all 938 and the 402 other-load pairs are reported.
L1 holds if latsim-B's share within 10% of measured p95 minus analytic-B's, paired over pairs, has a 95% bootstrap lower bound (10,000 resamples) above 0.
L2 holds if latsim-B's front has higher hypervolume on measured p95 than Atlas's estimate and than summed latencies in at least 70% of the 14 HB2 groups, by the HB2 rule.
Reported, not tested: Table 3 (within 10%, within 20%, MAPE, signed error) for latsim, latsim-B, latsim-S, analytic, analytic-B, Atlas and summed latencies on each test set; the share of chosen plans more than 20% slower than predicted, for each; DEP2 rescored with latsim-B placement for every method (same rules), with every verdict.

## E2 latency-aware retention before pruning, and cautious deployment (REGISTERED: L3, DEP3)
AQ-L: frozen AgentQO's estimates and budget split, then candidates over (plan, placement) pairs with objectives (-estimated accuracy, predicted GPU cost, predicted p95), predictions from latsim-B (p95; throughput = N / simulated makespan of the 64-problem batch at K=16; GPU cost = gpus_for(placement, plan, "needed") / throughput at $2 per GPU-hour). Candidate list = the estimated three-objective front, plus, for each quartile of predicted p95 over all pairs of the setting, the pair with the highest estimated accuracy in that quartile if not already included. Checking order: quartile representatives first (one round of 25 problems each), then by estimated accuracy. Same schedule (25, 75, 225, ...) and the same paired good-enough test with tau = 1.34, except that a candidate is dropped only by a checked pair with predicted cost <= and predicted p95 <= its own. Final filter: checked pairs not dominated on (measured accuracy estimate, predicted GPU cost, predicted p95). Same total budget as frozen AgentQO.
AQ-L-LCB: AQ-L with a cautious accuracy rule: a pair meets accuracy floor F only if a_hat - 1.645 s >= F, s = sqrt(p~(1-p~)/n), p~ = (x+1)/(n+2), over AQ-L's own evaluations of that plan.
AQ-U (PRIMARY for DEP3): AQ-L-LCB plus a cautious latency rule: a pair meets p95 ceiling C only if latsim-B's predicted p95 x (1 + q) <= C, where q is the 90th percentile of latsim-B's relative error (measured/predicted - 1) on the K=16 pairs of the OTHER settings (leave-one-setting-out; never the setting being deployed). [q per setting recorded.]
Settings: the 6 with both placements measured. Seeds 0-19. Budgets 5% and 10% (primary 10%).
L3 (coverage) holds if AQ-L minus frozen AgentQO (its registered output placed by joint selection with latsim-B), paired over (setting, seed), in three-objective hypervolume ratio against the exhaustive front (true accuracy, measured GPU cost with gpus "needed", measured p95; registered reference point), has a 95% cluster-bootstrap lower bound above 0 at 10%.
DEP3 is prereg-deploy2-v1 unchanged except that AgentQO is replaced by AQ-U, placement for every method uses latsim-B, and comparators are rescored with latsim-B placement from their logged DEP2 evaluations. D1 and D2 per comparator as before; DEP3 holds against B if both hold. Every verdict reported; no overall claim unless it holds against all 9. AQ, AQ-L and AQ-L-LCB are reported in the same table.
Reported, not tested: share of three-objective front pairs recovered; feasible deployments and cost relative to the cheapest qualifying deployment; the share of deployments missing the accuracy floor and the share missing the p95 ceiling on measured values, for every variant and comparator; fallbacks; 5% budget; per setting and leave-one-setting-out; feasibility on new problems for the 5 settings that have them; evaluations used per step.

## E4 non-inferiority of cheap plans (REGISTERED procedure; the paper reports whatever it gives)
For each setting, margin delta in {2, 3, 5} points (primary 3). Selection on a set A: the best uniform plan on A, and the cheapest plan with 1-3 upgraded agents whose paired mean difference to it on A is >= -delta. Test on a disjoint set B: the plan passes if the one-sided 95% lower bound (paired bootstrap, 10,000 resamples) of its accuracy difference to the same uniform plan on B is > -delta. Primary: the 9 settings with new problems, A = all evaluation problems, B = new problems. Other 8 settings: 20 random half splits (seeds 0-19), reported as the share of splits that pass. If no plan qualifies on A, the setting fails. Reported: chosen plan, extra-cost share, observed loss and interval on B, for every setting and margin.

## Descriptive (reported, not tested)
E3 enumeration vs NSGA-II: AgentQO with NSGA-II replaced by scoring every plan with the corrected estimate, fronts ordered as frozen AgentQO orders NSGA-II's output (cheapest first within a front), identical checking; 17 settings, 20 seeds, budgets 1/5/10/30%. Also a logging-only rerun of frozen AgentQO recording distinct plans visited (must be byte-identical to registered outputs). Report hypervolume ratios, distinct plans visited, CPU time. Decision rule fixed now: if enumeration is within 0.005 hypervolume of frozen AgentQO at every budget on every setting, the paper replaces NSGA-II with enumeration for spaces up to 4,096 plans and keeps NSGA-II only beyond that.
E5 which pairs to correct: on the exhaustive tables, I(u,v) for every agent pair (every tier pair on three-tier spaces); per setting, the rank of the largest |I| and whether frozen AgentQO's 3 pairs include it (per seed). AgentQO variants at equal budget with pairs chosen by top-3 upgrade value (frozen), 3 random pairs, the 3 pairs of adjacent agents closest to the output, and the 3 largest |I| (oracle reference); estimate error on unmeasured plans and hypervolume at 1/5/10%; isolated HotpotQA shown separately.
E6 latsim by overlap: on the 908 primary pairs, shared placements, error of latsim and latsim-B by terciles of measured overlap omega and of the other model's measured busy fraction (within 10%, within 20%, MAPE, signed error).
E7 tolerance sweep: safe mode and good-enough checking with tau in {0.5, 1.0, 1.34, 2, 3, 5} points; failure rate on new problems (failure defined at each tau and at the fixed 1.34), extra-cost share, fallback counts by reason, evaluations used. Also the run-to-run accuracy noise from the X4 repeats in points (per-plan paired difference: mean, sd, 95th percentile).
D1 Table 3 on the 908 pairs not timed in P5. D2 within-run optimism (selecting half minus other half) for every method whose pick was not measured on every evaluation problem. D3 the source of each Figure 1a and running-example number (for example 8.1 s vs 7.62 s for only_verifier shared). D4 every paper number that uses math_tiers "separate" predictions (three GPUs), recomputed without them. D5 a latsim event trace for 2 problems (math_q15_7, only_verifier, shared, K=2): each call's queue entry, start, slowdown changes and finish.
--- END REGISTRATION ---

OUTPUTS (so they can be read from GitHub without the node)
- One folder per experiment: results/v2/liu/E1 ... E7, D1 ... D5.
- In each: SUMMARY.md (verdict or main numbers first, then tables, then caveats and flags), the raw per-job CSVs, and the committed script that produced every number. Every table names its source file.
- results/v2/liu/PROGRESS.md: one dated line per finished step, newest last.
- results/v2/liu/LIU_<date>.md: the final report, with the registered verdicts (L1, L2, L3, DEP3, E4) in one table at the top, then each experiment's main result, then a list "What the paper must change" with each item tied to a source file.
- Keep large raw files compressed (.csv.gz); keep every committed file under 50 MB.
- Provenance rows for every new number in results/provenance.md.

PUSH POINTS (push to origin/baselines-icml at each)
1. Prompt saved. 2. Registration and tag (with PRE_TAG.md). 3. After E1. 4. After E2. 5. After E3-E7. 6. After D1-D5. 7. Final report, fairness log, STATUS.
Before each push: git log origin/baselines-icml..HEAD, check no AI attribution, then push. Report the pushed commit hash in PROGRESS.md.

FINAL
Add results/v2/liu to the sync and backup lists, copy everything back to the Mac with sha256 verification, update STATUS and the fairness log, push, and report in one message: the registered verdict table, the five main numbers per experiment, anything that differs from what the paper says, and the final commit hash. Then stop. Do not delete the lease or the instance.

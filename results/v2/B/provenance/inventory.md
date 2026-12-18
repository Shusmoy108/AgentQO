# Provenance inventory of the paper's results (fairness log 155)

Written 2026-12-17, before any provenance rerun. "Output commit" = the last commit that changed the output, on its own
branch (all were later brought onto baselines-icml by b155c4c40 or merged as-is). "Made on" = where the computation ran:
every one of these commits was made from the Mac (author host Mac.lan / Shusmoys-MacBook-Pro); where a run log or
MANIFEST shows the computation itself ran on a GPU-lease VM, that is stated. Under entry 155, outputs made on the Mac, or
whose machine is not shown, are rerun on the Chameleon CPU node; the lease-VM ones are rerun too, so that every paper number
comes from one machine (the node). Rerun = a git worktree at the rerun commit (unedited), the same command, then
`git status` in the worktree shows which committed output bytes changed; changed files are compared numerically.

| # | paper result | outputs | script / command | output commit | rerun commit | made on |
|---|---|---|---|---|---|---|
| 1 | latsim fidelity (938 X1, 402 X1b pairs), analytic (H3c-fair) and summed-latency (mean_sum-fair, sum of means) baselines, Kendall tau | results/latsim/{params.json, predictions.csv, h3cfair/, rev1/, rev2/, matched/, compare/, X1_*.csv, X1b_*.csv, report_tables.md} | agentqo/latsim/{fit, predict, h3cfair, rev2, matched, evaluate, compare, report}.py (commands in each module's docstring) | params/predictions 04c5bbde1 (frozen tag latsim-frozen-20261117T133315Z), h3cfair 30f7cf66c, rev1 e47118188, matched e29300fe5, rev2/compare/report e109153c6 | each output's own commit (tags for the frozen/rev fits) | Mac |
| 2 | interference fits: directed (AgentIconq), symmetric (B2, overlap), load-only (B1, concurrency), none (B0), held-out errors | results/v2/P5/h4grid/{q15_7, q3_14, g2_8}/fit/{fit_results.json, tests.csv, cells.csv, mps_fit.json, *_stdout.txt}; results/v2/X1c/phi/fit/ | scripts/h4_fit.py fit --grid G --out F; fit-mps --grid G --p2 P --out F/mps_fit.json | h4grid 5bfd9fe02; X1c phi c444e4f38 | output commits | lease VM (STATUS 2026-11-16 "VM-A: D-L2-h4grid refit"), committed from the Mac |
| 3 | joint vs sequential plan-placement (A2, 10/10), best plan changes with placement (H3a, 9/10), API vs GPU-time pricing (H4a, 10/10), Kendall tau (A3), interaction errors H2 (additive vs pairwise, e.g. math_q15_7 0.046 -> 0.024), structural rule (rules step), H1b upgrade-value regret | results/v2/P6/<setting>/{cost, rules, pareto, routing, adaptive}/, results/v2/P6/math_tiers/tiers/, results/v2/P6/hypotheses/{hypotheses.md, .json} | scripts/v2/run_phase.sh P6 (analyze per setting; tiers_report.py; hypotheses_report.py) | bfb01b10e (import) | 252a12bfb (the code commit in P6/run.log.txt) | lease VM (P6/run.log.txt, MANIFEST.txt), committed from the Mac |
| 4 | upgrade-value regret RQ1 / H1d; adaptive checking H5c, H5c-b2 | results/v2/X11/{H1d/h1d.json, H5c/h5c.json, H_README.md} | tools_lease/x11_h_analysis.py OUT_DIR (reads the Mac mirror ~/AgentQO_results/v2 and ~/AgentQO_x) | 8dfe3ee6e | 8dfe3ee6e (on the node: HOME pointing at a folder whose AgentQO_results/v2/vm-{A,B}/results/v2 and AgentQO_x link to the worktree; script unedited) | Mac |
| 5 | additive and pairwise interaction errors incl. the 30.5 max | results/v2/X1b/SUMMARY.md (30.568, only_hop_2 separate K=32) and P6 H2 rows (row 3) | X1b SUMMARY: lease summarize_phase.py report; to be confirmed in the rerun | X1b data commit | to be fixed in entry 156 | lease VM / Mac (to be confirmed) |
| 6 | search tests S1, S2, S4 | results/search/{results.csv, hypotheses_search.md, s2_paired_cells.csv, s4_paired_cells.csv, summary_*.csv, figures/} | scripts/search/run_search.py (28,050 runs; run.log.txt), scripts/search/summarize.py | results.csv fcd294d8a; hypotheses_search.md 1dd2659f5 | output commits | Mac (run.log.txt: /Users/shusmoychowdhury/AgentQO-search) |
| 7 | S5, S5b, S5c | results/search/{S5.md, s5_x2_rescore.csv, s5b/, s5c/} | scripts/search/{s5_rescore, s5b, s5c}.py | b0d6015bd, 4dafa882e, 1dd2659f5 | output commits | Mac |
| 8 | three-tier exploratory search (math_tiers, m3/m5) | results/search/exploratory/ | scripts/search/exploratory.py | fb91773d5 | fb91773d5 | Mac |
| 9 | within-run selection bias E6 (+5.05), run-to-run confound check | results/split_confirmation/{summary.md, raw/}, exploratory/run_to_run.csv | scripts/split_confirmation/{run, summarize, run_to_run}.py | 88121aaf4 | phase (e), entry 152 (+ run_to_run.py) | Mac |
| 10 | the 17 response tables from the raw Chameleon logs | results/v2/B/tables/, third_party/.work/matrices/, raw/atlas | python -m agentqo.baselines.tables; atlas adapter | 680d17b7e | entry 154 | Mac |
| 11 | S4b (already registered) | results/search/s4b/ | scripts/search/s4b.py | - | phase (e), entry 152 | Mac |

Not in the list but used by these: the lease's raw measurements (results/v2/P*, X*) are data recorded on the GPU-lease VMs;
they are inputs, not analyses, and are not recomputed.

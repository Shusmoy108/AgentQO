# Provenance of every paper result (fairness log 155-168)

Rule (entry 157): nothing in the paper comes from a computation on the Mac; every number, table and figure input is
produced on the Chameleon CPU node (host `agentqo-test`, 2x Xeon Gold 6240R, 187 GiB). The Mac only stores synced
copies and the SSD backup. "made on" is the machine of the output the paper uses. Every rerun used the commit that
made the original output (a git worktree at that commit), the same command, seeds and inputs; upstream node outputs
are carried into later groups (fairness log 156). Per-group comparison: results/v2/B/provenance/<group>/compare.csv
(summary: compare.md; every changed number: CHANGED.md); node bytes of every changed file:
results/v2/B/provenance/<group>/node_outputs/. Coverage check of every result file: results/v2/B/provenance/gaps.csv
(scripts/baselines/prov_gaps.py). Raw measurement records (h3_calls/per_problem/plans/traces, calls_*, run_*, request
logs) are data recorded on the GPU-lease VMs; they are inputs, not computations.

Updated 2026-12-17 22:50 CT.

| # | paper result | script (command) | commit | made on | output path | node rerun: result |
|---|---|---|---|---|---|---|
| 1 | the 17 response tables, latency tables, isolated profiles, cost check; baseline input matrices | python -m agentqo.baselines.tables | 680d17b7e (code unchanged) | node | results/v2/B/tables/; third_party/.work/matrices/ | entries 154, 158: all 30 table files and 85 matrix files byte-identical |
| 2 | Atlas latency estimates (HB2 estimator a) | python -m agentqo.baselines.adapters.atlas | current | node | results/v2/B/raw/atlas/ | entry 158: byte-identical |
| 3 | latsim fidelity (938 X1, 402 X1b pairs), analytic baseline (H3c-fair), summed-latency baselines, Kendall tau | agentqo.latsim fit, predict (--p5-out), rev2, h3cfair, matched, evaluate, report, compare (REPORT.md's commands) | 04c5bbde1, 2009dcd16, b3d0bdd6, 30f7cf66c, e29300fe5, e109153c6 | node | results/latsim/ | groups latsim_*: frozen and rev1 tables within 1e-9; matched byte-identical; rev2 refit converges one step earlier: rev2 values change (CHANGED.md) |
| 4 | interference fits: directed, symmetric, load-only, none; held-out errors | scripts/h4_fit.py fit / fit-mps | 5bfd9fe02; c444e4f38 | node | results/v2/P5/h4grid/<pair>/fit/; results/v2/X1c/phi/fit/ | groups h4grid_fits, x1c_phi_fit: byte-identical (fit_stdout.txt: log text only) |
| 5 | joint vs sequential (A2, 10/10); best plan changes with placement (H3a, 9/10); API vs GPU pricing (H4a, 10/10); Kendall tau A3; H2 interaction errors 4.6 -> 2.4; structural rule; H1b regret | scripts/v2/run_phase.sh P6 | bfb01b10e (= 252a12bfb code) | node | results/v2/P6/ | group p6: identical; 22 files within 1e-9 (max 2.2e-16); 4 bookkeeping files |
| 6 | MPS results; Table P5 (Figure 1a) | run_placement.py aggregation (scripts/baselines/resummarize.py); summarize_phase.py report | b5da45d94 | node | results/v2/**/placement_summary.csv, placement_calls.csv; P5/SUMMARY.md | group placement: all 68 summaries byte-identical |
| 7 | upgrade-value regret RQ1 / H1d; H5c, H5c-b2 | tools_lease/x11_h_analysis.py | 8dfe3ee6e (code checkout v2-lease2-x 75da2c83c) | node | results/v2/X11/{H1d,H5c}/ | group x11: byte-identical; H1d HELD, H5c NOT HELD, H5c-b2 HELD |
| 8 | RQ2 interaction errors (v3 f4_interaction): additive and pairwise-corrected, per-setting mean and max (30.5 max, 4.6 -> 2.4) | scripts/v2/interaction_errors.py (new, fairness log 169) | 34fea9b28 (run at 6fb424fac) | node | results/v2/interaction/ | new script, no earlier output to compare; every difference from the v3 numbers is listed in the report (maxima match with the unclipped additive estimate) |
| 9 | search S1, S2, S4 (registered); summaries and figures | run_search.py --seeds 30; summarize.py | fcd294d8a; 1dd2659f5 | node | results/search/{results.csv, summary_*.csv, s2_/s4_paired_cells.csv, hypotheses_search.md, figures/} | groups search_run, search_s5c: every verdict input identical; surrogate_rho (diagnostic) moves in 64 runs; wall_s; figures re-drawn |
| 10 | S4b | scripts/search/s4b.py repro / run | prereg-s4b-v1 | node | results/search/s4b/ | phase (e): byte-identical |
| 11 | S5, S5b, S5c, S5d | s5_rescore.py, s5b.py, s5c.py, s5d.py | b0d6015bd, 4dafa882e, 1dd2659f5 | node | results/search/{s5_x2_rescore.csv, s5b/, s5c/, s5d/} | identical (S5: same rows, other order; S5d: held-out file path only) |
| 12 | S6(a), S6(b) (registered) | scalability.py --interaction-sweep (S6(b) sweep), s6.py sim / x3 | b6ecd6a61; 86c15e636 | node | results/search/s6/ | S6(a) byte-identical; S6(b): nsga2_active differs in 51 of 1,680 runs; every cell decision unchanged (5/8 PASS, PARTIAL) |
| 13 | scalability (SIMULATED), interaction sweep, next-best fairness check, three-tier exploratory search | scalability.py; --interaction-sweep; sweep_summary.py; exploratory.py | fcd294d8a; 5572a92e3; f2d3c3a6a; fb91773d5 | node | results/search/{scalability_SIMULATED.csv, exploratory/, figures/} | scalability byte-identical; exploratory within 1e-9; sweeps: nsga2_active differs in 287 of 10,800 runs, all 360 W/T/L labels unchanged |
| 14 | new settings; size-priced settings | run_search.py --settings ...; new_settings.py; size_priced.py | fb91773d5 | node | results/search/new_settings/; exploratory/size_priced/ | identical except wall_s |
| 15 | search ground truth (true fronts, HV) incl. X-setting API costs | cost_report.py on each X setting (P6_X); tools_lease/search_gt.py | 0c4c4c18e | node | results/v2/P6_X/; results/v2/P6/search_ground_truth.md | costs byte-identical; ground truth identical except one listing line (X1/srv8001 is in git, not in the Mac mirror) |
| 16 | split confirmation HS1, HS1-B; E6 (+5.05); run-to-run check | scripts/split_confirmation/{derive_tables, run, summarize, run_to_run}.py | prereg-split-v1 (b058263dc) | node | results/split_confirmation/ | phase (e): 389 files byte-identical (run.log timing only) |
| 17 | item 3 (baselines' winner's curse) incl. cost share and CIs | baseline_curse.py; analyze.merge_parts | b058263dc | node | results/split_confirmation/exploratory/baseline_curse.{csv,md} | phase (e): byte-identical |
| 18 | baseline batch rows (every method, seeds 0-19) | run_baselines.py; run_ours.py | 5ad0ffccf / d518d9eb3 | node | third_party/.work/raw_parts, results/v2/B/raw | entries 147-153: all 2,467 Mac jobs rerun; identical except 21 BayesianOptimizer rows |
| 19 | compute and memory per method | compute_table.py; agentqo_peak.py --all-settings | current | node | results/v2/B/compute/ | entry 163: every job host agentqo-test |
| 20 | reproduction checks; fidelity table | reproduction_checks.sh commands (node_repro.sh); repro_summary.py; pytest adapters | current | node | third_party/.repro_node/; results/v2/B/reproduction_checks.md, fidelity.md | rerun on the node; tables rewritten from node results |
| 21 | HB1-HB4 (option (b) primary; literal rule (a) sensitivity) | scripts/baselines/analyze.py [--literal-cap] | current | not yet run | results/v2/B/{metrics, hb, figures, summary.md} | after rows 1-20 say node |
| 22 | search hyperparameter tuning (amendment 1: generations 5-100) | none committed | d5491d41c | Mac | results/search/hp_generations_math_q15_7.txt | Mac-made, not used for any number in the paper (PI decision, fairness log 169: it only justified the frozen 50 generations); not redone, kept |
| - | X11 measurement outputs (split.json, x11_vs_x5/x7, no_code/unscorable rates), P6 run_config snapshots | lease pipeline | 57e906e30, da440ff79 | lease VM | results/v2/X11/<setting>/ | written by the measurement runs on the GPU-lease VMs; not Mac computations |
| - | narrative text over the tables (latsim REPORT.md, READMEs) | hand-written | - | - | - | text; its numbers come from the rows above |

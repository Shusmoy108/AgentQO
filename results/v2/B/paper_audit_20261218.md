# Paper number audit, 2026-12-18 (fairness log 172)

Package: AgentQO_ICML_Draft_Dec18.zip (sha256 fa1945194bcc1dcb...), unzipped into ~/Downloads/AgentQO_ICML_Draft_Dec18/.
No paper file was edited. Files audited: abstract.tex, intro.tex, setup.tex, results.tex, limits.tex, proposition.tex,
appendix_fairness.tex. Every number was checked against node outputs (the Mac holds sha256-verified copies). Values derived
by arithmetic (means over repeats, accuracies from the response tables, ranges) were computed on the node by
scripts/v2/paper_audit_checks.py (commit 2dc847dc1; output results/v2/B/paper_audit_checks.txt). A number counts as a
match when the source value rounds to the printed one.

## MISMATCHES AND NUMBERS WITHOUT A NODE SOURCE (top)

| # | paper (file:line) | paper says | node source | node value | verdict |
|---|---|---|---|---|---|
| M1 | results.tex:25 (Table 1), results.tex:40 | AgentQO max 4.8 CPU-s | third_party/.work/agentqo_peak/jobs.csv (node, 340 runs, host agentqo-test) | max 3.1 CPU-s (peak 0.342 GiB) | MISMATCH. 4.8 is results/v2/B/agentqo_cpu_seconds.csv, written on the Mac on Dec 12 (max 4.82), a file my provenance inventory missed (now noted in provenance.md). "at most 5 CPU-seconds" (abstract:3, intro:44, setup:15) still holds |
| M2 | intro.tex:20 | verifier-only "reaches about 0.81" | B/tables/math_q15_7.parquet, eval split | 0.790 | MISMATCH (0.490, 0.820 and 39% match: 0.4900, 0.8200, 0.3868) |
| M3 | intro.tex:24 | "upgrading one researcher alone costs 8.5 points" | B/tables/complex_q15_7.parquet, eval | only_researcher_2 -9.00, only_researcher_1 -1.00 | MISMATCH (9.0) |
| M4 | intro.tex:38, results.tex:68 | joint beats sequential "by up to 16 accuracy points ... on math" | v2/P6/hypotheses/hypotheses.md, A2 max accuracy gap | math_q15_7 0.160, math_q3_14 0.215, math_granite 0.090, math_phi 0.013 | MISMATCH unless "math" means GSM8K with Qwen 1.5B/7B only: the largest math gap is 21.5 (Qwen 3B/14B). 36 (10-agent) matches 0.360 |
| M5 | results.tex:84 | run-to-run shift "1-2.6 points on average" | split_confirmation/exploratory/run_to_run.csv (node), the 4 pairs with nothing changed | mean shift +1.27, -2.58, +2.19, +0.11 | MISMATCH: 0.1-2.6 (math_phi P4b vs X10r moves 0.11). "5-20%" flips: per-plan 0.0-20.5%, medians 4.9-15.5% (approximate match) |
| M6 | results.tex:89 | structural rule "lost 24-28 points" "on MATH-500 and coding" | v2/X11/H1d/h1d.json (node) | MATH-500 0.24 (k=1), 0.275 (k=2); coding 0.00 (k=1), 0.08 (k=2) | MISMATCH for coding (0 and 8 points); 24-28 holds for MATH-500 only. "zero regret for one upgrade" matches both |
| M7 | results.tex:91 | "from 9.4 to 7.5 on the three-tier space" | v2/interaction/interaction_errors.csv (eval, held-out, clipped) | 9.399 -> 7.446 | MISMATCH: 7.446 rounds to 7.4 |
| M8 | results.tex:91 | simple searches better "by up to 0.07 hypervolume" | search/s2_paired_cells.csv, summary_acc_cost.csv | largest gap 0.0751 (hotpot_iso_q15_7, 0.9619 vs 0.8868) | MISMATCH by rounding (0.075 -> 0.08); "0.96 against 0.89" matches |
| M9 | results.tex:91 | "they tied on the 1,024-plan space" | search/s2_paired_cells.csv, complex_q15_7 | pairwise loses at 1% (-0.026, L); ties at 2-20% | MISMATCH at the 1% budget |
| M10 | results.tex:91 | pairwise better on the three-tier space "at 2-5% budgets (0.99 against 0.94)" | search/summary_acc_cost.csv, math_tiers | 1%: 0.958 vs 0.908 (W); 2%: 0.988 vs 0.937; 5%: 0.990 vs 0.937; 10-20% T | values match; incomplete: it also wins at 1% |
| M11 | appendix_fairness.tex:10 | "the five output files its own check flags" (Atlas) | v2/B/reproduction_checks.md, NODE RERUN | 6 of 25 files differ (the Mac's 5 plus VIC_profiling_cost.csv, tied profiling costs in another order) | MISMATCH (six). Note: summary.md section 5 (node) still prints "5 of 25", fixed text in report.py |
| N1 | intro.tex:32 | "in 15 of 17 settings, a plan that upgrades one to three agents is not significantly worse than the best uniform plan" | none found | - | NO SOURCE in node outputs (no committed analysis computes it) |
| N2 | results.tex:89 | top agent zero regret "in all six settings tested"; top two mean regret 0.8; best of all 2^n plans 1.0; k=3 mean regret 3.4 | none found | nearest node source, v2/B/hb/hb4.csv (9 settings): UV k=1 zero in 7/9; k=2 mean 0.70 points (zero in 6/9); k=3 mean 1.39 | NO SOURCE for the six-setting numbers |
| N3 | limits.tex:10 | "the large verifier helps on only 20-37% of problems" | none found | - | NO SOURCE in node outputs |
| N4 | results.tex:30 (Table 1) | LLMSelector regret "--" | v2/B/summary.md, HB3 detail | 20.07 points (540 picks) | not a mismatch; the node has the value |
| F1 | figures/fig1a.py (outside the seven files) | Shared + MPS, aggregator+verifier 7.3 s | v2/P5/shared_mps/placement_summary.csv | mean of 3 repeats 7.248 (median 7.172) | MISMATCH (7.2); every other bar matches the 3-repeat mean |

## Every number, by file

Sources: S = results/v2/B/summary.md (node HB run, 6fb424fac); C = results/v2/B/compute/by_method.csv; AP =
third_party/.work/agentqo_peak/jobs.csv; L = results/latsim/compare/X1_by_setting.csv, X1b_by_setting.csv,
X1_bootstrap.csv; P5 = results/v2/P5/<placement>/placement_summary.csv (3-repeat means, paper_audit_checks.txt);
FIT = results/v2/P5/h4grid/<pair>/fit and results/v2/X1c/phi/fit (fit_stdout.txt, tests.csv); P6 =
results/v2/P6/hypotheses/hypotheses.md; I = results/v2/interaction/interaction_errors.csv (eval, held-out, clipped;
fairness log 172); SC = results/split_confirmation/summary.md; BC = split_confirmation/exploratory/baseline_curse.md;
RR = run_to_run.csv; X11 = results/v2/X11/{H1d,H5c}; SR = results/search/{hypotheses_search.md, S5.md, s5b, s5c,
s4b/S4B.md}; RC = results/v2/B/reproduction_checks.md; NR = results/v2/B/node_rerun/summary.md; EQ =
results/v2/B/equivalence/determinism.md; T = results/v2/B/tables (counts in I); CAP = results/v2/B/exploratory_cap4h
and node_logs/exploratory_cap4h; PR = configs/v2_prices.yaml.

| file:line | numbers | source | verdict |
|---|---|---|---|
| abstract:3 | 17 settings; LLMSelector, SCOPE, CC-Gittins, MALBO and 40 others (44 configurations) | S (HB3: 44 baselines) | match (40 = 44 - 4) |
| abstract:3 | within 0.02 in 12 of 17 at 5%, 15 of 17 at 10% | S HB1 | match |
| abstract:3 | 11 of 14 groups vs Atlas | S HB2 | match |
| abstract:3 | at most 5 CPU-seconds; several baselines exceed a CPU-hour | AP (max 3.1), C | match |
| abstract:3 | inflation about 5 points; 22-74% of runs | SC (5.05, 5.20), BC (21.7-73.6%) | match |
| intro:20 | all-small 0.490, all-large 0.820 | T math_q15_7 eval | match |
| intro:20 | verifier only about 0.81 | T | MISMATCH M2 (0.790) |
| intro:20 | 39% of the extra cost | T (0.3868) | match |
| intro:20 | 3.5 s -> 8.1 s; all-large shared 4.9 s | P5 (3.494, 8.109, 4.941) | match |
| intro:24 | up to 25.3 points; 17 settings | I (25.333, math500_q15_7) | match |
| intro:24 | researcher alone costs 8.5 points | T complex_q15_7 | MISMATCH M3 (9.0) |
| intro:26 | 1.7-2.2x; 1.0-1.3x | FIT p95 betas (1.666-2.229; 1.001-1.293) | match |
| intro:26 | 1.3% within 10% | L mean_sum_fair_w10 0.013 | match |
| intro:28 | nine settings; about 5 points | SC E6 +5.05 | match |
| intro:28 | 5-20% of answers flip | RR (per plan 0.0-20.5%) | approximate match (see M5) |
| intro:28 | 22-74% | BC | match |
| intro:32 | 15 of 17 settings, one to three agents | none | NO SOURCE N1 |
| intro:32 | within 3-6% | FIT AgentIconq held-out MAPE p95 0.033-0.062 | match |
| intro:38 | 71% of 938; 45% | L (0.708, 0.450) | match |
| intro:38 | 10 of 10 | P6 A2 | match |
| intro:38 | up to 16 points on math; 36 on the 10-agent workflow | P6 A2 (math max 0.215; complex 0.360) | MISMATCH M4 (16); 36 match |
| intro:40 | 729- and 1,024-plan spaces; 96-99%; 1-10% of plans | SR S1 (0.958-0.990) | match |
| intro:42 | order of 10^5 problems; about a thousand times | SC certification (244,181-318,762; 1,285-2,978x) | match |
| intro:42 | about 5 points; 37% -> 16% | SC (36.7% -> 16.1%) | match |
| intro:44 | four tasks, three model families, four workflows, two H100s | T (17 tables), setup | match |
| intro:44 | 44 configurations; 12 of 17 at 5%, 15 of 17 at 10% | S | match |
| intro:44 | ahead of each paper's main method at every budget up to 10% | S pooled table | match |
| intro:44 | 11 of 14 | S HB2 | match |
| intro:44 | at most 5 CPU-seconds and 0.34 GiB | AP (3.1, 0.342) | match |
| intro:44 | qNEHVI one-hour cap; up to 146 GiB | C (qnehvi 3603.4 s, 146.2 GiB) | match |
| intro:44 | lower regret than 40 of 44; 17 of 18 | S HB3 (4 of 44 at or below), HB4 | match |
| intro:57 (Fig. 1) | 3.5 s, 8.1 s, 4.9 s; 16 concurrent problems | P5 | match |
| intro:57 (Fig. 1) | 17 settings, 20 seeds; APE-k pooled over the other 14 | S, C (ape_k capped on 3) | match |
| setup:11 | 6-agent, 5-agent, 5-agent, 10-agent workflows | T | match |
| setup:11 | 729 plans (two settings); 17 settings; 32 to 1,024 plans; 3,154 in total | I n_plans (sum 3,154) | match |
| setup:11 | 178-400 evaluation problems | I eval n_problems | match |
| setup:11 | nine settings, 200-719 new problems | I (all problems - eval: 200-719, 9 settings) | match |
| setup:11 | $0.10/$0.50, $2/$10, $4/$20 | PR | match |
| setup:11 | K=16, 938 pairs, eight settings; K in {4,8,32}, 402 | L | match |
| setup:13 | eps 0.01, 0.02, 0.05; 15 from CC-Gittins's code; 6 from SCOPE's; 4 references | C (17 agentopt incl. 2 CC-Gittins; 7 SCOPE optimizers incl. SCOPEOptimizer) | match |
| setup:15 | b in {1,5,10,30}; 20 seeds; one CPU-hour; 5 CPU-seconds | analyze.py (BUDGETS, N_SEEDS), AP | match |
| setup:17 | 1.1x reference; 10,000 bootstrap resamples; 0.02; 70% | analyze.py / metrics.py (n=10000), prereg | match |
| results:25-33 (Table 1) | HV 1/5/10%: AgentQO 0.917/0.966/0.974; CC-Gittins 0.575/0.944/0.965; 3 obj. 0.629/0.945/0.964; MALBO 0.135/0.697/0.789; SCOPE 0.05 0.148/0.273/0.508; LLMSelector 0.496/0.491/0.461; APE-k 3 obj. 0.913/0.969/0.977; qNEHVI 0.874/0.912/0.931 | S pooled PRIMARY | match |
| results:25-33 (Table 1) | regret 2.29, 3.17, 2.80, 8.01, 9.35, 2.14, 6.77 | S HB3 detail | match |
| results:25-33 (Table 1) | CPU-s 221, 3,600, 402, 413, 190, 3,600, 3,600 | C cpu_s_max (221.2, 3603.3, 402.2, 412.5, 189.5, 3600.0, 3603.4) | match |
| results:25 (Table 1) | AgentQO 4.8 CPU-s | AP | MISMATCH M1 (3.1) |
| results:25-33 (Table 1) | GiB 0.34, 0.7, 133, <4, <4, 0.4, 0.4, 146 | AP, C (0.342, 0.7, 133.0 sampled, none logged >4, 0.4, 0.4, 146.2) | match |
| results:30 (Table 1) | LLMSelector regret -- | S (20.07) | see N4 |
| results:38 | 44 configurations; 12 of 17, 15 of 17; -0.010 [-0.021, -0.001]; -0.008 [-0.021, +0.001] | S HB1 | match |
| results:38 | one of two at 5%, both at 10% | S HB1 X11 | match |
| results:38 | highest HV at 1% | S (0.917, next 0.913) | match |
| results:38 | beats every baseline on the two largest spaces; within 0.003 on the third | S section 2 (math_tiers gaps -0.0022, -0.0003; complex, x3 absent) | match |
| results:38 | isolated HotpotQA 0.86 vs 0.93-0.95 | S section 2 (0.855-0.859 vs 0.925-0.954) | match |
| results:38 | 59-71%; 0.4-1.4%; 8-26%; 45-63% | S constrained (0.585-0.712; 1.004-1.014; SCOPE 1.083-1.256; 0.447-0.629) | match |
| results:40 | 4.8 CPU-s; 0.34 GiB; 340 runs | AP | 4.8 MISMATCH M1; 0.34 and 340 match |
| results:40 | 146 GiB; over two CPU-hours and up to 135 GiB alone | C; CAP (7,396-7,711 CPU-s; PEAK_RSS 135.5) | match |
| results:45 | 1.7-2.2x, 1.0-1.3x; 3-6%; 9-20%; about 30%; about 42% | FIT (betas; MAPE p95: directed 0.033-0.062, symmetric 0.085-0.201, load-only 0.302-0.328, none 0.416-0.426) | match (9 is 8.5 rounded) |
| results:45 | 3.5 s -> 8.1 s; MPS 6.7 s | P5 (3.494, 8.109, 6.739) | match |
| results:56-61 (Table 2) | 0.708/0.925/0.079; 0.450/0.751/0.138; 0.013/0.034/0.560; 0.669/0.928/0.083; 0.453/0.741/0.142 | L ALL rows (frozen, h3cfair, mean_sum_fair; X1b rev1, h3cfair) | match |
| results:66 | 71% of 938; 45%; 1%; +0.26 [0.22, 0.29]; 67% on 402 | L, X1_bootstrap (0.258 [0.222, 0.293]) | match |
| results:66 | K=32 shared and MPS 50-60% within 10% | rev1 X1b pooled (shared 0.610, MPS 0.500) | approximate match (61%) |
| results:66 | median Kendall tau 0.78 | L X1b (0.782 over 27 groups) | match |
| results:66 | 11 of 14; 12 of 14; 1.0%, 25.5%, 97.3% | S HB2 | match |
| results:68 | 10 of 10; up to 16 (math) and 36; 9 of 10; 10 of 10 | P6 (A2, H3a, H4a) | 16 MISMATCH M4; rest match |
| results:73 | 5.05 [4.24, 5.90]; nine settings; +5.20 [4.49, 5.96]; +0.15 [-0.42, 0.73]; -0.57 [-1.09, -0.07] | SC | match |
| results:73 | +5.0 and +5.5; 22-74% | BC (5.02, 5.53; 21.7-73.6%) | match |
| results:78 (Fig.) | 10% budget, 20 seeds, 9 settings; tau = 1.34; 12.8% | BC, prereg | match |
| results:82 | 36.7% -> 16.1%; p = 3x10^-9; -1.41 -> -0.21; 100%; 60% | SC | match |
| results:82 | 96% all-large | BC (MALBO secondary: 4.4% not all-large) | match |
| results:82 | 15.0 [7.8, 22.2] | BC (a2) | match |
| results:82 | 2.29; 40 of 44; 1.93-2.24; 2.14; +0.36 [-1.11, +2.33] | S HB3 | match |
| results:84 | 5-20%; 1-2.6 points; about 4 points (Phi) | RR (flips 0.0-20.5%; shifts 0.11-2.58; math_phi len change +4.12) | 1-2.6 MISMATCH M5; others match |
| results:89 | six settings; 0.8; 1.0; 3.4 at k=3 | none | NO SOURCE N2 |
| results:89 | zero regret for one upgrade; structural rule lost 24-28 points (MATH-500 and coding) | X11 H1d | MISMATCH M6 (coding 0 and 8) |
| results:89 | 17 of 18; 4.0 against 0.0 | S HB4 | match |
| results:91 | 1.4-9.4; up to 25.3 (MATH-500); 14 of 17; 4.6 -> 2.4 | I (1.435-9.399; 25.333; 14/17; 4.551 -> 2.435) | match |
| results:91 | 9.4 -> 7.5 | I (9.399 -> 7.446) | MISMATCH M7 |
| results:91 | 32- and 64-plan spaces; up to 0.07; 0.96 vs 0.89 | SR s2 cells (max gap 0.0751; 0.9619 vs 0.8868) | 0.07 MISMATCH M8; rest match |
| results:91 | tied on the 1,024-plan space | SR s2 cells | MISMATCH M9 (1%: -0.026) |
| results:91 | S2 held only in part | SR (S2: PARTIAL) | match |
| results:91 | three-tier 2-5% (0.99 vs 0.94) | SR | match, incomplete M10 |
| results:93 | 96-99%; 1-10%; 729/1,024 plans | SR S1 | match |
| results:93 | 0.975-1.04 | SR S5 (1.025-1.043), S5b 0.975, S5c 0.984 | match |
| results:93 | 7 wins, 22 ties, 26 losses | SR S4 | match |
| results:93 | 23 wins, 2 losses; 9 wins, 18 ties, 6 losses; p = 0.61 | SR S4B (23/8/2; 9/18/6, p 0.6072) | match |
| results:93 | 31% and 39% | X11 H5c b2 (0.3088, 0.3917) | match |
| limits:10 | 20-37% of problems | none | NO SOURCE N3 |
| limits:10 | up to 32B; two H100; at most two models per GPU | T, setup | match |
| limits:10 | 32 to 1,024 plans; 15 of the 17 settings | I; 17 - 2 registered (X11) | match |
| limits:12 | 0.02; one case of 18 | S HB1, HB4 | match |
| proposition:36 | |S|=5, R=8, delta=0.05, tau=1.34 -> 3.3x10^5; 5 points -> 1.5x10^4 | closed form (8 ln 1600 / 0.0134^2 = 328,700; / 0.0634^2 = 14,700) | match |
| proposition:36 | 244,000-319,000; 1,285-2,978 times; 89-200 problems | SC certification table | match |
| proposition:36 | 95% interval | split confirmation registration | match |
| appendix_fairness:10 | 101 of 101; 65 and 10; ConfigOptimizer same pattern | RC (node) | match |
| appendix_fairness:10 | within 0.01 | RC (largest gap 0.007) | match |
| appendix_fairness:10 | 0.954167; 56 tests | RC | match |
| appendix_fairness:10 | five output files flagged | RC NODE RERUN (6 of 25) | MISMATCH M11 |
| appendix_fairness:12 | 2x Xeon Gold 6240R, 187 GiB | hb/RUN_ENV.txt | match |
| appendix_fairness:12 | 2,467 jobs; 2,446 byte-identical; 13 of 45; 8 within 1e-9 | NR (batch rows 2,467; BayesianOptimizer 24/8/13) | match |
| appendix_fairness:12 | about 1.7x slower | fairness log 150 (1.72) | match |
| appendix_fairness:12 | no job that finished on the laptop hit the cap on the node | NR (capped 0) | match |
| appendix_fairness:12 | repeating 45 jobs: byte-identical | EQ (5 methods x 9 comparisons, all identical) | match |
| appendix_fairness:14 | nineteen pairs; the three largest spaces; EGE-SR 3 obj. on the 1,024-plan space | C (time_cap: 3+3+3+3+3+3+1 = 19) | match |
| appendix_fairness:14 | 3,408-3,582 CPU-seconds | CAP (3,408.2-3,581.8) | match |
| appendix_fairness:14 | every verdict the same under the literal rule | S vs sensitivity_literal_cap/summary.md | match |
| appendix_fairness:14 | at least 180 CPU-hours | 9 pairs x 20 seeds x 1 h (C) | match |

## Provenance notes found during the audit
- results/v2/B/agentqo_cpu_seconds.csv (the 4.8) is Mac-made (written Dec 12 00:29 CT, before the node work); the node
  equivalent is third_party/.work/agentqo_peak/jobs.csv (max 3.1 CPU-s). Added to provenance.md.
- latsim/REPORT.md and split_confirmation/exploratory/confound_check.md are hand-written; every number used from them
  was checked against the node CSVs above (latsim compare/*, run_to_run.csv).
- summary.md section 5 (node) prints Atlas "5 of 25"; the node reproduction rerun found 6 (fixed text in report.py).

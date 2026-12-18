# Paper number audit, Dec 18b package (fairness log 174)

Package: AgentQO_ICML_Draft_Dec18b.zip (sha256 67079bc5964f063e...), unzipped into ~/Downloads/AgentQO_ICML_Draft_Dec18b/.
No paper file was edited. limits.tex and proposition.tex are byte-identical to Dec18; every other line of the seven files
that did not change was audited in paper_audit_20261218.md and still holds. Below: every changed line, then N1 and N3.

## STILL OPEN (top)

| # | paper (file:line) | paper says | node (results/v2/n1_n3, scripts/v2/n1_n3.py at 776cdaff3) | verdict |
|---|---|---|---|---|
| N1 | intro.tex:32 | "in 15 of 17 settings, a plan that upgrades one to three agents is not significantly worse than the best uniform plan" | 16 of 17 (only hotpot_iso_q15_7 has no qualifying plan) | MISMATCH (16) |
| N3 | limits.tex:10 | "the large verifier helps on only 20-37% of problems" | 20.5-36.5% (math_q15_7, math_q3_14, math_granite, math_phi, complex_q15_7) | match (both ends are halves: 20.5% prints as 20 or 21; half-up rounding gives 21-37%) |

## Changed lines in Dec18b

| file:line | change | node source | verdict |
|---|---|---|---|
| abstract:3, intro:44, setup:15 | at most 3.1 CPU-seconds | agentqo_peak/jobs.csv cpu_s max 3.1 (340 runs) | match (M1 closed) |
| intro:20 | verifier only 0.79 | math_q15_7 eval 0.790 | match (M2 closed) |
| intro:24 | one researcher costs 9.0 points | complex_q15_7 only_researcher_2 -9.00 | match (M3 closed) |
| intro:38, results:68 | up to 21.5 points on math (Qwen 3B/14B; 16 with 1.5B/7B) | P6 A2 0.215 / 0.160 | match (M4 closed) |
| intro:40 | first upgrade zero regret on new problems in 7 of 9 settings; within tau of exact Shapley in 17 of 18 | hb/hb4.csv (k=1 UV zero regret in 7 of 9) and summary.md HB4 (17 of 18) | match |
| results:25 (Table 1) | AgentQO 3.1 CPU-s | as above | match |
| results:30 (Table 1) | LLMSelector regret 20.07 | summary.md HB3 | match (N4 closed) |
| results:40 | 3.1 CPU-seconds | as above | match |
| results:84 | 0.1-2.6 points on average, up to about twice tau | run_to_run.csv (+0.11 ... -2.58; 2.58/1.34 = 1.93) | match (M5 closed) |
| results:89 | top agent zero regret in 7 settings (mean 0.5), top two in 6 (mean 0.7), against 0.4 and 0.25 for exact Shapley | hb4.csv k=1 UV mean 0.500, zero 7; k=2 UV mean 0.698, zero 6; Shapley k=1 0.426, k=2 0.253 | match (N2 closed) |
| results:89 | 17 of 18 (HB4) | summary.md HB4 | match |
| results:89 | k=3 mean regret 1.4, 7.3 on isolated HotpotQA | hb4.csv k=3 UV mean 1.395; hotpot_iso_q15_7 7.33 | match |
| results:89 | MATH-500 24-28, coding up to 8 | X11 H1d (0.24, 0.275; 0.00, 0.08) | match (M6 closed) |
| results:91 | 9.4 -> 7.4 | interaction_errors.csv 9.399 -> 7.446 | match (M7 closed) |
| results:91 | up to 0.075 | s2_paired_cells.csv 0.0751 | match (M8 closed) |
| results:91 | 1,024-plan space tied from 2% upward, 0.026 behind at 1% | s2_paired_cells.csv complex_q15_7 | match (M9 closed) |
| results:91 | three-tier 1-5% (0.96-0.99 against 0.91-0.94) | summary_acc_cost.csv (0.958/0.988/0.990 vs 0.908/0.937/0.937) | match (M10 closed) |
| appendix_fairness:10 | six output files | reproduction_checks.md NODE RERUN (6 of 25) | match (M11 closed) |
| figures/fig1a.py | Shared + MPS aggregator+verifier 7.248 | P5 shared_mps 3-repeat mean 7.248 | match (F1 closed) |

## N1 per setting (eval split; 10,000 paired bootstrap resamples, default_rng(0); fairness log 174)

Best uniform plan, number of 1-3-upgrade plans, how many are not significantly worse, the cheapest of those, and its share of
the extra API cost of all-large over all-small.

| setting | best uniform (acc) | candidates | qualifying | cheapest qualifying (acc) | upgrades | extra-cost share |
|---|---|---|---|---|---|---|
| code_c15_7 | all_large (0.758) | 25 | 3 | planner+coder+fixer (0.742) | 3 | 52.7% |
| complex_q15_7 | all_large (0.795) | 175 | 46 | only_verifier (0.855) | 1 | 26.9% |
| hotpot_granite | all_large (0.517) | 25 | 10 | hop_2+aggregator (0.497) | 2 | 38.4% |
| hotpot_iso_granite | all_large (0.542) | 25 | 1 | hop_2+aggregator+verifier (0.505) | 3 | 39.7% |
| hotpot_iso_q15_7 | all_large (0.527) | 25 | 0 | none | - | - |
| hotpot_phi | all_large (0.500) | 25 | 25 | only_verifier (0.500) | 1 | 17.0% |
| hotpot_q15_7 | all_large (0.490) | 25 | 5 | aggregator+verifier (0.490) | 2 | 40.7% |
| hotpot_q7_32 | all_large (0.502) | 25 | 25 | only_aggregator (0.530) | 1 | 18.9% |
| math500_q15_7 | all_large (0.650) | 41 | 16 | only_verifier (0.647) | 1 | 34.7% |
| math500_q7_32 | all_large (0.770) | 41 | 8 | planner+aggregator+verifier (0.730) | 3 | 44.5% |
| math_granite | all_large (0.743) | 41 | 4 | step_1+aggregator+verifier (0.695) | 3 | 46.4% |
| math_phi | all_large (0.950) | 41 | 16 | only_verifier (0.945) | 1 | 27.4% |
| math_q15_7 | all_large (0.820) | 41 | 12 | only_verifier (0.790) | 1 | 38.7% |
| math_q3_14 | all_large (0.882) | 41 | 15 | only_verifier (0.868) | 1 | 28.0% |
| math_q7_32 | all_large (0.930) | 41 | 15 | only_verifier (0.917) | 1 | 24.0% |
| math_tiers | all_xl (0.875) | 232 | 57 | step_2=large+verifier=large (0.825) | 2 | 51.3% |
| x3_cross_family | all_xl (0.930) | 232 | 115 | step_1=large (0.900) | 1 | 10.8% |

Summary: 16 of 17 settings; extra-cost share median 36.5%, range 10.8-52.7%.
Against v2: 15 of 17 -> 16 of 17 (DIFFERS); median about 35% -> 36.5% (about the same); range 5-53% -> 10.8-52.7% (lower end
DIFFERS). For the two three-choice settings the share uses all_small and all_large (genomes 0...0 and 1...1), as registered;
their best uniform plan is all_xl.

## N3 per setting (eval split)

| setting | upgraded plan | problems | helps (upgrade right, all-small wrong) | hurts (the reverse) |
|---|---|---|---|---|
| math_q15_7 | only_verifier | 400 | 34.0% | 4.0% |
| math_q3_14 | only_verifier | 400 | 23.0% | 3.75% |
| math_granite | only_verifier | 400 | 23.0% | 4.25% |
| math_phi | only_verifier | 400 | 20.5% | 0.5% |
| complex_q15_7 | only_verifier | 200 | 36.5% | 1.0% |
| hotpot_q15_7 | only_aggregator | 400 | 16.5% | 5.5% |

Against v2: helps 20-37% -> 20.5-36.5% (same within rounding); 16.5% on HotpotQA (same); hurts 0.5-5.5% (same).

## Dec 18c package (2026-12-18)

AgentQO_ICML_Draft_Dec18c.zip (sha256 b01627a14991f567...), unzipped into ~/Downloads/AgentQO_ICML_Draft_Dec18c/; no paper
file edited. Against Dec18b only intro.tex and limits.tex differ (every other file in the package is byte-identical).

| file:line | Dec18c says | node source | verdict |
|---|---|---|---|
| intro:32 | in 16 of 17 settings, a plan upgrading one to three agents is not significantly worse than the best uniform plan | results/v2/n1_n3/n1_cheap_plan.csv (16 of 17) | match (N1 closed) |
| limits:10 | upgrading the verifier alone helps on 20.5-36.5% of problems and hurts on 0.5-4.25% | results/v2/n1_n3/n3_headroom.csv, the five verifier settings (helps 20.5-36.5%, hurts 0.5-4.25%; the HotpotQA aggregator row, 16.5% / 5.5%, is correctly left out) | match (N3 closed) |

Result: no open number. Every number in abstract, intro, setup, results, limits, proposition and appendix_fairness of the
Dec18c package matches a node output.

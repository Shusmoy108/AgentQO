# D3: sources of Figure 1a and of the running example

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c7b50218d9e60b9b3cf5ecce6e3636516bd45bf4 tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

Figure 1a and the 3.5 s / 8.1 s / 6.7 s in the text are P5 means of 3 repeats. X1 timed the same plans again (2 repeats, separate and shared only); the 938 pairs, DEP2 and the running-example limits use X1. Both are measured; they are different runs.

| plan | placement | Figure 1a | P5 mean | P5 repeats | P5 range | X1 mean | X1 repeats | X1 range | matches P5 to the printed digits |
|---|---|---|---|---|---|---|---|---|---|
| all_small | separate | 2.40 | 2.44 | 3 | 2.37-2.56 | 2.56 | 2 | 2.50-2.62 | True |
| only_verifier | separate | 3.50 | 3.49 | 3 | 3.46-3.52 | 3.49 | 2 | 3.44-3.53 | True |
| aggregator+verifier | separate | 4.80 | 4.76 | 3 | 4.46-5.25 | 4.43 | 2 | 4.41-4.44 | True |
| all_large | separate | 5.10 | 5.10 | 3 | 5.00-5.19 | 5.09 | 2 | 5.01-5.16 | True |
| all_small | shared | 2.50 | 2.52 | 3 | 2.25-2.75 | 2.52 | 2 | 2.29-2.76 | True |
| only_verifier | shared | 8.10 | 8.11 | 3 | 8.09-8.15 | 7.62 | 2 | 7.57-7.67 | True |
| aggregator+verifier | shared | 8.80 | 8.78 | 3 | 8.75-8.83 | 9.00 | 2 | 8.46-9.54 | True |
| all_large | shared | 4.90 | 4.94 | 3 | 4.82-5.03 | 4.99 | 2 | 4.88-5.09 | True |
| all_small | shared_mps | 2.70 | 2.66 | 3 | 2.61-2.74 |  | 0 |  | True |
| only_verifier | shared_mps | 6.70 | 6.74 | 3 | 6.66-6.88 |  | 0 |  | True |
| aggregator+verifier | shared_mps | 7.25 | 7.25 | 3 | 7.15-7.42 |  | 0 |  | True |
| all_large | shared_mps | 5.10 | 5.14 | 3 | 5.13-5.16 |  | 0 |  | True |

Source: `results/v2/liu/D3/figure1a_sources.csv`

P5 files: `results/v2/P5/{separate,shared,shared_mps}/placement_summary.csv`; X1 files: `results/v2/X1/math_q15_7/{separate,shared}/placement_summary.csv`.

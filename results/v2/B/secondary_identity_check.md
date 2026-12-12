# cc_gittins_3d SECONDARY trace wrapper: identity test (fairness log 85)

Code: HEAD cc9bf5feb05a4a13d3cb95b527e231a30d6c3723 plus the working-tree adapter; outputs in /var/folders/2g/ffgh6rz56_9g4ww46gxp3fw80000gn/T/secondary_identity_bm_awepk.

| setting | seed | A == B (bytes) | A == batch file | trace rows | trace rows == A rows |
|---|---|---|---|---|---|
| code_c15_7 | 0 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| code_c15_7 | 1 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| hotpot_q15_7 | 0 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| hotpot_q15_7 | 1 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| math500_q15_7 | 0 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| math500_q15_7 | 1 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |

RESULT: PASS

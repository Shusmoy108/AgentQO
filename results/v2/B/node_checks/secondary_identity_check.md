# cc_gittins_3d SECONDARY trace wrapper: identity test (fairness log 85)

Code: HEAD 2bf1f5032c4cb31d4a34a20f39ed3e2bcd13f805 plus the working-tree adapter; outputs in /tmp/secondary_identity_wxn9y9s3.

| setting | seed | A == B (bytes) | A == batch file | trace rows | trace rows == A rows |
|---|---|---|---|---|---|
| code_c15_7 | 0 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| code_c15_7 | 1 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| hotpot_q15_7 | 0 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| hotpot_q15_7 | 1 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| math500_q15_7 | 0 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |
| math500_q15_7 | 1 | True | True | 4 (0.01, 0.05, 0.1, 0.3) | True |

RESULT: PASS

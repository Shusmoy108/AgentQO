# D2: within-run optimism at the 10% budget

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c7b50218d9e60b9b3cf5ecce6e3636516bd45bf4 tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

Difference to all-large on the problems that selected the plan, minus the same on the other evaluation problems. Plans other than all-large; 9 settings with new problems, 20 seeds; cluster bootstrap over (setting, seed).

| method | plans | settings | optimism, points | 95% low | 95% high | problems selecting (mean) |
|---|---|---|---|---|---|---|
| AgentQO safe mode, shortlisted plans (half A against half B) | 282 | 9 | 5.05 | 4.24 | 5.90 | 99.15 |
| AgentQO, pick | 73 | 7 | 3.08 | 2.19 | 4.01 | 176.37 |
| agentopt:cc_gittins (primary) | 137 | 9 | 5.02 | 3.67 | 6.35 | 57.84 |
| agentopt:cc_gittins (secondary) | 103 | 9 | 5.71 | 4.25 | 7.23 | 68.08 |
| agentopt:cc_gittins_3d (primary) | 124 | 7 | 5.53 | 3.99 | 7.08 | 42.90 |
| agentopt:cc_gittins_3d (secondary) | 66 | 7 | 0.99 | -1.02 | 3.04 | 110.73 |

Source: `results/v2/liu/D2/optimism.csv`

Left out, every pick measured on all evaluation problems: llmselector:official_no_diagnoser (own), malbo:botorch_qlogehvi (primary), malbo:botorch_qlogehvi (secondary), scope:SCOPEOptimizer (own).

Baseline rows are read from results/split_confirmation/exploratory/baseline_curse.csv (node output); AgentQO rows are computed here.

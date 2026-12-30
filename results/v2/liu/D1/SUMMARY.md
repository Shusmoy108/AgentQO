# D1: Table 3 without the 30 pairs timed in P5

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c7b50218d9e60b9b3cf5ecce6e3636516bd45bf4 tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

## 908 pairs not timed in P5

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 908 | 0.706 | 0.926 | 0.079 | 0.047 | 0.033 |
| latsim-B | 908 | 0.476 | 0.782 | 0.134 | 0.100 | 0.089 |
| latsim-S (strict) | 908 | 0.583 | 0.826 | 0.116 | 0.078 | 0.048 |
| analytic | 908 | 0.441 | 0.743 | 0.141 | 0.092 | 0.086 |
| analytic-B | 908 | 0.400 | 0.716 | 0.153 | 0.100 | 0.094 |
| summed latencies (Table 3) | 908 | 0.013 | 0.035 | 0.564 | -0.564 | -0.650 |

Source: `results/v2/liu/D1/table3_908.csv`

## 938 pairs (paper)

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 938 | 0.708 | 0.925 | 0.079 | 0.046 | 0.033 |
| latsim-B | 938 | 0.483 | 0.787 | 0.132 | 0.099 | 0.087 |
| latsim-S (strict) | 938 | 0.582 | 0.825 | 0.116 | 0.077 | 0.047 |
| analytic | 938 | 0.450 | 0.751 | 0.138 | 0.088 | 0.082 |
| analytic-B | 938 | 0.410 | 0.724 | 0.150 | 0.097 | 0.090 |
| summed latencies (Table 3) | 938 | 0.013 | 0.034 | 0.560 | -0.560 | -0.647 |

Source: `results/v2/liu/D1/table3_908.csv`

## 30 pairs timed in P5

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 30 | 0.767 | 0.900 | 0.067 | 0.019 | -0.002 |
| latsim-B | 30 | 0.700 | 0.933 | 0.090 | 0.065 | 0.050 |
| latsim-S (strict) | 30 | 0.567 | 0.800 | 0.124 | 0.048 | 0.008 |
| analytic | 30 | 0.733 | 0.967 | 0.061 | -0.004 | 0.004 |
| analytic-B | 30 | 0.733 | 0.967 | 0.061 | -0.004 | 0.004 |
| summed latencies (Table 3) | 30 | 0.000 | 0.000 | 0.430 | -0.430 | -0.375 |

Source: `results/v2/liu/D1/table3_908.csv`

## latsim by placement (908 pairs)

| predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median | placement |
|---|---|---|---|---|---|---|---|
| latsim (frozen, plan's own tokens) | 305 | 0.757 | 0.915 | 0.075 | 0.019 | 0.004 | separate |
| latsim (frozen, plan's own tokens) | 603 | 0.680 | 0.932 | 0.081 | 0.061 | 0.047 | shared |

Source: `results/v2/liu/D1/by_placement.csv`


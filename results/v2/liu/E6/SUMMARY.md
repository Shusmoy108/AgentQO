# E6: latsim's error by overlap (descriptive)

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c039b20d6bb54ced702a750677feca747db2a60d tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

603 shared primary pairs: 599 with two or more models, 4 with one (no overlap; not in the terciles).

## Terciles of the measured overlap omega

| group | range | predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|---|---|
| low | 0.16-0.87 | latsim | 200 | 0.705 | 0.930 | 0.078 | 0.056 | 0.042 |
| low | 0.16-0.87 | latsim-B | 200 | 0.480 | 0.725 | 0.156 | 0.125 | 0.093 |
| middle | 0.87-0.92 | latsim | 199 | 0.683 | 0.930 | 0.082 | 0.062 | 0.049 |
| middle | 0.87-0.92 | latsim-B | 199 | 0.392 | 0.719 | 0.145 | 0.122 | 0.114 |
| high | 0.92-0.99 | latsim | 200 | 0.650 | 0.935 | 0.083 | 0.063 | 0.057 |
| high | 0.92-0.99 | latsim-B | 200 | 0.460 | 0.775 | 0.132 | 0.114 | 0.106 |

Source: `results/v2/liu/E6/by_omega.csv`

## Terciles of the busy fraction of the larger model(s)

| group | range | predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|---|---|
| low | 0.39-0.97 | latsim | 200 | 0.705 | 0.920 | 0.079 | 0.052 | 0.037 |
| low | 0.39-0.97 | latsim-B | 200 | 0.435 | 0.750 | 0.144 | 0.117 | 0.106 |
| middle | 0.97-0.99 | latsim | 199 | 0.698 | 0.940 | 0.082 | 0.067 | 0.061 |
| middle | 0.97-0.99 | latsim-B | 199 | 0.447 | 0.764 | 0.137 | 0.124 | 0.115 |
| high | 0.99-1.00 | latsim | 200 | 0.635 | 0.935 | 0.082 | 0.064 | 0.051 |
| high | 0.99-1.00 | latsim-B | 200 | 0.450 | 0.705 | 0.152 | 0.121 | 0.095 |

Source: `results/v2/liu/E6/by_u_other.csv`

## Terciles of the busy fraction of the small model

| group | range | predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|---|---|
| low | 0.00-0.88 | latsim | 200 | 0.655 | 0.940 | 0.081 | 0.066 | 0.070 |
| low | 0.00-0.88 | latsim-B | 200 | 0.445 | 0.715 | 0.156 | 0.132 | 0.103 |
| middle | 0.88-0.96 | latsim | 199 | 0.673 | 0.915 | 0.085 | 0.068 | 0.049 |
| middle | 0.88-0.96 | latsim-B | 199 | 0.457 | 0.744 | 0.135 | 0.117 | 0.105 |
| high | 0.96-1.00 | latsim | 200 | 0.710 | 0.940 | 0.077 | 0.048 | 0.034 |
| high | 0.96-1.00 | latsim-B | 200 | 0.430 | 0.760 | 0.142 | 0.113 | 0.105 |

Source: `results/v2/liu/E6/by_u_small.csv`

## One model against several

| group | predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|---|
| one model | latsim | 4 | 0.750 | 1.000 | 0.093 | 0.032 | 0.018 |
| one model | latsim-B | 4 | 0.750 | 0.750 | 0.115 | 0.054 | 0.018 |
| two or more models | latsim | 599 | 0.679 | 0.932 | 0.081 | 0.061 | 0.047 |
| two or more models | latsim-B | 599 | 0.444 | 0.740 | 0.144 | 0.121 | 0.105 |

Source: `results/v2/liu/E6/by_models.csv`

## By setting and omega tercile

| group | predictor | pairs | within 10% | within 20% | MAPE | signed error, mean | signed error, median |
|---|---|---|---|---|---|---|---|
| complex_q15_7 / high | latsim | 84 | 0.786 | 0.964 | 0.063 | 0.040 | 0.027 |
| complex_q15_7 / high | latsim-B | 84 | 0.571 | 0.821 | 0.114 | 0.096 | 0.063 |
| complex_q15_7 / low | latsim | 43 | 0.814 | 0.907 | 0.071 | 0.040 | 0.031 |
| complex_q15_7 / low | latsim-B | 43 | 0.233 | 0.349 | 0.284 | 0.267 | 0.294 |
| complex_q15_7 / middle | latsim | 56 | 0.821 | 1.000 | 0.062 | 0.040 | 0.031 |
| complex_q15_7 / middle | latsim-B | 56 | 0.304 | 0.571 | 0.187 | 0.166 | 0.178 |
| hotpot_iso_q15_7 / high | latsim | 10 | 0.100 | 0.900 | 0.141 | 0.141 | 0.142 |
| hotpot_iso_q15_7 / high | latsim-B | 10 | 0.300 | 0.600 | 0.171 | 0.171 | 0.173 |
| hotpot_iso_q15_7 / low | latsim | 8 | 0.250 | 0.750 | 0.168 | 0.168 | 0.158 |
| hotpot_iso_q15_7 / low | latsim-B | 8 | 0.125 | 0.500 | 0.197 | 0.197 | 0.196 |
| hotpot_iso_q15_7 / middle | latsim | 12 | 0.167 | 0.583 | 0.171 | 0.171 | 0.158 |
| hotpot_iso_q15_7 / middle | latsim-B | 12 | 0.167 | 0.583 | 0.178 | 0.178 | 0.167 |
| hotpot_q15_7 / high | latsim | 9 | 0.000 | 0.444 | 0.228 | 0.228 | 0.224 |
| hotpot_q15_7 / high | latsim-B | 9 | 0.000 | 0.222 | 0.273 | 0.273 | 0.309 |
| hotpot_q15_7 / low | latsim | 11 | 0.000 | 0.364 | 0.219 | 0.219 | 0.206 |
| hotpot_q15_7 / low | latsim-B | 11 | 0.000 | 0.273 | 0.257 | 0.257 | 0.256 |
| hotpot_q15_7 / middle | latsim | 10 | 0.100 | 0.300 | 0.217 | 0.217 | 0.207 |
| hotpot_q15_7 / middle | latsim-B | 10 | 0.000 | 0.400 | 0.264 | 0.264 | 0.278 |
| math_granite / high | latsim | 14 | 0.714 | 1.000 | 0.069 | 0.033 | 0.029 |
| math_granite / high | latsim-B | 14 | 0.500 | 0.929 | 0.095 | 0.054 | 0.044 |
| math_granite / low | latsim | 26 | 0.731 | 1.000 | 0.063 | 0.022 | 0.020 |
| math_granite / low | latsim-B | 26 | 0.500 | 0.923 | 0.100 | 0.055 | 0.066 |
| math_granite / middle | latsim | 22 | 0.909 | 1.000 | 0.048 | 0.002 | -0.002 |
| math_granite / middle | latsim-B | 22 | 0.455 | 0.909 | 0.110 | 0.047 | 0.084 |
| math_phi / high | latsim | 11 | 0.727 | 1.000 | 0.089 | 0.026 | 0.051 |
| math_phi / high | latsim-B | 11 | 0.636 | 0.909 | 0.108 | 0.096 | 0.082 |
| math_phi / low | latsim | 26 | 0.769 | 1.000 | 0.072 | 0.061 | 0.077 |
| math_phi / low | latsim-B | 26 | 0.538 | 0.923 | 0.107 | 0.054 | 0.068 |
| math_phi / middle | latsim | 25 | 0.680 | 1.000 | 0.074 | 0.054 | 0.053 |
| math_phi / middle | latsim-B | 25 | 0.520 | 0.880 | 0.099 | 0.062 | 0.055 |
| math_q15_7 / high | latsim | 12 | 0.917 | 1.000 | 0.044 | 0.029 | 0.016 |
| math_q15_7 / high | latsim-B | 12 | 0.500 | 1.000 | 0.078 | 0.070 | 0.102 |
| math_q15_7 / low | latsim | 26 | 0.846 | 0.962 | 0.063 | 0.021 | 0.032 |
| math_q15_7 / low | latsim-B | 26 | 0.769 | 0.962 | 0.079 | 0.028 | 0.042 |
| math_q15_7 / middle | latsim | 19 | 0.842 | 1.000 | 0.051 | 0.034 | 0.036 |
| math_q15_7 / middle | latsim-B | 19 | 0.737 | 1.000 | 0.072 | 0.046 | 0.035 |
| math_q3_14 / high | latsim | 17 | 0.882 | 1.000 | 0.051 | 0.033 | 0.018 |
| math_q3_14 / high | latsim-B | 17 | 0.529 | 1.000 | 0.094 | 0.081 | 0.093 |
| math_q3_14 / low | latsim | 33 | 0.788 | 1.000 | 0.047 | 0.039 | 0.028 |
| math_q3_14 / low | latsim-B | 33 | 0.758 | 0.970 | 0.072 | 0.043 | 0.043 |
| math_q3_14 / middle | latsim | 12 | 0.917 | 1.000 | 0.063 | 0.062 | 0.066 |
| math_q3_14 / middle | latsim-B | 12 | 0.417 | 0.917 | 0.092 | 0.092 | 0.122 |
| math_tiers / high | latsim | 43 | 0.442 | 0.907 | 0.105 | 0.099 | 0.104 |
| math_tiers / high | latsim-B | 43 | 0.279 | 0.605 | 0.179 | 0.152 | 0.135 |
| math_tiers / low | latsim | 27 | 0.630 | 1.000 | 0.077 | 0.068 | 0.079 |
| math_tiers / low | latsim-B | 27 | 0.481 | 0.667 | 0.179 | 0.154 | 0.099 |
| math_tiers / middle | latsim | 43 | 0.535 | 0.953 | 0.095 | 0.074 | 0.084 |
| math_tiers / middle | latsim-B | 43 | 0.395 | 0.651 | 0.143 | 0.133 | 0.114 |

Source: `results/v2/liu/E6/by_setting_omega.csv`

## Caveats

- omega and the busy fractions come from the request times of the timed runs, mean of their repeats; the span is first request start to last request end.
- With three models, omega is the share of time at least two are busy.

# E5: which pairs to correct (descriptive)

host=agentqo cpu=Intel(R) Xeon(R) Gold 6240R CPU @ 2.40GHz commit=c039b20d6bb54ced702a750677feca747db2a60d tag=prereg-liu-v1@ff7975d5e70392fabeeab66188544dbac41b095b

## Pooled over the 17 settings

| budget | rule | mean error on unmeasured plans (points) | max error (points) | HV ratio |
|---|---|---|---|---|
| 0.010 | adjacent | 15.225 | 33.727 | 0.914 |
| 0.010 | frozen | 15.642 | 35.489 | 0.917 |
| 0.010 | oracle | 15.012 | 33.984 | 0.915 |
| 0.010 | random | 15.283 | 33.932 | 0.915 |
| 0.050 | adjacent | 7.616 | 18.178 | 0.969 |
| 0.050 | frozen | 7.505 | 18.439 | 0.966 |
| 0.050 | oracle | 7.432 | 18.706 | 0.968 |
| 0.050 | random | 8.042 | 19.083 | 0.965 |
| 0.100 | adjacent | 5.673 | 14.111 | 0.976 |
| 0.100 | frozen | 5.360 | 13.548 | 0.974 |
| 0.100 | oracle | 5.326 | 14.060 | 0.978 |
| 0.100 | random | 6.193 | 15.292 | 0.974 |

Source: `results/v2/liu/E5/by_setting.csv`

## Isolated HotpotQA only

| budget | rule | mean error on unmeasured plans (points) | max error (points) | HV ratio |
|---|---|---|---|---|
| 0.010 | adjacent | 18.471 | 37.461 | 0.851 |
| 0.010 | frozen | 19.248 | 40.487 | 0.846 |
| 0.010 | oracle | 18.767 | 37.747 | 0.853 |
| 0.010 | random | 18.732 | 39.153 | 0.846 |
| 0.050 | adjacent | 8.557 | 19.156 | 0.933 |
| 0.050 | frozen | 9.026 | 22.142 | 0.899 |
| 0.050 | oracle | 8.951 | 20.191 | 0.925 |
| 0.050 | random | 8.721 | 19.522 | 0.906 |
| 0.100 | adjacent | 5.635 | 12.861 | 0.940 |
| 0.100 | frozen | 6.595 | 15.807 | 0.908 |
| 0.100 | oracle | 6.008 | 13.343 | 0.937 |
| 0.100 | random | 6.244 | 13.977 | 0.925 |

Source: `results/v2/liu/E5/by_setting.csv`

## The largest interaction of each setting, and how often frozen AgentQO's 3 pairs include it

| setting | pair | I_points | in_top3_by_true_gain | seeds with it, 0.01 | seeds with it, 0.05 | seeds with it, 0.1 | best |I| rank among top-3 pairs (true gains) |
|---|---|---|---|---|---|---|---|
| math_q15_7 | aggregator x verifier | -12.500 | True | 0.300 | 0.000 | 0.000 | 1 |
| hotpot_q15_7 | hop_1 x verifier | -6.000 | True | 0.100 | 0.200 | 0.150 | 1 |
| hotpot_iso_q15_7 | planner x hop_1 | -6.500 | True | 0.450 | 0.200 | 0.250 | 1 |
| math_tiers | aggregator=large x verifier=large | -14.500 | True | 0.000 | 0.000 | 0.000 | 1 |
| complex_q15_7 | researcher_1 x step_2_2 | -13.000 | False | 0.000 | 0.000 | 0.000 | 2 |
| math_q3_14 | aggregator x verifier | -4.000 | True | 0.150 | 0.000 | 0.000 | 1 |
| math_granite | planner x aggregator | -7.500 | True | 0.200 | 0.250 | 0.600 | 1 |
| hotpot_granite | hop_1 x hop_2 | -2.750 | False | 0.350 | 0.200 | 0.150 | 6 |
| hotpot_iso_granite | planner x hop_1 | 3.250 | False | 0.450 | 0.050 | 0.200 | 4 |
| math_phi | aggregator x verifier | -10.000 | True | 0.250 | 0.000 | 0.000 | 1 |
| hotpot_phi | aggregator x verifier | -8.750 | True | 0.100 | 0.400 | 0.400 | 1 |
| math500_q15_7 | aggregator x verifier | -12.333 | True | 0.350 | 0.000 | 0.050 | 1 |
| code_c15_7 | planner x fixer | -5.618 | True | 0.250 | 0.500 | 0.450 | 1 |
| math_q7_32 | step_3 x verifier | 2.500 | False | 0.000 | 0.050 | 0.000 | 8 |
| math500_q7_32 | planner x step_3 | -5.000 | False | 0.400 | 0.100 | 0.250 | 3 |
| hotpot_q7_32 | aggregator x verifier | -3.250 | True | 0.100 | 0.100 | 0.250 | 1 |
| x3_cross_family | aggregator=large x verifier=large | -8.500 | False | 0.000 | 0.000 | 0.000 | 3 |

Source: `results/v2/liu/E5/largest_interaction.csv`

## Every setting

| setting | budget | rule | err_mean | err_max | hv |
|---|---|---|---|---|---|
| code_c15_7 | 0.010 | adjacent | 25.178 | 45.337 | 0.828 |
| code_c15_7 | 0.010 | frozen | 24.778 | 45.637 | 0.846 |
| code_c15_7 | 0.010 | oracle | 24.304 | 45.740 | 0.844 |
| code_c15_7 | 0.010 | random | 23.271 | 42.378 | 0.848 |
| code_c15_7 | 0.050 | adjacent | 10.940 | 22.861 | 0.924 |
| code_c15_7 | 0.050 | frozen | 10.735 | 22.890 | 0.935 |
| code_c15_7 | 0.050 | oracle | 9.882 | 21.043 | 0.933 |
| code_c15_7 | 0.050 | random | 10.858 | 21.876 | 0.937 |
| code_c15_7 | 0.100 | adjacent | 8.301 | 18.107 | 0.948 |
| code_c15_7 | 0.100 | frozen | 6.260 | 13.864 | 0.970 |
| code_c15_7 | 0.100 | oracle | 6.660 | 15.087 | 0.980 |
| code_c15_7 | 0.100 | random | 7.799 | 16.713 | 0.970 |
| complex_q15_7 | 0.010 | adjacent | 8.982 | 28.852 | 0.979 |
| complex_q15_7 | 0.010 | frozen | 8.691 | 29.064 | 0.979 |
| complex_q15_7 | 0.010 | oracle | 8.835 | 30.296 | 0.979 |
| complex_q15_7 | 0.010 | random | 9.009 | 27.851 | 0.979 |
| complex_q15_7 | 0.050 | adjacent | 5.457 | 20.500 | 0.997 |
| complex_q15_7 | 0.050 | frozen | 5.239 | 20.500 | 0.994 |
| complex_q15_7 | 0.050 | oracle | 5.283 | 22.000 | 0.996 |
| complex_q15_7 | 0.050 | random | 6.643 | 22.025 | 0.994 |
| complex_q15_7 | 0.100 | adjacent | 5.457 | 20.500 | 0.998 |
| complex_q15_7 | 0.100 | frozen | 5.239 | 20.500 | 0.997 |
| complex_q15_7 | 0.100 | oracle | 5.283 | 22.000 | 0.999 |
| complex_q15_7 | 0.100 | random | 6.643 | 22.025 | 0.997 |
| hotpot_granite | 0.010 | adjacent | 16.244 | 31.223 | 0.918 |
| hotpot_granite | 0.010 | frozen | 17.024 | 31.875 | 0.922 |
| hotpot_granite | 0.010 | oracle | 15.570 | 32.629 | 0.916 |
| hotpot_granite | 0.010 | random | 17.661 | 35.925 | 0.923 |
| hotpot_granite | 0.050 | adjacent | 6.853 | 15.298 | 0.957 |
| hotpot_granite | 0.050 | frozen | 7.045 | 16.154 | 0.960 |
| hotpot_granite | 0.050 | oracle | 7.045 | 16.118 | 0.955 |
| hotpot_granite | 0.050 | random | 8.223 | 17.191 | 0.952 |
| hotpot_granite | 0.100 | adjacent | 5.154 | 10.958 | 0.974 |
| hotpot_granite | 0.100 | frozen | 5.602 | 11.485 | 0.971 |
| hotpot_granite | 0.100 | oracle | 5.707 | 12.441 | 0.970 |
| hotpot_granite | 0.100 | random | 6.246 | 12.283 | 0.965 |
| hotpot_iso_granite | 0.010 | adjacent | 18.575 | 34.857 | 0.914 |
| hotpot_iso_granite | 0.010 | frozen | 19.163 | 36.636 | 0.906 |
| hotpot_iso_granite | 0.010 | oracle | 17.925 | 33.995 | 0.914 |
| hotpot_iso_granite | 0.010 | random | 17.158 | 33.818 | 0.911 |
| hotpot_iso_granite | 0.050 | adjacent | 7.872 | 17.162 | 0.956 |
| hotpot_iso_granite | 0.050 | frozen | 8.016 | 17.911 | 0.943 |
| hotpot_iso_granite | 0.050 | oracle | 8.993 | 19.725 | 0.943 |
| hotpot_iso_granite | 0.050 | random | 8.205 | 17.586 | 0.955 |
| hotpot_iso_granite | 0.100 | adjacent | 4.791 | 10.789 | 0.964 |
| hotpot_iso_granite | 0.100 | frozen | 5.479 | 11.941 | 0.958 |
| hotpot_iso_granite | 0.100 | oracle | 5.822 | 12.130 | 0.958 |
| hotpot_iso_granite | 0.100 | random | 5.738 | 11.467 | 0.966 |
| hotpot_iso_q15_7 | 0.010 | adjacent | 18.368 | 40.064 | 0.788 |
| hotpot_iso_q15_7 | 0.010 | frozen | 19.333 | 44.339 | 0.787 |
| hotpot_iso_q15_7 | 0.010 | oracle | 19.609 | 41.500 | 0.793 |
| hotpot_iso_q15_7 | 0.010 | random | 20.305 | 44.487 | 0.780 |
| hotpot_iso_q15_7 | 0.050 | adjacent | 9.242 | 21.150 | 0.911 |
| hotpot_iso_q15_7 | 0.050 | frozen | 10.036 | 26.373 | 0.855 |
| hotpot_iso_q15_7 | 0.050 | oracle | 8.908 | 20.657 | 0.908 |
| hotpot_iso_q15_7 | 0.050 | random | 9.236 | 21.459 | 0.856 |
| hotpot_iso_q15_7 | 0.100 | adjacent | 6.478 | 14.934 | 0.916 |
| hotpot_iso_q15_7 | 0.100 | frozen | 7.711 | 19.673 | 0.859 |
| hotpot_iso_q15_7 | 0.100 | oracle | 6.193 | 14.557 | 0.916 |
| hotpot_iso_q15_7 | 0.100 | random | 6.749 | 16.488 | 0.884 |
| hotpot_phi | 0.010 | adjacent | 16.401 | 35.096 | 0.941 |
| hotpot_phi | 0.010 | frozen | 17.546 | 35.309 | 0.940 |
| hotpot_phi | 0.010 | oracle | 17.702 | 36.438 | 0.942 |
| hotpot_phi | 0.010 | random | 18.067 | 36.123 | 0.943 |
| hotpot_phi | 0.050 | adjacent | 10.560 | 22.277 | 0.965 |
| hotpot_phi | 0.050 | frozen | 9.640 | 20.300 | 0.968 |
| hotpot_phi | 0.050 | oracle | 10.148 | 21.889 | 0.965 |
| hotpot_phi | 0.050 | random | 10.967 | 22.954 | 0.968 |
| hotpot_phi | 0.100 | adjacent | 5.748 | 12.571 | 0.983 |
| hotpot_phi | 0.100 | frozen | 5.163 | 12.005 | 0.984 |
| hotpot_phi | 0.100 | oracle | 5.724 | 13.609 | 0.982 |
| hotpot_phi | 0.100 | random | 6.844 | 14.531 | 0.980 |
| hotpot_q15_7 | 0.010 | adjacent | 18.400 | 36.745 | 0.888 |
| hotpot_q15_7 | 0.010 | frozen | 15.846 | 33.804 | 0.878 |
| hotpot_q15_7 | 0.010 | oracle | 17.407 | 34.677 | 0.883 |
| hotpot_q15_7 | 0.010 | random | 18.352 | 35.312 | 0.892 |
| hotpot_q15_7 | 0.050 | adjacent | 10.649 | 22.275 | 0.964 |
| hotpot_q15_7 | 0.050 | frozen | 8.679 | 18.246 | 0.958 |
| hotpot_q15_7 | 0.050 | oracle | 9.731 | 22.829 | 0.944 |
| hotpot_q15_7 | 0.050 | random | 10.052 | 21.641 | 0.944 |
| hotpot_q15_7 | 0.100 | adjacent | 7.548 | 15.630 | 0.978 |
| hotpot_q15_7 | 0.100 | frozen | 6.362 | 13.559 | 0.970 |
| hotpot_q15_7 | 0.100 | oracle | 6.183 | 15.553 | 0.973 |
| hotpot_q15_7 | 0.100 | random | 7.357 | 16.453 | 0.957 |
| hotpot_q7_32 | 0.010 | adjacent | 19.326 | 34.820 | 0.966 |
| hotpot_q7_32 | 0.010 | frozen | 18.952 | 34.093 | 0.967 |
| hotpot_q7_32 | 0.010 | oracle | 18.973 | 33.541 | 0.963 |
| hotpot_q7_32 | 0.010 | random | 19.540 | 34.545 | 0.963 |
| hotpot_q7_32 | 0.050 | adjacent | 8.304 | 16.246 | 0.988 |
| hotpot_q7_32 | 0.050 | frozen | 7.733 | 16.409 | 0.989 |
| hotpot_q7_32 | 0.050 | oracle | 8.071 | 16.202 | 0.986 |
| hotpot_q7_32 | 0.050 | random | 9.150 | 18.688 | 0.989 |
| hotpot_q7_32 | 0.100 | adjacent | 6.581 | 12.940 | 0.993 |
| hotpot_q7_32 | 0.100 | frozen | 6.280 | 12.615 | 0.994 |
| hotpot_q7_32 | 0.100 | oracle | 6.571 | 13.467 | 0.991 |
| hotpot_q7_32 | 0.100 | random | 7.178 | 15.231 | 0.993 |
| math500_q15_7 | 0.010 | adjacent | 17.642 | 39.572 | 0.838 |
| math500_q15_7 | 0.010 | frozen | 17.698 | 42.372 | 0.866 |
| math500_q15_7 | 0.010 | oracle | 17.906 | 40.039 | 0.867 |
| math500_q15_7 | 0.010 | random | 16.847 | 39.972 | 0.845 |
| math500_q15_7 | 0.050 | adjacent | 8.358 | 20.096 | 0.966 |
| math500_q15_7 | 0.050 | frozen | 8.217 | 18.983 | 0.968 |
| math500_q15_7 | 0.050 | oracle | 8.394 | 20.033 | 0.969 |
| math500_q15_7 | 0.050 | random | 9.045 | 23.700 | 0.965 |
| math500_q15_7 | 0.100 | adjacent | 5.825 | 15.350 | 0.975 |
| math500_q15_7 | 0.100 | frozen | 5.303 | 12.902 | 0.974 |
| math500_q15_7 | 0.100 | oracle | 5.231 | 13.506 | 0.974 |
| math500_q15_7 | 0.100 | random | 7.375 | 20.602 | 0.967 |
| math500_q7_32 | 0.010 | adjacent | 17.083 | 34.989 | 0.941 |
| math500_q7_32 | 0.010 | frozen | 17.658 | 37.389 | 0.939 |
| math500_q7_32 | 0.010 | oracle | 16.697 | 35.556 | 0.941 |
| math500_q7_32 | 0.010 | random | 17.574 | 35.317 | 0.940 |
| math500_q7_32 | 0.050 | adjacent | 6.222 | 15.088 | 0.959 |
| math500_q7_32 | 0.050 | frozen | 6.595 | 16.946 | 0.955 |
| math500_q7_32 | 0.050 | oracle | 6.444 | 17.787 | 0.960 |
| math500_q7_32 | 0.050 | random | 6.985 | 16.867 | 0.953 |
| math500_q7_32 | 0.100 | adjacent | 4.818 | 11.840 | 0.963 |
| math500_q7_32 | 0.100 | frozen | 4.847 | 13.508 | 0.964 |
| math500_q7_32 | 0.100 | oracle | 4.965 | 14.373 | 0.967 |
| math500_q7_32 | 0.100 | random | 4.990 | 11.917 | 0.965 |
| math_granite | 0.010 | adjacent | 15.357 | 36.142 | 0.904 |
| math_granite | 0.010 | frozen | 15.705 | 41.754 | 0.906 |
| math_granite | 0.010 | oracle | 15.816 | 38.942 | 0.916 |
| math_granite | 0.010 | random | 14.534 | 35.546 | 0.904 |
| math_granite | 0.050 | adjacent | 8.433 | 20.278 | 0.960 |
| math_granite | 0.050 | frozen | 7.792 | 19.100 | 0.962 |
| math_granite | 0.050 | oracle | 7.987 | 20.047 | 0.965 |
| math_granite | 0.050 | random | 8.786 | 20.697 | 0.958 |
| math_granite | 0.100 | adjacent | 7.880 | 19.727 | 0.961 |
| math_granite | 0.100 | frozen | 5.279 | 13.950 | 0.969 |
| math_granite | 0.100 | oracle | 5.747 | 15.361 | 0.968 |
| math_granite | 0.100 | random | 7.570 | 19.508 | 0.960 |
| math_phi | 0.010 | adjacent | 8.352 | 24.521 | 0.962 |
| math_phi | 0.010 | frozen | 11.490 | 30.058 | 0.964 |
| math_phi | 0.010 | oracle | 9.072 | 26.058 | 0.962 |
| math_phi | 0.010 | random | 8.879 | 23.921 | 0.964 |
| math_phi | 0.050 | adjacent | 5.448 | 15.816 | 0.994 |
| math_phi | 0.050 | frozen | 6.063 | 17.544 | 0.994 |
| math_phi | 0.050 | oracle | 5.865 | 17.681 | 0.993 |
| math_phi | 0.050 | random | 5.596 | 15.750 | 0.994 |
| math_phi | 0.100 | adjacent | 4.075 | 12.350 | 0.994 |
| math_phi | 0.100 | frozen | 4.299 | 12.206 | 0.994 |
| math_phi | 0.100 | oracle | 4.221 | 11.941 | 0.994 |
| math_phi | 0.100 | random | 4.229 | 12.558 | 0.994 |
| math_q15_7 | 0.010 | adjacent | 17.963 | 43.621 | 0.871 |
| math_q15_7 | 0.010 | frozen | 18.845 | 46.083 | 0.877 |
| math_q15_7 | 0.010 | oracle | 16.308 | 39.992 | 0.875 |
| math_q15_7 | 0.010 | random | 17.525 | 42.487 | 0.886 |
| math_q15_7 | 0.050 | adjacent | 8.908 | 20.456 | 0.979 |
| math_q15_7 | 0.050 | frozen | 8.577 | 21.531 | 0.980 |
| math_q15_7 | 0.050 | oracle | 7.827 | 19.291 | 0.977 |
| math_q15_7 | 0.050 | random | 8.524 | 21.328 | 0.980 |
| math_q15_7 | 0.100 | adjacent | 5.167 | 12.884 | 0.983 |
| math_q15_7 | 0.100 | frozen | 4.825 | 12.380 | 0.988 |
| math_q15_7 | 0.100 | oracle | 4.397 | 11.417 | 0.984 |
| math_q15_7 | 0.100 | random | 6.178 | 16.986 | 0.985 |
| math_q3_14 | 0.010 | adjacent | 12.544 | 28.721 | 0.941 |
| math_q3_14 | 0.010 | frozen | 13.598 | 30.617 | 0.940 |
| math_q3_14 | 0.010 | oracle | 11.709 | 27.558 | 0.932 |
| math_q3_14 | 0.010 | random | 12.684 | 29.462 | 0.931 |
| math_q3_14 | 0.050 | adjacent | 5.634 | 13.856 | 0.986 |
| math_q3_14 | 0.050 | frozen | 6.819 | 15.869 | 0.986 |
| math_q3_14 | 0.050 | oracle | 6.057 | 14.956 | 0.985 |
| math_q3_14 | 0.050 | random | 6.079 | 14.797 | 0.985 |
| math_q3_14 | 0.100 | adjacent | 3.730 | 9.206 | 0.987 |
| math_q3_14 | 0.100 | frozen | 4.309 | 10.581 | 0.989 |
| math_q3_14 | 0.100 | oracle | 3.877 | 9.856 | 0.986 |
| math_q3_14 | 0.100 | random | 4.033 | 9.927 | 0.987 |
| math_q7_32 | 0.010 | adjacent | 9.142 | 21.754 | 0.944 |
| math_q7_32 | 0.010 | frozen | 10.391 | 26.258 | 0.935 |
| math_q7_32 | 0.010 | oracle | 8.452 | 20.750 | 0.944 |
| math_q7_32 | 0.010 | random | 9.150 | 21.546 | 0.933 |
| math_q7_32 | 0.050 | adjacent | 5.411 | 12.672 | 0.994 |
| math_q7_32 | 0.050 | frozen | 6.061 | 14.213 | 0.991 |
| math_q7_32 | 0.050 | oracle | 5.416 | 12.750 | 0.996 |
| math_q7_32 | 0.050 | random | 5.708 | 13.822 | 0.993 |
| math_q7_32 | 0.100 | adjacent | 3.708 | 9.095 | 0.996 |
| math_q7_32 | 0.100 | frozen | 3.817 | 8.655 | 0.994 |
| math_q7_32 | 0.100 | oracle | 3.665 | 8.725 | 0.997 |
| math_q7_32 | 0.100 | random | 3.688 | 9.252 | 0.994 |
| math_tiers | 0.010 | adjacent | 10.699 | 30.628 | 0.950 |
| math_tiers | 0.010 | frozen | 10.470 | 31.347 | 0.958 |
| math_tiers | 0.010 | oracle | 10.665 | 31.681 | 0.922 |
| math_tiers | 0.010 | random | 10.820 | 31.294 | 0.935 |
| math_tiers | 0.050 | adjacent | 8.263 | 22.500 | 0.982 |
| math_tiers | 0.050 | frozen | 7.446 | 20.000 | 0.985 |
| math_tiers | 0.050 | oracle | 6.900 | 18.500 | 0.988 |
| math_tiers | 0.050 | random | 9.099 | 23.000 | 0.982 |
| math_tiers | 0.100 | adjacent | 8.263 | 22.500 | 0.985 |
| math_tiers | 0.100 | frozen | 7.446 | 20.000 | 0.986 |
| math_tiers | 0.100 | oracle | 6.900 | 18.500 | 0.991 |
| math_tiers | 0.100 | random | 9.099 | 23.000 | 0.989 |
| x3_cross_family | 0.010 | adjacent | 8.566 | 26.425 | 0.966 |
| x3_cross_family | 0.010 | frozen | 8.728 | 26.683 | 0.971 |
| x3_cross_family | 0.010 | oracle | 8.248 | 28.339 | 0.970 |
| x3_cross_family | 0.010 | random | 8.430 | 26.858 | 0.969 |
| x3_cross_family | 0.050 | adjacent | 2.924 | 10.500 | 0.999 |
| x3_cross_family | 0.050 | frozen | 2.899 | 10.500 | 0.998 |
| x3_cross_family | 0.050 | oracle | 3.389 | 16.500 | 0.998 |
| x3_cross_family | 0.050 | random | 3.562 | 11.025 | 0.997 |
| x3_cross_family | 0.100 | adjacent | 2.924 | 10.500 | 0.999 |
| x3_cross_family | 0.100 | frozen | 2.899 | 10.500 | 0.999 |
| x3_cross_family | 0.100 | oracle | 3.389 | 16.500 | 0.999 |
| x3_cross_family | 0.100 | random | 3.562 | 11.025 | 0.999 |

Source: `results/v2/liu/E5/by_setting.csv`

## Caveats

- `oracle` chooses pairs from the exhaustive table; it is a reference, not a method.
- Every rule measures at most 3 pairs under the same budget. On three-tier spaces the frozen rule can measure fewer.

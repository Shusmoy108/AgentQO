# Before the tag prereg-liu-L5-v1

Written 2026-12-29 (Chicago). No hypervolume of any comparator has been computed for this test.

- **Evaluation only.** AQ-L's returned pairs are round 1's (`results/v2/liu/E2/runs.csv`). The 9 DEP2 comparators use their logged DEP2 evaluations.
- **Logging-only reruns.** EGE-SR 3 obj., EGE-SH 3 obj. and CoPSI have no logged evaluations, so there is no accuracy estimate to place them with. Their 360 registered jobs (3 methods, 6 settings, 20 seeds) are rerun with logging after the tag. A job counts only if its output is byte-identical to the registered one. Checked before the tag on seed 0 of hotpot_iso_q15_7: 3 of 3 identical, logs valid. The frozen adapter and the third-party code are not edited.
- **Unit tests** (`tests/test_liu3.py`, toy tables): 4 of 4 pass. They cover the estimate from the first n evaluations, joint selection against a by-hand check, the verdict rule, and the refusal without the tag.
- **Built-in check.** Frozen AgentQO goes through the same code and must reproduce L3's difference and interval at both budgets to 1e-12, or the script stops.
- **Choices the text leaves open:** fairness log 229, with whom each favors.
- **Estimated node time:** under 0.2 hours, about 2 CPU hours.

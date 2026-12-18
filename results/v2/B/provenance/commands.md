# Provenance rerun commands (fairness log 156), fixed before any of them runs

Each group: a detached git worktree third_party/.work/prov/<group> at the commit, unedited; `{py}` = the node's
third_party/.venvs/main/bin/python; environment scripts/baselines/node_env.sh (offline, single-threaded),
PYTHONPATH = the worktree, RLIMIT_CPU 3,600 s per command. Upstream groups' node outputs are copied in first.

| group | commit | upstream | commands |
|---|---|---|---|
| latsim_frozen | 04c5bbde1 | - | `{py} -m agentqo.latsim.fit --results results/v2 --out results/latsim/params.json`<br>`{py} -m agentqo.latsim.predict --params results/latsim/params.json --out results/latsim/predictions.csv` |
| latsim_rev1 | 2009dcd16 | - | `{py} -m agentqo.latsim.fit --results results/v2 --out results/latsim/rev1/params.json`<br>`{py} -m agentqo.latsim.predict --params results/latsim/rev1/params.json --out results/latsim/rev1/predictions.csv` |
| latsim_rev2 | b3d0bdd6 | latsim_rev1 | `{py} -m agentqo.latsim.rev2 --out results/latsim/rev2/params.json`<br>`{py} -m agentqo.latsim.predict --params results/latsim/rev2/params.json --out results/latsim/rev2/predictions.csv` |
| latsim_h3cfair | 30f7cf66c | latsim_frozen | `{py} -m agentqo.latsim.h3cfair --out results/latsim/h3cfair/predictions.csv` |
| latsim_matched | e29300fe5 | latsim_frozen, latsim_rev1 | `{py} -m agentqo.latsim.matched --tag latsim-frozen-20261117T133315Z --params results/latsim/params.json --label frozen_matched_k1 --runs 'results/v2/X1b/math_q15_7/*_k1/run_*.csv'`<br>`{py} -m agentqo.latsim.matched --tag latsim-rev1-20261117T134155Z --params results/latsim/rev1/params.json --label rev1_matched_k1 --runs 'results/v2/X1b/math_q15_7/*_k1/run_*.csv'` |
| latsim_report | e109153c6 | latsim_frozen, latsim_rev1, latsim_rev2, latsim_h3cfair, latsim_matched | `{py} -m agentqo.latsim.report`<br>`{py} -m agentqo.latsim.compare --name X1 --measured 'results/v2/X1/*/*/placement_summary.csv,results/v2/X1_vm*/*/*/placement_summary.csv'`<br>`{py} -m agentqo.latsim.compare --name X1b --measured 'results/v2/X1b*/*/*/placement_summary.csv' --exclude-k 1` |
| h4grid_fits | 5bfd9fe02 | - | `{py} scripts/h4_fit.py fit --grid results/v2/P5/h4grid/q15_7/grid --out results/v2/P5/h4grid/q15_7/fit > results/v2/P5/h4grid/q15_7/fit/fit_stdout.txt && {py} scripts/h4_fit.py fit-mps --grid results/v2/P5/h4grid/q15_7/grid --p2 results/v2/P5/h4grid/q15_7/p2 --out results/v2/P5/h4grid/q15_7/fit/mps_fit.json > results/v2/P5/h4grid/q15_7/fit/fit_mps_stdout.txt`<br>`{py} scripts/h4_fit.py fit --grid results/v2/P5/h4grid/q3_14/grid --out results/v2/P5/h4grid/q3_14/fit > results/v2/P5/h4grid/q3_14/fit/fit_stdout.txt && {py} scripts/h4_fit.py fit-mps --grid results/v2/P5/h4grid/q3_14/grid --p2 results/v2/P5/h4grid/q3_14/p2 --out results/v2/P5/h4grid/q3_14/fit/mps_fit.json > results/v2/P5/h4grid/q3_14/fit/fit_mps_stdout.txt`<br>`{py} scripts/h4_fit.py fit --grid results/v2/P5/h4grid/g2_8/grid --out results/v2/P5/h4grid/g2_8/fit > results/v2/P5/h4grid/g2_8/fit/fit_stdout.txt && {py} scripts/h4_fit.py fit-mps --grid results/v2/P5/h4grid/g2_8/grid --p2 results/v2/P5/h4grid/g2_8/p2 --out results/v2/P5/h4grid/g2_8/fit/mps_fit.json > results/v2/P5/h4grid/g2_8/fit/fit_mps_stdout.txt` |
| x1c_phi_fit | c444e4f38 | - | `{py} scripts/h4_fit.py fit --grid results/v2/X1c/phi/grid --out results/v2/X1c/phi/fit > results/v2/X1c/phi/fit/fit_stdout.txt && {py} scripts/h4_fit.py fit-mps --grid results/v2/X1c/phi/grid --p2 results/v2/X1c/phi/p2 --out results/v2/X1c/phi/fit/mps_fit.json > results/v2/X1c/phi/fit/fit_mps_stdout.txt` |
| p6 | bfb01b10e | - | `V2_BACKEND=fake V2_PUSH=0 PYTHON={py} scripts/v2/run_phase.sh P6` |
| x11 | 8dfe3ee6e | - | `HOME=$PWD/.provhome {py} tools_lease/x11_h_analysis.py results/v2/X11` |
| placement | b5da45d94 | - | `{py} scripts/baselines/resummarize.py`<br>`{py} scripts/v2/summarize_phase.py report results/v2/P5` |
| search_run | fcd294d8a | - | `{py} scripts/search/run_search.py --seeds 30 --workers 8` |
| search_s5 | b0d6015bd | search_run | `{py} scripts/search/s5_rescore.py` |
| search_exploratory | fb91773d5 | search_run, search_s5 | `{py} scripts/search/exploratory.py --seeds 30 --workers 8` |
| search_s5b | 4dafa882e | search_run, search_s5, search_exploratory | `{py} scripts/search/s5b.py` |
| search_s5c | 1dd2659f5 | search_run, search_s5, search_exploratory, search_s5b | `{py} scripts/search/s5c.py`<br>`{py} scripts/search/summarize.py` |

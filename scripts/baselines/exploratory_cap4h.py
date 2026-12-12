"""EXPLORATORY (fairness log 101, 103): "exploratory: extended cap, favors the baseline". cc_gittins_3d on the 3 large
settings with a 4-hour CPU cap, everything else as the registered run (same runner, adapter, single thread, default
priority, --secondary trace), 1 job at a time. Own tree only; the registered 1-hour results stay primary.

    python scripts/baselines/exploratory_cap4h.py --seeds 2      # seeds 0-1 (6 jobs); --seeds 1 = seed 0 only (3 jobs)
    python scripts/baselines/exploratory_cap4h.py --seeds 2 --list
Peak memory per job: the governor's 30-s RSS samples (third_party/.work/governor.log); a job above 85% of RAM is killed by
the governor and reported as "exploratory: did not finish (memory)" with its peak.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_baselines as rb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seeds", type=int, required=True, choices=[1, 2])
ap.add_argument("--list", action="store_true")
a = ap.parse_args()
X = rb.ROOT / "results/v2/B/exploratory_cap4h"
rb.CAP_S, rb.CAP_TAG = 4 * 3600, "cpu14400"
rb.WALL_BACKSTOP_S = 8 * rb.CAP_S
rb.PARTS, rb.SEC = rb.WORK / "exploratory_cap4h/raw_parts", rb.WORK / "exploratory_cap4h/raw_parts_secondary"
rb.RAW, rb.SEC_LOG, rb.ALONE_F = X, X / "_jobs_secondary.csv", X / "no_queue.txt"
X.mkdir(parents=True, exist_ok=True)
rb.ALONE_F.write_text("# exploratory: no pair excluded\n")
argv = ["--secondary", "--families", "agentopt", "--only", "agentopt:cc_gittins_3d",
        "--settings", "math_tiers", "x3_cross_family", "complex_q15_7", "--seeds", str(a.seeds), "--jobs", "1"]
if a.list:
    print(*[j[:4] for j in rb.jobs(["agentopt"], a.seeds, ["math_tiers", "x3_cross_family", "complex_q15_7"])
            if j[1] == "cc_gittins_3d"], sep="\n")
else:
    sys.argv = ["run_baselines.py", *argv]
    rb.main()

"""Alone confirmation of a borderline capped pair (fairness log 143): seed 0 of one (method, setting), 4-hour CPU cap,
everything else as the registered run (same runner, adapter, single thread). Own tree only; evidence, never results.

    python scripts/baselines/confirm_alone.py agentopt:ege_sr_3d complex_q15_7
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_baselines as rb  # noqa: E402

fm, setting = sys.argv[1], sys.argv[2]
X = rb.ROOT / "results/v2/B/confirm_alone"
rb.CAP_S, rb.CAP_TAG = 4 * 3600, "cpu14400"
rb.WALL_BACKSTOP_S = 8 * rb.CAP_S
rb.PARTS, rb.SEC = rb.WORK / "confirm_alone/raw_parts", rb.WORK / "confirm_alone/raw_parts_secondary"
rb.RAW, rb.SEC_LOG, rb.ALONE_F = X, X / "_jobs_secondary.csv", X / "no_queue.txt"
X.mkdir(parents=True, exist_ok=True)
rb.ALONE_F.write_text("# confirmation: no pair excluded\n")
sys.argv = ["run_baselines.py", "--families", fm.split(":")[0], "--only", fm, "--settings", setting, "--seeds", "1",
            "--jobs", "1"]
rb.main()

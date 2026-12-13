"""Position-by-position comparison of a SCOPEOptimizer reproduction run with the authors' published scope++ trajectory.

The pinned run.py builds "SCOPEOptimizer" in mode scope++ (batch_experiments.py:199, 222-223), so the published file to
compare is SCOPEOptimizer++_text-to-sql_<seed>.json. Read-only.

    python3 scripts/baselines/scope_compare.py 42 [RECS_DIR] [OPTIMIZER]   # RECS_DIR: where the run's recommendations JSON is
                                                               # (default third_party/.repro; the node's: .repro_node/scope/.repro)
"""
import json
import sys
from pathlib import Path

T = Path(__file__).resolve().parents[2] / "third_party"
seed = int(sys.argv[1])
opt = sys.argv[3] if len(sys.argv) > 3 else "SCOPEOptimizer"   # ConfigOptimizer etc.: no "++" mode, published file as named
got = json.loads(((Path(sys.argv[2]) if len(sys.argv) > 2 else T / ".repro") / f"{opt}_text-to-sql_{seed}.recommendations.json").read_text())["recommendations"]
pub_name = "SCOPEOptimizer++" if opt == "SCOPEOptimizer" else opt
pub = json.loads((T / f"SCOPE_osf/x/workspace/{pub_name}_text-to-sql_{seed}.json").read_text())["recommendations"]
pairs = list(zip(got, pub))
same = sum(a == b for a, b in pairs)
same_cfg = sum(a["config"] == b["config"] for a, b in pairs)
first = next((i for i, (a, b) in enumerate(pairs) if a != b), None)
print(json.dumps({"optimizer": opt, "seed": seed, "recs_got": len(got), "recs_published": len(pub), "identical_timestep_and_config": same,
                  "identical_config": same_cfg, "first_difference": first,
                  "match": same == len(got) == len(pub)}))
if first is not None:
    print("got      ", pairs[first][0]); print("published", pairs[first][1])

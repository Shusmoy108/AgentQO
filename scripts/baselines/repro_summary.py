"""Numbers for reproduction_checks.md from the logs of reproduction_checks.sh."""
import glob
import json
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[2] / "third_party" / ".repro"
# arXiv 2610.26676, sec. 5.2 / Table 3: CC-Gittins Pareto precision / recall at 10% and 30% of exhaustive cost
PAPER = {("stackoverflow", 0.1): (0.97, 0.98), ("stackoverflow", 0.3): (1.00, 1.00),
         ("hotpotqa", 0.1): (0.97, 0.58), ("hotpotqa", 0.3): (0.99, 0.74)}
TOL = 0.01                                   # the paper reports two decimals


def ccg(root: Path) -> list:
    out = []
    for (b, f), want in PAPER.items():
        got = [(t["pareto_precision"], t["pareto_recall"])
               for p in glob.glob(str(root / "*" / "exact_axes" / b / "result.json"))
               for t in json.load(open(p))["plotting"]["targets"] if t["target_cost_fraction"] == f and t.get("available", True)]
        m = np.mean(got, axis=0)
        out.append({"benchmark": b, "cost": f, "runs": len(got), "precision": round(float(m[0]), 4), "recall": round(float(m[1]), 4),
                    "paper": want, "pass": bool(np.all(np.abs(m - want) <= TOL + 1e-9))})
    return out


def result_line(path: Path) -> dict:
    for line in Path(path).read_text().splitlines():
        if line.startswith("RESULT {"):
            return json.loads(line[len("RESULT "):])
    return {"status": "no RESULT line (not finished)"}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else R
    print(json.dumps({"cc_gittins": ccg(root / "ccg" / "g0"),
                      "scope": {o: result_line(root / f"scope_{o}.42.txt") for o in ("RandomSearcher", "SCOPEOptimizer")}}, indent=1))

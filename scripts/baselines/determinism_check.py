"""Same-machine determinism check on the node (PI decision C, fairness log 95). For the 5 methods run only on the node
(qnehvi, qnehvi_3d, cost_aware_qnehvi, scope ConfigOptimizer, SCOPEOptimizer), the 3 jobs each already fixed in
results/v2/B/equivalence/sample.csv (drawn before any node run) are run twice more on the node, into rep1/ and rep2/.
Compared with each other and with the node's equivalence run (equivalence/node/), using the equivalence rule
(byte-identical, or same rows and numbers within 1e-9). Reported, never used to pick or drop a result.

    python scripts/baselines/determinism_check.py run rep1 --jobs 15   # node
    python scripts/baselines/determinism_check.py run rep2 --jobs 15   # node, after rep1
    python scripts/baselines/determinism_check.py compare               # writes equivalence/determinism.csv and .md
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import equivalence_check as E  # noqa: E402

M = {("agentopt", "qnehvi"), ("agentopt", "qnehvi_3d"), ("agentopt", "cost_aware_qnehvi"),
     ("scope", "ConfigOptimizer"), ("scope", "SCOPEOptimizer")}
JOBS = [j for j in E.sample() if j["kind"] == "batch" and (j["family"], j["method"]) in M]


def rows_differing(a: Path, b: Path) -> int:
    ra, rb = list(csv.reader(a.open())), list(csv.reader(b.open()))
    return sum(x != y for x, y in zip(ra, rb)) + abs(len(ra) - len(rb))


def compare():
    runs = {"eq": E.NODE, "rep1": E.EQ / "rep1", "rep2": E.EQ / "rep2"}
    out = []
    for j in JOBS:
        f = Path(j["family"], j["method"], j["setting"], j["key"] + ".csv")
        for x, y in (("eq", "rep1"), ("eq", "rep2"), ("rep1", "rep2")):
            a, b = runs[x] / "raw_parts" / f, runs[y] / "raw_parts" / f
            v, d = E.same(a, b)
            n = rows_differing(a, b) if v == "MISMATCH" else 0
            out.append([j["family"], j["method"], j["setting"], j["key"], f"{x} vs {y}", v, n, d])
    with (E.EQ / "determinism.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "method", "setting", "key", "runs", "verdict", "rows_differing", "detail"])
        w.writerows(out)
    lines = ["| method | comparisons | identical | within 1e-9 | mismatch | rows differing | missing |", "|---|---|---|---|---|---|---|"]
    for fam, m in sorted(M):
        r = [o for o in out if o[1] == m]
        vs = [o[5] for o in r]
        lines.append(f"| {m} | {len(vs)} | {vs.count('identical')} | {vs.count('within 1e-9')} | {vs.count('MISMATCH')} | "
                     f"{sum(o[6] for o in r)} | {vs.count('missing')} |")
    (E.EQ / "determinism.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["run", "compare"])
    ap.add_argument("rep", nargs="?", choices=["rep1", "rep2"])
    ap.add_argument("--jobs", type=int, default=15)
    a = ap.parse_args()
    if a.step == "compare":
        compare()
    else:
        E.NODE = E.EQ / a.rep
        E.sample = lambda: JOBS
        E.run(a.jobs)

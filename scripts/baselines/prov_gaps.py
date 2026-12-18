"""Which paper-result files on this branch were never produced by a node rerun (fairness log 165).
For every tracked file under the result trees: 'node identical' if some provenance group (or phase e) rewrote that path
on the node with the same bytes, 'node changed' if a node rerun rewrote it with other bytes, else 'GAP' (Mac or lease
VM computation not yet reproduced, or data / hand-written text). Writes results/v2/B/provenance/gaps.csv."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import prov  # noqa: E402

TREES = ["results/latsim", "results/search", "results/v2/P6", "results/v2/X11", "results/v2/P5/h4grid", "results/v2/X1c/phi/fit", "results/v2/P6_X"]
SUMMARY = ("placement_summary.csv", "placement_calls.csv")   # recomputed by group placement for every results/v2 folder


def sha(b):
    return hashlib.sha1(b).hexdigest()


node = {}   # path -> set of content hashes the node produced there
for g in prov.G:
    w, log = prov.WT / g, prov.OUT / g / "run.log"
    if not log.exists():
        continue
    born = int(subprocess.run(["stat", "-c", "%W", str(log)], capture_output=True, text=True).stdout)
    for p in subprocess.run(["git", "ls-files", "-mo", "--exclude-standard", "results"], cwd=w, capture_output=True,
                            text=True).stdout.split() + subprocess.run(["git", "ls-files", "results"], cwd=w,
                                                                       capture_output=True, text=True).stdout.split():
        f = w / p
        if f.is_file() and f.stat().st_mtime >= born:
            node.setdefault(p, set()).add(sha(f.read_bytes()))
pe = int(subprocess.run(["stat", "-c", "%W", str(prov.ROOT / "third_party/.work/phase_e.log")], capture_output=True,
                        text=True).stdout)   # phase (e) wrote its node outputs into this checkout (fairness log 152)
rows = []
files = subprocess.run(["git", "ls-files", *TREES], cwd=prov.ROOT, capture_output=True, text=True).stdout.split()
files += [p for p in subprocess.run(["git", "ls-files", "results/v2"], cwd=prov.ROOT, capture_output=True,
                                    text=True).stdout.split() if p.endswith(SUMMARY)]
for p in sorted(set(files)):
    h = sha(subprocess.run(["git", "show", f"HEAD:{p}"], cwd=prov.ROOT, capture_output=True).stdout)
    f = prov.ROOT / p
    if f.is_file() and f.stat().st_mtime >= pe:
        node.setdefault(p, set()).add(sha(f.read_bytes()))
    v = "node identical" if h in node.get(p, ()) else "node changed" if p in node else "GAP"
    rows.append([p, v])
with (prov.OUT / "gaps.csv").open("w", newline="") as fh:
    csv.writer(fh).writerows([["file", "verdict"]] + rows)
for v in ("node identical", "node changed", "GAP"):
    print(v, sum(r[1] == v for r in rows))

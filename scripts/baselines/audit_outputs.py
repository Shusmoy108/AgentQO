"""Audit of output files against their job logs (fairness log 108). Read-only unless --apply.

    python scripts/baselines/audit_outputs.py            # report
    python scripts/baselines/audit_outputs.py --apply    # move every file that does not count to quarantine (requeued)
A PRIMARY file counts only if the last _jobs.csv row for its key is "ok"; a SECONDARY file only if the last
_jobs_secondary.csv row is "ok", "time cap" or "exit -24" (SIGXCPU, entry 102).
"""
import csv
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W, RAW = ROOT / "third_party/.work", ROOT / "results/v2/B/raw"


def last(f):
    d = {}
    if f.exists():
        for r in csv.DictReader(f.open()):
            d[(r["family"], r["method"], r["setting"], r["job"])] = r["status"]
    return d


trees = [(W / "raw_parts", last(RAW / "_jobs.csv"), {"ok"}),
         (W / "raw_parts_secondary", last(RAW / "_jobs_secondary.csv"), {"ok", "time cap", "exit -24"})]
apply = "--apply" in sys.argv
Q = W / f"quarantine/audit_{time.strftime('%Y%m%dT%H%M%S')}"
count, bad = Counter(), []
for tree, log, good in trees:
    for f in sorted(tree.glob("*/*/*/*.csv")):
        if f.name.endswith(".trace.csv"):
            continue
        if time.time() - f.stat().st_mtime < 120:   # just renamed: its job row may not be written yet
            count[(tree.name, "skipped (younger than 2 min)")] += 1
            continue
        key = (f.parts[-4], f.parts[-3], f.parts[-2], f.stem)
        st = log.get(key, "NO JOB ROW")
        ok = st in good
        count[(tree.name, "counts" if ok else f"moved: {st}")] += 1
        if not ok:
            bad.append((tree, f, st))
for k, v in sorted(count.items()):
    print(f"{k[0]:22s} {k[1]:45s} {v}")
for tree, f, st in bad:
    print("NOT COUNTED", f.relative_to(W), "|", st)
    if apply:
        for g in (f, f.with_suffix(".log"), f.with_name(f.stem + ".trace.csv")):
            if g.exists():
                d = Q / g.relative_to(W)
                d.parent.mkdir(parents=True, exist_ok=True)
                g.rename(d)
if apply and bad:
    print("moved to", Q)

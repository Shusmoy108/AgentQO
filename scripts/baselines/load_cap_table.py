"""Load-dependent cap rule (fairness log 107): per capped (method, setting) pair on the node, each seed's budgets completed,
mean node load during its run (start = birth time of its job .log, end = start + wall seconds) and peak memory; flags the seeds to rerun with at most 8 jobs on the node. Read-only;
run on the node (needs governor.log and the job logs). Writes results/v2/B/load_cap_table.csv.

    python scripts/baselines/load_cap_table.py
"""
import csv
import re
import statistics as st
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W, RAW = ROOT / "third_party/.work", ROOT / "results/v2/B/raw"
CAP = {"time cap", "exit -24"}

samples, peak = [], {}
for line in (W / "governor.log").open():
    m = re.match(r"(\S+ \S+) free=\S+ hold=\S+ jobs=(\d+)", line)
    if not m:
        continue
    t = datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    samples.append((t, int(m[2])))
    for k, g in re.findall(r"\| (\S+)\.part (\d+)GB", line):
        peak[k] = max(peak.get(k, 0), int(g))

host = {}
hf = RAW / "_jobs_host.csv"
HC = ["family", "method", "setting", "job", "status", "host", "cpu_model", "ram_gib", "nproc", "commit"]
for r in csv.DictReader(hf.open(), fieldnames=HC):
    if r["family"] != "family":   # header may sit anywhere (entry 104)
        host[(r["family"], r["method"], r["setting"], r["job"], r["status"].replace("SECONDARY ", ""))] = r["host"]

jobs = {}   # key -> (tree, status, wall, rows)
for r in csv.DictReader((RAW / "_jobs.csv").open()):
    k = (r["family"], r["method"], r["setting"], r["job"])
    if host.get(k + (r["status"],)) == "agentqo-test" and r["status"] != "skipped after seed 0 hit the cap":
        jobs[k] = ("raw_parts", r["status"], float(r["seconds"]), None)
sec_rows = {}
for r in csv.DictReader((RAW / "_jobs_secondary.csv").open()):
    k = (r["family"], r["method"], r["setting"], r["job"])
    sec_rows[k] = int(r["rows"])
    if r["why"].startswith("seed 0 capped"):
        jobs[k] = ("raw_parts_secondary", r["status"], float(r["seconds"]), int(r["rows"]))


def nrows(f):
    return sum(1 for _ in f.open()) - 1 if f.exists() else 0


out = []
pairs = {k[:3] for k, v in jobs.items() if v[1] in CAP}
for p in sorted(pairs):
    seeds = []
    for k, (tree, status, wall, rows) in jobs.items():
        if k[:3] != p or not (status == "ok" or status in CAP):
            continue
        d = W / tree / "/".join(k[:3])
        log = d / f"{k[3]}.log"
        if not log.exists():
            continue
        start = int(subprocess.run(["stat", "-c", "%W", str(log)], capture_output=True, text=True).stdout or 0)
        start = start or log.stat().st_mtime   # the log is created when the job starts and written once
        load = [n for t, n in samples if start <= t <= start + wall]
        b = (sec_rows.get(k, 0) if tree == "raw_parts" else rows) if status in CAP else nrows(d / f"{k[3]}.csv")
        seeds.append([*k, tree, status, b, round(st.mean(load), 1) if load else "", peak.get("/".join(k), "<4")])
    mb = st.median([s[6] for s in seeds])
    ml = st.median([s[7] for s in seeds if s[7] != ""])
    for s in seeds:
        flag = s[6] < mb and s[7] != "" and s[7] > ml
        out.append(s + [mb, ml, "RERUN (<= 8 jobs)" if flag else ""])
H = ["family", "method", "setting", "job", "tree", "status", "budgets_completed", "mean_load", "peak_gb", "pair_median_budgets",
     "pair_median_load", "rule_107"]
with (ROOT / "results/v2/B/load_cap_table.csv").open("w", newline="") as fh:
    csv.writer(fh).writerows([H] + out)
print(len(pairs), "capped pairs,", len(out), "seeds,", sum(1 for o in out if o[-1]), "flagged")
for o in out:
    if o[-1]:
        print(*o)

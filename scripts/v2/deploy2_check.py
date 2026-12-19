#!/usr/bin/env python3
"""DEP2 Step 3 (fairness log 200): byte-identical check of the logging-only reruns, and the check of each evaluation log.
No feasibility, cost or comparison number. Node only.

    third_party/.venvs/main/bin/python scripts/v2/deploy2_check.py unit     # Step 1 unit test: off vs on vs registered
    third_party/.venvs/main/bin/python scripts/v2/deploy2_check.py reruns   # Step 3: every rerun job vs registered
Identical = the job's output CSV has the same sha256 as the registered job's (third_party/.work/raw_parts/...; AgentQO:
results/v2/B/raw/agentqo/<setting>.csv). Also: its rows appear in the merged registered CSV (merged files are
re-sorted, so as a set). Log check: per
run, the observation reads (fairness log 200) repeat no cell (agentopt) and their distinct count equals the run's largest
evaluations value (random questions 3 obj., which runs past the largest budget: at least that value).
Writes results/v2/deploy2/check_<mode>.csv and check_<mode>.md (host/CPU/commit header)."""
import csv
import hashlib
import socket
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D2 = ROOT / "results/v2/deploy2"
PARTS = ROOT / "third_party/.work/raw_parts"
RAW = ROOT / "results/v2/B/raw"
OBS = {"cc_gittins": {"offline_radial_gittins.py:2170", "offline_radial_gittins.py:3359"},
       "cc_gittins_3d": {"offline_three_objective_gittins.py:186"},
       "ape_k_3d": {"offline_pareto_baselines.py:210"},
       "random_questions_3d": {"offline_three_objective_random_search.py:85"},
       "random_questions": {"offline_multiobjective_random_search.py:213"},
       "official_no_diagnoser": {"llmselector:generate"}}   # its allocation rows (fairness log 203) are not evaluations
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "")
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def lines(p: Path):
    return [l.rstrip("\r") for l in p.read_text().split("\n")[1:] if l.strip()]


def registered(fam, m, s, key):
    return RAW / "agentqo" / f"{s}.csv" if fam == "agentqo" else PARTS / fam / m / s / f"{key}.csv"


def merged(fam, m, s):
    return RAW / "agentqo" / f"{s}.csv" if fam == "agentqo" else RAW / f"{fam}_{m}" / f"{s}.csv"


def log_check(m, out: Path, evp: Path):
    """(ok, detail): per run, distinct observed cells == largest evaluations of that run, with no repeated cell where the
    method never repeats one (agentopt)."""
    if not evp.exists():
        return False, "no log"
    runs = defaultdict(list)
    for r in csv.DictReader(evp.open()):
        if m in OBS and r["site"] not in OBS[m]:
            continue
        runs[r["run"]].append((r["plan"], int(r["col"])))
    want = defaultdict(int)          # run label -> largest evaluations
    for r in csv.DictReader(out.open()):
        if r["method"].endswith("[ref_free]"):
            continue
        seed, b = r["seed"], r["budget"]
        if m in ("ape_k_3d", "random_questions"):
            lab = f"s{seed}_b{b}"
        elif m == "agentqo":
            lab = f"s{seed}_b{b}"
        elif m == "SCOPEOptimizer":
            lab = f"s{seed}_e{float(r['eps'])}"
        else:
            lab = f"s{seed}"
        want[lab] = max(want[lab], int(r["evaluations"]))
    bad = []
    for lab, n in want.items():
        cells = runs.get(lab, [])
        distinct = len(set(cells))
        if m in OBS and distinct != len(cells):
            bad.append(f"{lab}: repeated cells")
        # random_questions_3d runs past the largest budget and has no run-final row: at least n; every other run ends
        # with a row (natural, or the run's own budget) whose evaluations must equal the logged cells
        if distinct < n or (m != "random_questions_3d" and distinct != n):
            bad.append(f"{lab}: {distinct} logged cells vs {n} evaluations")
    extra = set(runs) - set(want)
    if extra:
        bad.append(f"runs without output rows: {sorted(extra)[:3]}")
    return not bad, "; ".join(bad[:3]) or f"{len(want)} runs ok"


def main():
    mode = sys.argv[1]
    base = D2 / ("unit" if mode == "unit" else "reruns")
    roots = [base / "on", base / "off"] if mode == "unit" else [base]
    rows = []
    for root in roots:
        for out in sorted(root.glob("*/*/*/*.csv")):
            if out.name.endswith(".evals.csv"):
                continue
            fam, m, s = out.parts[-4:-1]
            key = out.stem
            reg = registered(fam, m, s, key)
            row = {"tree": root.name if mode == "unit" else "reruns", "family": fam, "method": m, "setting": s, "job": key,
                   "sha_rerun": sha(out), "sha_registered": sha(reg)}
            row["identical"] = row["sha_rerun"] is not None and row["sha_rerun"] == row["sha_registered"]
            mg = merged(fam, m, s)
            row["rows_in_merged"] = mg.exists() and set(lines(out)) <= set(lines(mg))   # merged files are re-sorted
            evp = out.with_suffix(".evals.csv")
            if root.name != "off":
                row["log_ok"], row["log_detail"] = log_check(m, out, evp)
            rows.append(row)
    if mode == "unit":
        on = {(r["family"], r["method"], r["setting"], r["job"]): r["sha_rerun"] for r in rows if r["tree"] == "on"}
        for r in rows:
            if r["tree"] == "off":
                r["off_equals_on"] = r["sha_rerun"] == on.get((r["family"], r["method"], r["setting"], r["job"]))
    tag = "unit" if mode == "unit" else "reruns"
    cols = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with (D2 / f"check_{tag}.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    by = defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in rows:
        k = (r["tree"], f"{r['family']}:{r['method']}")
        b = by[k]
        b[0] += 1
        b[1] += r["identical"]
        b[2] += not r["identical"]
        b[3] += bool(r.get("log_ok", True))
        b[4] += r["rows_in_merged"]
    md = [f"# DEP2 byte-identical check ({tag}; fairness log 200)", f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", "",
          "| tree | method | jobs | identical | mismatched | log ok | rows in merged CSV |", "|---|---|---|---|---|---|---|"]
    md += [f"| {t} | {m} | {b[0]} | {b[1]} | {b[2]} | {b[3]} | {b[4]} |" for (t, m), b in sorted(by.items())]
    if mode == "unit":
        md += ["", f"off == on (logging changes nothing): {sum(r['off_equals_on'] for r in rows if r['tree'] == 'off')} of "
               f"{sum(r['tree'] == 'off' for r in rows)} jobs"]
    bad = [r for r in rows if not r["identical"] or not r.get("log_ok", True)]
    md += ["", "Mismatches and log problems:" if bad else "No mismatch, no log problem."]
    md += [f"- {r['tree']} {r['family']}:{r['method']} {r['setting']} {r['job']}: identical={r['identical']} "
           f"log={r.get('log_detail', '-')}" for r in bad[:50]]
    (D2 / f"check_{tag}.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

"""EXPLORATORY (fairness log 72): run baseline_record.py for every (method, setting, seed[, eps]) whose 10% row exists in
the finished batch (results/v2/B/raw), 4 at a time, single-threaded, skipping finished files. Launch through detach.sh at
nice 10, only after the batch and the SCOPE seed-42 rerun have finished and scope_compare.py 42 is resolved.
    third_party/.venvs/main/bin/python scripts/split_confirmation/baseline_record_all.py [--jobs 4] [--families ...]
"""
import argparse
import csv
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK, V = ROOT / "third_party" / ".work", ROOT / "third_party" / ".venvs"
RAW = ROOT / "results" / "v2" / "B" / "raw"
OUT = ROOT / "results" / "split_confirmation" / "exploratory" / "baseline_cells"
SETTINGS = ["math_q15_7", "math_phi", "math_granite", "math_tiers", "complex_q15_7", "math500_q15_7", "code_c15_7",
            "hotpot_q15_7", "hotpot_iso_q15_7"]
METHODS = [("agentopt", "cc_gittins", "agentopt_cc_gittins"), ("agentopt", "cc_gittins_3d", "agentopt_cc_gittins_3d"),
           ("malbo", "botorch_qlogehvi", "malbo_botorch_qlogehvi"), ("scope", "SCOPEOptimizer", "scope_SCOPEOptimizer"),
           ("llmselector", "official_no_diagnoser", "llmselector_official_no_diagnoser")]
ENV = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
           VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", PYTHONHASHSEED="0")


def jobs(families):
    out = []
    for fam, m, d in METHODS:
        if fam not in families:
            continue
        for s in SETTINGS:
            f = RAW / d / f"{s}.csv"
            if not f.exists():
                continue
            for r in csv.DictReader(f.open()):
                if r["budget"] in ("0.1", "0.10") and r["stop"] != "nothing_within_budget":
                    e = r["eps"] or None
                    if fam == "scope" and r["method"] != f"scope:{m}":   # [ref_free] rows are not the batch's answer
                        continue
                    out.append((fam, m, s, int(r["seed"]), e))
    return sorted(set(out), key=lambda j: (j[3], j[0], j[2], j[4] or ""))


def run(job):
    fam, m, s, seed, e = job
    dst = OUT / f"{fam}_{m}" / (f"{s}_s{seed}" + (f"_e{e}" if e else "") + ".json")
    if dst.exists():
        return job, "skip", 0.0
    dst.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(V / fam / "bin" / "python"), str(ROOT / "scripts/split_confirmation/baseline_record.py"), fam, m,
            str(WORK / "matrices" / s), str(seed), "--out", str(dst)] + (["--eps", e] if e else [])
    t = time.time()
    with open(dst.with_suffix(".log"), "w") as err:
        rc = subprocess.run(argv, cwd=WORK, env=ENV, stdout=err, stderr=err).returncode
    return job, "ok" if rc == 0 and dst.exists() else f"ERROR rc={rc}", time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--families", nargs="+", default=["agentopt", "malbo", "scope", "llmselector"])
    a = ap.parse_args()
    print("ARGV", time.strftime("%Y-%m-%dT%H:%M:%S"), " ".join(sys.argv), flush=True)
    js = jobs(a.families)
    print("jobs", len(js), flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for (fam, m, s, seed, e), st, sec in ex.map(run, js):
            print(f"{fam}:{m} {s} s{seed}" + (f" e{e}" if e else "") + f" {st} {sec:.1f}", flush=True)


if __name__ == "__main__":
    main()

"""Run every baseline adapter on every replay table: one process per (method, setting, seed[, eps]).

    third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py [--families agentopt scope ...] [--jobs 10]

Resumable: a finished job's CSV is kept. Each process is single-threaded (BLAS/torch threads = 1) and stopped at the
time cap; the cap and every stopped job are written to results/v2/B/raw/_jobs.csv. If seed 0 of a (method, setting)
hits the cap, its other seeds are not started (recorded as "skipped after seed 0 hit the cap").
"""
from __future__ import annotations

import argparse
import csv
import os
import shlex
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines.tables import SETTINGS  # noqa: E402

V = ROOT / "third_party" / ".venvs"
WORK = ROOT / "third_party" / ".work"
MAT = WORK / "matrices"
PARTS = WORK / "raw_parts"
RAW = ROOT / "results" / "v2" / "B" / "raw"
SEEDS = range(20)
CAP_S = 3600
AGENTOPT = ["cc_gittins", "ege_sh", "ege_sr", "ape_k", "qnehvi", "copsi", "cohv_ucb", "cost_aware_qnehvi",
            "random_configurations", "random_questions", "cc_gittins_3d", "ege_sh_3d", "ege_sr_3d", "ape_k_3d",
            "qnehvi_3d", "random_configurations_3d", "random_questions_3d"]
SCOPE = ["SCOPEOptimizer", "BayesianOptimizer", "ConfigOptimizer", "SafeOptimizer",
         "RandomSearcher", "LLMSelectorOptimizer", "AbacusOptimizer"]
EPS = ["0.01", "0.02", "0.05"]


# Core baselines run first (all their seeds), then the remaining agentopt and SCOPE-repo optimizers (fairness log).
CORE = {"agentopt:cc_gittins", "agentopt:cc_gittins_3d", "scope:SCOPEOptimizer", "llmselector:official_no_diagnoser",
        "malbo:botorch_qlogehvi", "agentopt:random_configurations", "agentopt:random_questions",
        "agentopt:random_configurations_3d", "agentopt:random_questions_3d"}
DET_FILE = RAW.parent / "configs" / "deterministic.txt"   # identical on seeds 0 and 1: seed 0 only (fairness log)


def deterministic() -> set:
    return {x.split("#")[0].strip() for x in DET_FILE.read_text().splitlines()} - {""} if DET_FILE.exists() else set()


def jobs(families, n_seeds=len(SEEDS), settings=None):
    """(family, method, setting, key, argv), in run order: core baselines before the rest; within each, every seed-0 job
    first (so a capped seed 0 can stop its other seeds), then seeds 1-19; settings smallest first. Deterministic methods
    get seed 0 only. n_seeds and settings restrict the batch (the seed check runs seeds 0-1 on the finished settings)."""
    order = sorted(settings or SETTINGS, key=lambda s: os.path.getsize(MAT / s / "accuracy_matrix.csv"))
    det, out = deterministic(), []
    for seed in SEEDS[:n_seeds]:
        for i, s in enumerate(order):
            d = str(MAT / s)
            js = []
            if "llmselector" in families and seed == 0:   # one job runs all 20 seeds
                js.append(("llmselector", "official_no_diagnoser", s, "all", [V / "llmselector/bin/python", "-m", "agentqo.baselines.adapters.llmselector", d, *map(str, SEEDS)]))
            if "agentopt" in families:
                js += [("agentopt", m, s, f"s{seed}", [V / "agentopt/bin/python", "-m", "agentqo.baselines.adapters.agentopt", d, m, str(seed)]) for m in AGENTOPT]
            if "malbo" in families:
                js.append(("malbo", "botorch_qlogehvi", s, f"s{seed}", [V / "malbo/bin/python", "-m", "agentqo.baselines.adapters.malbo", d, str(seed)]))
            if "scope" in families:
                js += [("scope", m, s, f"s{seed}_e{e}", [V / "scope/bin/python", "-m", "agentqo.baselines.adapters.scope", d, m, str(seed), "--eps", e])
                       for m in SCOPE for e in EPS]
            out += [((f"{j[0]}:{j[1]}" not in CORE, seed, i), j) for j in js if seed == 0 or f"{j[0]}:{j[1]}" not in det]
    return [j for _, j in sorted(out, key=lambda t: t[0])]   # stable: the method order within a setting is kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=["llmselector", "agentopt", "malbo", "scope"])
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--seeds", type=int, default=len(SEEDS), help="run seeds 0..N-1 only (default all 20)")
    ap.add_argument("--settings", nargs="+", help="only these settings (default all)")
    ap.add_argument("--only", nargs="+", help="only these methods, as family:method (default all)")
    a = ap.parse_args()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    print("ARGV", time.strftime("%Y-%m-%dT%H:%M:%S"), f"commit={head}", shlex.join([sys.executable] + sys.argv), flush=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", PYTHONHASHSEED="0")
    log_path = RAW / "_jobs.csv"
    RAW.mkdir(parents=True, exist_ok=True)
    new = not log_path.exists()
    # Resume: seed-0 caps logged by an earlier (interrupted) batch still stop seeds 1-19, and are not rerun.
    capped_jobs = set() if new else {(r["family"], r["method"], r["setting"], r["job"]) for r in csv.DictReader(log_path.open())
                                     if r["status"] == "time cap" and (r["job"] == "s0" or r["job"].startswith("s0_"))}
    lock, capped = threading.Lock(), {k[:3] for k in capped_jobs}
    log = log_path.open("a", newline="")
    w = csv.writer(log)
    if new:
        w.writerow(["family", "method", "setting", "job", "status", "seconds", "cap_seconds"])

    def one(job):
        fam, m, s, key, argv = job
        out = PARTS / fam / m / s / f"{key}.csv"
        if out.exists() or job[:4] in capped_jobs:
            return
        status, t0 = "ok", time.time()
        if (fam, m, s) in capped and not (key == "s0" or key.startswith("s0_")):
            status = "skipped after seed 0 hit the cap"
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".part")
            errf = out.with_suffix(".log")
            with errf.open("w") as err:
                p = subprocess.Popen([str(x) for x in argv] + ["--out", str(tmp)], cwd=WORK, env=env, stdout=err, stderr=err)
                try:
                    rc = p.wait(timeout=CAP_S)
                    status = "ok" if rc == 0 else f"exit {rc}"
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
                    status = "time cap"
                    if key == "s0" or key.startswith("s0_"):
                        capped.add((fam, m, s))
            if status == "ok":
                tmp.rename(out)
        with lock:
            w.writerow([fam, m, s, key, status, round(time.time() - t0, 1), CAP_S])
            log.flush()
            print(fam, m, s, key, status, round(time.time() - t0, 1), flush=True)

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, [j for j in jobs(a.families, a.seeds, a.settings) if not a.only or f"{j[0]}:{j[1]}" in a.only]))


if __name__ == "__main__":
    main()

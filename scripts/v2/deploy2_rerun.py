#!/usr/bin/env python3
"""DEP2 logging-only reruns (fairness log 200). Node only. Never writes to the registered results.

The registered job definitions of run_baselines.py (same argv, cwd, environment, PYTHONHASHSEED, thread settings,
RLIMIT_CPU 3600 s, oom_score_adj), for the 6 X1 settings and the DEP2 methods, with one difference: AGENTQO_EVAL_LOG
names a per-job log of the evaluations the method requests (agentqo/baselines/evallog.py). AgentQO (frozen) is rerun as
in run_ours.py. The memory governor (node_governor.sh) sees these jobs as it sees the batch (same adapter command line;
holds via third_party/.work/governor_hold, kills via <key>.killed).

    third_party/.venvs/main/bin/python scripts/v2/deploy2_rerun.py unit [--jobs N]   # Step 1 unit test: log off vs on
    third_party/.venvs/main/bin/python scripts/v2/deploy2_rerun.py run  [--jobs N]   # Step 2: every job, log on
Outputs: results/v2/deploy2/{unit,reruns}/<family>/<method>/<setting>/<key>.csv (+ .evals.csv, .log), _jobs.csv.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("rb", ROOT / "scripts/baselines/run_baselines.py")
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)

SETTINGS = ["hotpot_iso_q15_7", "hotpot_q15_7", "math_granite", "math_phi", "math_q15_7", "math_q3_14"]
METHODS = {"agentopt:cc_gittins", "agentopt:cc_gittins_3d", "agentopt:ape_k_3d", "agentopt:random_questions_3d",
           "agentopt:random_questions",            # deploy-v1's comparator (fairness log 202)
           "malbo:botorch_qlogehvi", "scope:SCOPEOptimizer", "llmselector:official_no_diagnoser"}
OUT = ROOT / "results/v2/deploy2"
HOLD = rb.WORK / "governor_hold"
UNIT_SETTING = "hotpot_iso_q15_7"   # smallest of the six (32 plans)


def env(log: Path | None):
    e = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
             VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", PYTHONHASHSEED="0")
    e.pop("AGENTQO_EVAL_LOG", None)
    if log is not None:
        e["AGENTQO_EVAL_LOG"] = str(log)
    return e


def agentqo_jobs(base: Path, settings, log_on: bool):
    py = rb.V / "main/bin/python"
    return [("agentqo", "agentqo", s, "all", [py, str(Path(__file__).resolve()), "agentqo-one", s], base, log_on)
            for s in settings]


def baseline_jobs(base: Path, settings, log_on: bool, seeds=None):
    js = [j for j in rb.jobs(["llmselector", "agentopt", "malbo", "scope"], settings=settings)
          if f"{j[0]}:{j[1]}" in METHODS and (seeds is None or j[3] == "all" or j[3].split("_")[0] in seeds)]
    return [(*j, base, log_on) for j in js]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["unit", "run", "agentqo-one"])
    ap.add_argument("setting", nargs="?")
    ap.add_argument("--jobs", type=int, default=48)
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="+", help="only these family:method (default all DEP2 methods)")
    a = ap.parse_args()
    if a.mode == "agentqo-one":
        return agentqo_one(a.setting, Path(a.out))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    hi = rb.host_info()
    host_line = " ".join(f"{k}={str(v).replace(' ', '_')}" for k, v in hi.items()) + f" commit={head}"
    if a.mode == "unit":   # one small job per method (seed 0, smallest setting), logging off and on
        todo = []
        for tag, on in (("off", False), ("on", True)):
            base = OUT / "unit" / tag
            todo += baseline_jobs(base, [UNIT_SETTING], on, seeds={"s0"}) + agentqo_jobs(base, [UNIT_SETTING], on)
        base_root = OUT / "unit"
        if a.only:
            todo = [j for j in todo if f"{j[0]}:{j[1]}" in a.only]
    else:
        base = OUT / "reruns"
        todo = agentqo_jobs(base, SETTINGS, True) + baseline_jobs(base, SETTINGS, True)
        if a.only:
            todo = [j for j in todo if f"{j[0]}:{j[1]}" in a.only]
        base_root = base
    base_root.mkdir(parents=True, exist_ok=True)
    jl = base_root / "_jobs.csv"
    new = not jl.exists()
    lock = threading.Lock()
    log = jl.open("a", newline="")
    w = csv.writer(log)
    if new:
        w.writerow(["family", "method", "setting", "job", "log_on", "status", "seconds", "cpu_seconds", "host", "cpu_model",
                    "ram_gib", "nproc", "commit"])
    print("HOST", host_line, f"jobs={len(todo)}", flush=True)

    def one(job):
        fam, m, s, key, argv, base, on = job
        out = base / fam / m / s / f"{key}.csv"
        if out.exists():
            return
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp, errf, killed = out.with_suffix(".part"), out.with_suffix(".log"), out.with_suffix(".killed")
        ev = out.with_suffix(".evals.csv") if on else None
        killed.unlink(missing_ok=True)
        while HOLD.exists():
            time.sleep(15)
        t0 = time.time()
        with errf.open("w") as err:
            err.write(f"# HOST {host_line}\n")
            err.flush()
            p = subprocess.Popen([str(x) for x in argv] + ["--out", str(tmp)], cwd=rb.WORK, env=env(ev), stdout=err,
                                 stderr=err, preexec_fn=rb_cap)
            _, st, ru = os.wait4(p.pid, 0)
        rc = os.waitstatus_to_exitcode(st)
        cpu = round(ru.ru_utime + ru.ru_stime, 1)
        status = "ok" if rc == 0 else killed.read_text().strip() if killed.exists() else \
            "time cap" if cpu >= rb.CAP_S else f"exit {rc}"
        if status == "ok":
            tmp.rename(out)
        with lock:
            w.writerow([fam, m, s, key, int(on), status, round(time.time() - t0, 1), cpu, hi["host"], hi["cpu_model"],
                        hi["ram_gib"], hi["nproc"], head])
            log.flush()
            print(fam, m, s, key, "log" if on else "nolog", status, cpu, flush=True)

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, todo))
    print("DONE", time.strftime("%F %T"), flush=True)


def rb_cap():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (rb.CAP_S, rb.CAP_S + 60))
    with open("/proc/self/oom_score_adj", "w") as fh:
        fh.write("1000")


def agentqo_one(s: str, out: Path):
    """The agentqo rows of run_ours.one(s), written to out instead of results/v2/B/raw/agentqo/<s>.csv."""
    from agentqo.baselines import evallog
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_method import CONFIG, agentqo, natural_budget
    spec2 = importlib.util.spec_from_file_location("ro", ROOT / "scripts/baselines/run_ours.py")
    ro = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(ro)
    t = T.load(s)
    names = lambda rows: ";".join(t.plans[r] for r in rows)  # noqa: E731
    rows = []
    for seed in CONFIG["seeds"]:
        for f in CONFIG["budgets"]:
            E = int(f * t.P * t.Q)
            evallog.LABEL[0] = f"s{seed}_b{f}"
            r = agentqo(t, E, seed)
            rows.append(["agentqo", s, seed, f, "", r["evals"], repr(r["usd"]), names(r["rows"]), "budget",
                         ";".join(repr(x) for x in r["est"])])
        E = natural_budget(t)
        evallog.LABEL[0] = f"s{seed}_bnatural"
        r = agentqo(t, E, seed)
        rows.append(["agentqo", s, seed, "natural", "", r["evals"], repr(r["usd"]), names(r["rows"]),
                     f"natural budget {E}", ";".join(repr(x) for x in r["est"])])
    with out.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(ro.COLS)
        wr.writerows(rows)
    evallog.write()


if __name__ == "__main__":
    main()

"""Run every baseline adapter on every replay table: one process per (method, setting, seed[, eps]).

    third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py [--families agentopt scope ...] [--jobs 10]

Resumable: a finished job's CSV is kept. Each process is single-threaded (BLAS/torch threads = 1) and stopped at the
time cap: 1 hour of CPU time (RLIMIT_CPU, user + system), the same for every method, so background priority or memory
pressure never makes a job time out (fairness log 73; the wall-clock cap before it is cap_seconds = 3600 in _jobs.csv, the
CPU cap is "cpu3600"). The cap and every stopped job are written to results/v2/B/raw/_jobs.csv. If seed 0 of a (method,
setting) hits the cap, its other seeds are not started (recorded as "skipped after seed 0 hit the cap").

Modes (scripts/baselines/mode.sh writes third_party/.work/mode): day = at most 2 jobs at once, night = 4 (never more
than --jobs), pause and stop = start nothing new. The memory governor (scripts/baselines/governor.sh) holds new starts
while third_party/.work/governor_hold exists, and before it kills a job it writes the reason to <key>.killed, which
becomes the job's status. (method, setting) pairs in results/v2/B/raw/_big_machine_queue.txt are left out unless --alone.
With BATCH_QOS=background (launched under taskpolicy -b) a CPU cap is not final: the pair goes to _big_machine_queue.txt, and the
run-alone pass (default QoS, night mode, nothing else running) decides it.

--secondary (fairness log 82, 86; a labeled deviation; PRIMARY rows and _jobs.csv are exactly as without it): a job that hits
the CPU cap also leaves the budget rows it completed in third_party/.work/raw_parts_secondary/<family>/<method>/<setting>/<key>.csv
(cc_gittins_3d: from the adapter's read-only trace, fairness log 85); the seeds PRIMARY skips after a capped seed 0 are logged
as skipped in _jobs.csv, as registered, and still run, with every output going to raw_parts_secondary only. Each SECONDARY
job is a row of results/v2/B/raw/_jobs_secondary.csv (with its CPU seconds).
"""
from __future__ import annotations

import argparse
import csv
import os
import resource
import signal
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
CAP_S = 3600                 # CPU seconds (fairness log 73)
CAP_TAG = f"cpu{CAP_S}"      # cap_seconds column of CPU-capped rows; the older wall-clock rows say 3600
WALL_BACKSTOP_S = 8 * CAP_S  # only a hung job (no CPU use) reaches it; logged as its own status, never as the time cap
MODE_F, HOLD_F = WORK / "mode", WORK / "governor_hold"
LIMIT = {"day": 2, "night": 4, "full": 10**6}   # full = --jobs (the Chameleon node only; this Mac stays day/night)
ALONE_F = RAW / "_big_machine_queue.txt"   # family:method:setting, one per line; "#" starts a comment
SEC = WORK / "raw_parts_secondary"         # SECONDARY rows (fairness log 82, 85, 86); never read by the PRIMARY analyses
SEC_LOG = RAW / "_jobs_secondary.csv"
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


def host_info() -> dict:
    """Machine provenance written with every job: hostname, CPU model, RAM (GiB), Python of the runner."""
    import platform
    cpu, ram = platform.processor(), 0.0
    try:
        if sys.platform == "darwin":
            q = lambda k: subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout.strip()
            cpu, ram = q("machdep.cpu.brand_string"), int(q("hw.memsize")) / 2**30
        else:
            txt = Path("/proc/cpuinfo").read_text()
            cpu = next(l.split(":", 1)[1].strip() for l in txt.splitlines() if l.startswith("model name"))
            ram = int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines()
                           if l.startswith("MemTotal"))) / 2**20
    except Exception:   # provenance must never stop a batch
        pass
    return {"host": platform.node(), "cpu_model": cpu, "ram_gib": round(ram, 1), "nproc": os.cpu_count()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=["llmselector", "agentopt", "malbo", "scope"])
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--seeds", type=int, default=len(SEEDS), help="run seeds 0..N-1 only (default all 20)")
    ap.add_argument("--settings", nargs="+", help="only these settings (default all)")
    ap.add_argument("--only", nargs="+", help="only these methods, as family:method (default all)")
    ap.add_argument("--alone", action="store_true", help="also run the (method, setting) pairs of _big_machine_queue.txt")
    ap.add_argument("--queue-only", action="store_true",
                    help="run only the pairs of _big_machine_queue.txt (implies --alone; keeps node sessions disjoint)")
    ap.add_argument("--secondary", action="store_true", help="also record SECONDARY rows (fairness log 82, 86)")
    a = ap.parse_args()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    print("ARGV", time.strftime("%Y-%m-%dT%H:%M:%S"), f"commit={head}", shlex.join([sys.executable] + sys.argv), flush=True)
    hi = host_info()
    host_line = " ".join(f"{k}={str(v).replace(' ', '_')}" for k, v in hi.items()) + f" commit={head}"
    print("HOST", host_line, flush=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", PYTHONHASHSEED="0")
    log_path = RAW / "_jobs.csv"
    RAW.mkdir(parents=True, exist_ok=True)
    new = not log_path.exists()
    # Resume: seed-0 CPU caps logged by an earlier (interrupted) batch still stop seeds 1-19, and are not rerun. Wall-clock
    # caps (before fairness log 73) do not count: those jobs are rerun under the CPU cap.
    capped_jobs = set() if new else {(r["family"], r["method"], r["setting"], r["job"]) for r in csv.DictReader(log_path.open())
                                     if r["status"] == "time cap" and r["cap_seconds"] == CAP_TAG
                                     and (r["job"] == "s0" or r["job"].startswith("s0_"))}
    bg = os.environ.get("BATCH_QOS") == "background"   # set when launched under taskpolicy -b (efficiency cores only)

    def queued():
        if not ALONE_F.exists():
            return set()
        return {tuple(x.split("#")[0].strip().split(":")) for x in ALONE_F.read_text().splitlines()} - {("",)}

    def alone():   # re-read before every job: the governor adds pairs while the batch runs
        return set() if a.alone or a.queue_only else queued()
    running, max_jobs = [0], a.jobs

    def mode():
        try:
            return MODE_F.read_text().strip()
        except FileNotFoundError:
            return "day"

    def gate():   # wait for a free slot under the current mode and memory; polled, so a mode change applies within 15 s
        while True:
            with lock:
                if running[0] < min(LIMIT.get(mode(), 0), max_jobs) and not HOLD_F.exists():
                    running[0] += 1
                    return
            time.sleep(15)

    def cap_cpu():   # in the child, before exec: SIGXCPU at CAP_S CPU seconds, SIGKILL 60 s later if it is ignored
        resource.setrlimit(resource.RLIMIT_CPU, (CAP_S, CAP_S + 60))
        if sys.platform.startswith("linux"):   # the job is always the kernel OOM killer's first choice (fairness log 135)
            with open("/proc/self/oom_score_adj", "w") as fh:
                fh.write("1000")
    lock, capped = threading.Lock(), {k[:3] for k in capped_jobs}
    log = log_path.open("a", newline="")
    w = csv.writer(log)
    if new:
        w.writerow(["family", "method", "setting", "job", "status", "seconds", "cap_seconds"])
    host_log = RAW / "_jobs_host.csv"   # machine of every _jobs.csv row, same key (Chameleon move, 2026-12-12)
    host_new = not host_log.exists()
    hlog = host_log.open("a", newline="")
    hw = csv.writer(hlog)
    if host_new:
        hw.writerow(["family", "method", "setting", "job", "status", "host", "cpu_model", "ram_gib", "nproc", "commit"])
        hlog.flush()   # at once: runners started together otherwise flush it after other rows (fairness log 104)

    def host_row(fam, m, s, key, status):   # called under lock, next to every _jobs.csv row
        hw.writerow([fam, m, s, key, status, hi["host"], hi["cpu_model"], hi["ram_gib"], hi["nproc"], head])
        hlog.flush()
    if a.secondary:
        sec_new = not SEC_LOG.exists()
        slog = SEC_LOG.open("a", newline="")
        sw = csv.writer(slog)
        if sec_new:
            sw.writerow(["family", "method", "setting", "job", "status", "seconds", "cpu_seconds", "cap_seconds", "rows",
                         "why"])

    def nrows(f):
        return sum(1 for _ in csv.reader(f.open())) - 1 if f.exists() else -1

    def keep_rows(src, dst):   # header plus the completed budget rows; returns the number of rows
        rows = list(csv.reader(src.open())) if src.exists() else []
        if len(rows) > 1:
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("w", newline="") as fh:
                csv.writer(fh).writerows(rows)
        return max(len(rows) - 1, 0)

    def s0_of(fam, m, s, key):   # "s3" -> "s0", "s3_e0.05" -> "s0_e0.05"
        return (fam, m, s, "s0" + key[len(key.split("_")[0]):])

    def one(job):
        try:
            run_one(job)
        finally:
            with lock:
                pending_s0.discard(job[:4])

    def run_one(job):
        fam, m, s, key, argv = job
        out = PARTS / fam / m / s / f"{key}.csv"
        sec_out = SEC / fam / m / s / f"{key}.csv"
        if out.exists() or job[:4] in capped_jobs or job[:3] in alone() or (a.queue_only and job[:3] not in queued()):
            return
        # A later seed waits until its seed 0 has a final status in this run, so a seed 0 that hits the cap still stops it
        # (with many slots on few pairs, seed 1 could otherwise start beside seed 0; fairness log 96).
        while s0_of(fam, m, s, key) != job[:4] and s0_of(fam, m, s, key) in pending_s0:
            time.sleep(5)
        status, t0, cpu = "ok", time.time(), ""
        primary_skip = (fam, m, s) in capped and not (key == "s0" or key.startswith("s0_"))
        if primary_skip and (not a.secondary or sec_out.exists()):
            status = "skipped after seed 0 hit the cap"
        else:
            if primary_skip:   # PRIMARY: skipped, as registered; SECONDARY: run anyway, output to raw_parts_secondary only
                with lock:
                    w.writerow([fam, m, s, key, "skipped after seed 0 hit the cap", 0.0, CAP_TAG])
                    log.flush()
                    host_row(fam, m, s, key, "skipped after seed 0 hit the cap")
                out = sec_out
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".part")
            trace = SEC / fam / m / s / f"{key}.trace.part"
            jenv = env
            if a.secondary and m == "cc_gittins_3d":   # read-only trace of its recommendations (fairness log 85)
                trace.parent.mkdir(parents=True, exist_ok=True)
                jenv = dict(env, AGENTQO_SECONDARY_TRACE=str(trace))
            errf = out.with_suffix(".log")
            killed = out.with_suffix(".killed")
            killed.unlink(missing_ok=True)
            gate()
            t0 = time.time()
            try:
                with errf.open("w") as err:
                    err.write(f"# HOST {host_line}\n")
                    err.flush()
                    p = subprocess.Popen([str(x) for x in argv] + ["--out", str(tmp)], cwd=WORK, env=jenv, stdout=err,
                                         stderr=err, preexec_fn=cap_cpu)
                    hung = threading.Timer(WALL_BACKSTOP_S, p.kill)
                    hung.start()
                    _, st, ru = os.wait4(p.pid, 0)   # rusage of this child: its own CPU time
                    hung.cancel()
                    p.returncode = rc = os.waitstatus_to_exitcode(st)
            finally:
                with lock:
                    running[0] -= 1
            cpu = round(ru.ru_utime + ru.ru_stime, 1)
            if rc == 0:
                status = "ok"
            elif killed.exists():
                status = killed.read_text().strip()
            elif (rc == -signal.SIGXCPU or (rc == -signal.SIGKILL and cpu >= CAP_S)) and bg:
                # the same work costs more CPU seconds on an efficiency core: not final; confirmed alone at default QoS
                status = "cpu cap under background QoS, confirm alone"
                with lock, ALONE_F.open("a") as fa:
                    fa.write(f"{fam}:{m}:{s}  # {time.strftime('%F %T')} CPU cap under background QoS on {key}\n")
            elif rc == -signal.SIGXCPU or (rc == -signal.SIGKILL and cpu >= CAP_S):   # SIGXCPU comes only from RLIMIT_CPU; rusage can read 3599.9 s (fairness log 102)
                status = "time cap"
                if key == "s0" or key.startswith("s0_"):
                    capped.add((fam, m, s))
            elif rc == -signal.SIGKILL and time.time() - t0 >= WALL_BACKSTOP_S:
                status = "wall backstop (hung)"
            else:
                status = f"exit {rc}"
            if status == "ok":
                tmp.rename(out)
            # final attempt of the complex_q15_7 alone phase (fairness log 134): a second memory kill (governor, or the
            # kernel OOM killer: SIGKILL with CPU below the cap) is final; its completed budgets go to SECONDARY
            final_mem = os.environ.get("AGENTQO_FINAL_ATTEMPT") == "1" and primary_skip and (
                status.startswith("memory-killed") or (rc == -signal.SIGKILL and cpu < CAP_S and not killed.exists()))
            if final_mem:
                status = "did not complete: needs more than 187 GB"
            if a.secondary and (primary_skip or status == "time cap"):
                if status == "ok":   # only a PRIMARY-skipped seed gets here with "ok": its full output is already sec_out
                    n = sum(1 for _ in csv.reader(out.open())) - 1
                elif status == "time cap":   # completed budgets: the trace for cc_gittins_3d, else the adapter's .part
                    n = keep_rows(trace if nrows(trace) > nrows(tmp) else tmp, sec_out)
                elif final_mem:   # completed budgets before the second kill (fairness log 134)
                    n = keep_rows(tmp, sec_out)
                else:   # interrupted (governor kill, crash, stop): nothing is filed, so it is rerun (fairness log 106)
                    n = 0
                with lock:
                    sw.writerow([fam, m, s, key, status, round(time.time() - t0, 1), cpu, CAP_TAG, n,
                                 "memory-killed twice: completed budgets" if final_mem else
                                 "seed 0 capped (PRIMARY: skipped)" if primary_skip else "time cap: completed budgets"])
                    slog.flush()
                    host_row(fam, m, s, key, f"SECONDARY {status}")
            if a.secondary and trace.exists():   # audit copy of the trace, never used by any analysis
                trace.rename(trace.with_name(f"{key}.trace.csv"))
            if primary_skip:
                print(fam, m, s, key, "SECONDARY", status, round(time.time() - t0, 1), f"cpu {cpu}", flush=True)
                return
        with lock:
            w.writerow([fam, m, s, key, status, round(time.time() - t0, 1), CAP_TAG])
            log.flush()
            host_row(fam, m, s, key, status)
            print(fam, m, s, key, status, round(time.time() - t0, 1), f"cpu {cpu}", flush=True)

    todo = [j for j in jobs(a.families, a.seeds, a.settings) if not a.only or f"{j[0]}:{j[1]}" in a.only]
    pending_s0 = {j[:4] for j in todo if j[3] == "s0" or j[3].startswith("s0_")}
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, todo))


if __name__ == "__main__":
    main()

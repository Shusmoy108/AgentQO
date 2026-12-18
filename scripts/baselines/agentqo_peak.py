"""AgentQO peak-memory measurement (fairness log 136; measurement only, changes no result).
Frozen AgentQO from a git worktree at 680d17b7e, one (setting, seed) per process, one at a time, on the node.

    python scripts/baselines/agentqo_peak.py all [SETTING:SEED] [--out-dir D] [--all-settings]   # node: the 60 jobs (or all 340), one at a time
    python scripts/baselines/agentqo_peak.py job SETTING SEED --out F.part   # one job (started by "all")
    python scripts/baselines/agentqo_peak.py report                   # Mac, after the sync: compute csv + byte check

Peak memory, both in GiB: peak_wait4_gb = ru_maxrss of os.wait4() on the job (Linux: KiB; macOS: bytes), used by the
paper; peak_governor_gb = the governor's "# PEAK_RSS_GB" (VmHWM) line in the job log, empty if its 5-s check missed the
job (AgentQO jobs last seconds). Both are the kernel's high-water mark of the job's resident memory.
"""
import csv
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMIT = "680d17b7e"
WT = ROOT / "third_party/.work/aq680_wt"
OUT = ROOT / "third_party/.work/agentqo_peak"
SETTINGS = ["complex_q15_7", "math_tiers", "x3_cross_family"]
CAP_S = 3600
COLS = ["method", "setting", "seed", "budget", "eps", "evaluations", "usd_spent", "plans", "stop", "est"]   # run_ours.py's


def job(s, seed, out):
    sys.path.insert(0, str(WT))   # the frozen code, not the checkout's
    from agentqo.baselines import tables as T
    from agentqo.baselines.agentqo_method import CONFIG, agentqo, natural_budget
    assert Path(T.__file__).resolve().is_relative_to(WT), T.__file__
    t = T.load(s)
    names = lambda rows: ";".join(t.plans[r] for r in rows)  # noqa: E731
    rows = []
    for f in CONFIG["budgets"]:   # as run_ours.py, for this seed only
        r = agentqo(t, int(f * t.P * t.Q), seed)
        rows.append(["agentqo", s, seed, f, "", r["evals"], repr(r["usd"]), names(r["rows"]), "budget",
                     ";".join(repr(x) for x in r["est"])])
    E = natural_budget(t)
    r = agentqo(t, E, seed)
    rows.append(["agentqo", s, seed, "natural", "", r["evals"], repr(r["usd"]), names(r["rows"]), f"natural budget {E}",
                 ";".join(repr(x) for x in r["est"])])
    with open(out, "w", newline="") as fh:
        csv.writer(fh).writerows([COLS] + rows)


def worktree():
    if not WT.exists():
        subprocess.run(["git", "worktree", "add", "--detach", str(WT), COMMIT], cwd=ROOT, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=WT, capture_output=True, text=True, check=True).stdout.strip()
    full = subprocess.run(["git", "rev-parse", COMMIT], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=WT, capture_output=True, text=True, check=True).stdout
    assert head == full and not dirty, (head, dirty)
    return full


def maxrss_gib(ru):
    return ru.ru_maxrss / (1024 ** 3 if sys.platform == "darwin" else 1024 ** 2)


def run_all(only=None, out_dir=OUT):
    full = worktree()
    linux = sys.platform.startswith("linux")
    host = subprocess.run(["bash", "-c", "echo host=$(hostname) cpu=$(lscpu | sed -n 's/^Model name: *//p' | tr ' ' _) "
                           "ram_gib=$(awk '/MemTotal/{printf \"%.1f\", $2/1048576}' /proc/meminfo)" if linux else
                           "echo host=$(hostname) cpu=$(sysctl -n machdep.cpu.brand_string | tr ' ' _) "
                           "ram_gib=$(($(sysctl -n hw.memsize) / 1073741824))"], capture_output=True, text=True).stdout.strip()
    jf = out_dir / "jobs.csv"
    out_dir.mkdir(parents=True, exist_ok=True)
    new = not jf.exists()
    with jf.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["setting", "seed", "status", "cpu_s", "wall_s", "peak_wait4_gb", "host", "frozen_commit",
                        "runner_commit"])
        rc_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        for s in (SETTINGS if not only else [only.split(":")[0]]):
            for seed in range(20):
                if only and only != f"{s}:{seed}":
                    continue
                out = out_dir / s / f"s{seed}.csv"
                if out.exists():
                    continue
                out.parent.mkdir(parents=True, exist_ok=True)
                part, logf = out.with_suffix(".part"), out.with_suffix(".log")

                def pre():
                    resource.setrlimit(resource.RLIMIT_CPU, (CAP_S, CAP_S + 60))
                    if linux:
                        with open("/proc/self/oom_score_adj", "w") as o:
                            o.write("1000")
                t0 = time.time()
                with logf.open("w") as err:
                    err.write(f"# HOST {host} frozen={full} runner={rc_commit}\n")
                    err.flush()
                    p = subprocess.Popen([sys.executable, __file__, "job", s, str(seed), "--out", str(part)], cwd=ROOT,
                                         stdout=err, stderr=err, preexec_fn=pre)
                    _, st, ru = os.wait4(p.pid, 0)
                    pk = maxrss_gib(ru)
                    err.write(f"# PEAK_WAIT4_GB {pk:.3f} (ru_maxrss of os.wait4)\n")
                rc = os.waitstatus_to_exitcode(st)
                status = "ok" if rc == 0 else ("time cap" if rc == -24 else f"exit {rc}")
                if rc == 0:
                    part.rename(out)
                w.writerow([s, seed, status, round(ru.ru_utime + ru.ru_stime, 1), round(time.time() - t0, 1), f"{pk:.3f}",
                            host, full, rc_commit])
                fh.flush()
                print(s, seed, status, round(ru.ru_utime + ru.ru_stime, 1), f"{pk:.3f} GiB", flush=True)


def report():
    mac = {}
    for s in SETTINGS:
        lines = (ROOT / "results/v2/B/raw/agentqo" / f"{s}.csv").read_text().splitlines()
        for ln in lines[1:]:
            mac.setdefault((s, ln.split(",")[2]), []).append(ln)
    rows = []
    for j in csv.DictReader((OUT / "jobs.csv").open()):   # the node's jobs.csv, synced with the outputs
        s, seed = j["setting"], j["seed"]
        logf = ROOT / "third_party/.work/node_logs/agentqo_peak" / s / f"s{seed}.log"   # synced job logs (sync_from_node.sh)
        peak = [ln.split()[2] for ln in logf.read_text().splitlines() if ln.startswith("# PEAK_RSS_GB")]
        out = OUT / s / f"s{seed}.csv"
        node = out.read_text().splitlines()[1:] if out.exists() else None
        rows.append([s, seed, j["peak_wait4_gb"], peak[-1] if peak else "", j["cpu_s"], j["status"],
                     "" if node is None else node == mac[(s, seed)]])
    dst = ROOT / "results/v2/B/compute/agentqo_peak_mem.csv"
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", newline="") as fh:
        csv.writer(fh).writerows([["setting", "seed", "peak_wait4_gb", "peak_governor_gb", "cpu_s", "status", "rows_identical_to_mac"]] + rows)
    print(f"{len(rows)} jobs; identical {sum(r[6] is True for r in rows)}; peak_wait4 GiB max "
          f"{max(float(r[2]) for r in rows):.3f}; governor line in {sum(1 for r in rows if r[3])}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--all-settings" in a:   # fairness log 154: every setting (the 60 jobs of entry 136 exist and are skipped)
        SETTINGS = sorted(p.stem for p in (ROOT / "results/v2/B/raw/agentqo").glob("*.csv"))
    if a[0] == "job":
        job(a[1], int(a[2]), a[a.index("--out") + 1])
    elif a[0] == "all":
        run_all(next((x for x in a[1:] if ":" in x), None),
                Path(a[a.index("--out-dir") + 1]) if "--out-dir" in a else OUT)
    else:
        report()

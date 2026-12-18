"""Node reruns of every registered row produced on the Mac (fairness log 146-148). Node only.

    python scripts/baselines/node_rerun.py batch PHASE TIER JOBS [--alone]   # phase a|b|d, tier short|long (plan.csv)
    python scripts/baselines/node_rerun.py ours JOBS               # phase c: run_ours.py, every setting
    python scripts/baselines/node_rerun.py check138                # phase c driver check (fairness log 150)
    python scripts/baselines/node_rerun.py compare                 # node file vs the Mac file it replaced

batch: moves each selected job's Mac files (raw_parts <job>.csv and .log) to third_party/.work/superseded/mac_registered/
(same path below third_party/.work), then runs exactly those jobs through run_baselines.py (same environment, RLIMIT_CPU
1 hour, OOM priority, host rows), JOBS at a time, method by method.
ours: moves results/v2/B/raw/{agentqo,ref_*}/<setting>.csv to superseded/mac_registered/results/..., then runs the
registered run_ours.py (AgentQO and the fixed references; agentqo_method.py and refs.py as at 680d17b7e) for every
setting, one process per setting under RLIMIT_CPU 1 hour.
compare: byte-identical / within 1e-9 / differs (equivalence_check.same, entry 88's rule) -> results/v2/B/node_rerun/
compare.csv and summary.md, for the appendix only (the paper uses the node rows).
"""
import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import equivalence_check as E  # noqa: E402  (sets the single-thread variables before numpy loads)

ROOT = E.ROOT
W = ROOT / "third_party/.work"
MACREG = W / "superseded/mac_registered"
D = ROOT / "results/v2/B/node_rerun"
PLAN = D / "plan.csv"
OURS = ["agentqo", "ref_random_search", "ref_structural", "ref_all_small", "ref_all_large"]


def move(src, base):
    dst = MACREG / src.relative_to(base)
    if src.exists() and not dst.exists():   # dst exists: the Mac file was moved already; src is then the node's output
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)


def batch(phase, tier, n, extra=()):
    import run_baselines as rb
    want = {(r["family"], r["method"], r["setting"], r["job"]) for r in csv.DictReader(PLAN.open())
            if r["phase"] == phase and r["tier"] == tier}
    for fam, m, s, k in sorted(want):
        for ext in (".csv", ".log"):
            move(rb.PARTS / fam / m / s / f"{k}{ext}", W)
    orig = rb.jobs
    rb.jobs = lambda *a, **kw: sorted((j for j in orig(*a, **kw) if j[:4] in want), key=lambda j: j[:2])
    sys.argv = ["run_baselines.py", "--families", *sorted({w[0] for w in want}), "--jobs", str(n), *extra]   # --alone: pairs listed in
    # _big_machine_queue.txt are otherwise skipped by the runner (fairness log 153)
    print(f"node_rerun batch {phase} {tier}: {len(want)} jobs, {n} at a time", flush=True)
    rb.main()


def ours(n):
    import run_baselines as rb
    import run_ours
    settings = sorted(p.stem for p in (E.RAW / "agentqo").glob("*.csv")) or \
        sorted(p.stem for p in (MACREG / "results/v2/B/raw/agentqo").glob("*.csv"))
    for m in OURS:
        for s in settings:
            move(E.RAW / m / f"{s}.csv", ROOT)
    head = rb.subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    with (D / "ours_host.txt").open("a") as fh:
        print(time.strftime("%Y-%m-%dT%H:%M:%S"), " ".join(f"{k}={str(v).replace(' ', '_')}" for k, v in rb.host_info().items()),
              f"commit={head}", file=fh)
    with ProcessPoolExecutor(n, initializer=E._cap, max_tasks_per_child=1) as ex:
        for s in ex.map(run_ours.one, settings):
            print("ours done", s, flush=True)


def check138():
    """Phase c's AgentQO rows on the three large tables vs the entry-138 node rows (agentqo_peak/<s>/s<seed>.csv): every
    (setting, seed) must match byte for byte (rows in order, without the header). Exit 1 on any difference."""
    bad, n = [], 0
    for s in ["complex_q15_7", "math_tiers", "x3_cross_family"]:
        new = {}
        for ln in (E.RAW / "agentqo" / f"{s}.csv").read_text().splitlines()[1:]:
            new.setdefault(ln.split(",")[2], []).append(ln)
        for seed in range(20):
            n += 1
            old = (W / "agentqo_peak" / s / f"s{seed}.csv").read_text().splitlines()[1:]
            if new.get(str(seed)) != old:
                bad.append(f"{s} s{seed}")
    msg = f"check138: {n - len(bad)}/{n} (setting, seed) byte-identical to the entry-138 node rows" + \
          (f"; DIFFER: {', '.join(bad)}" if bad else "")
    (D / "check138.txt").write_text(msg + "\n")
    print(msg)
    sys.exit(1 if bad else 0)


def compare():
    last = {}
    for r in csv.DictReader((E.RAW / "_jobs.csv").open()):
        last[(r["family"], r["method"], r["setting"], r["job"])] = r["status"]
    out = []
    for r in csv.DictReader(PLAN.open()):
        k = (r["family"], r["method"], r["setting"], r["job"])
        rel = Path("raw_parts", *k[:3], f"{k[3]}.csv")
        st = last.get(k, "not run")
        v, d = ("capped", "node job hit the time cap") if st == "time cap" else E.same(MACREG / rel, W / rel)
        out.append([*k, r["phase"], st, v, d])
    for m in OURS:
        for f in sorted((MACREG / "results/v2/B/raw" / m).glob("*.csv")):
            v, d = E.same(f, E.RAW / m / f.name)
            out.append(["agentqo", m, f.stem, "all", "c", "ok" if (E.RAW / m / f.name).exists() else "not run", v, d])
    with (D / "compare.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "method", "setting", "job", "phase", "node_status", "verdict", "detail"])
        w.writerows(out)
    by = {}
    for r in out:
        by.setdefault((r[0], r[1]), []).append(r[6])
    L = ["| family | method | rerun | identical | within 1e-9 | differs | capped | missing |", "|---|---|---|---|---|---|---|---|"]
    for (fam, m), vs in sorted(by.items()):
        L.append(f"| {fam} | {m} | {len(vs)} | {vs.count('identical')} | {vs.count('within 1e-9')} | {vs.count('MISMATCH')} | "
                 f"{vs.count('capped')} | {vs.count('missing')} |")
    (D / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    a = sys.argv[1:]
    {"batch": lambda: batch(a[1], a[2], int(a[3]), a[4:]), "ours": lambda: ours(int(a[1])), "compare": compare, "check138": check138}[a[0]]()

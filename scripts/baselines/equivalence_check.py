"""Cross-machine equivalence check (Mac -> Chameleon node; fairness log 88). Three steps:

    python scripts/baselines/equivalence_check.py draw              # Mac, BEFORE any node run: fixes the sample
    python scripts/baselines/equivalence_check.py run --jobs 92     # node: reruns exactly the sampled jobs
    python scripts/baselines/equivalence_check.py compare           # Mac files vs node files, per-method decision

Sample (seeded, stratified): for every method with finished Mac jobs, 3 jobs on 3 different settings, distinct seeds
where possible (and distinct eps for the SCOPE-repo methods); every job covers all its budgets. AgentQO and the fixed
references: 3 settings (one run_ours job per setting holds all seeds and budgets). Split confirmation (both arms): 3
(setting, seed) jobs. Node outputs go to results/v2/B/equivalence/node/ only, never into the real results.
Batch jobs run through run_baselines.py itself (same RLIMIT_CPU, single-threaded env, host rows); AgentQO and the split
arms run single-threaded under the same 1-hour RLIMIT_CPU.
Match rule (fixed before any run): byte-identical, or the same header, the same number of rows, every non-numeric field
identical (picks, plans, stop) and every numeric field within 1e-9 (absolute). A method keeps its Mac results only if
every sampled job matches; one mismatch -> all its jobs rerun on the node.
"""
from __future__ import annotations

import os

for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_k] = "1"   # before numpy is imported (run_ours / split jobs run in this process family)

import argparse  # noqa: E402
import csv  # noqa: E402
import random  # noqa: E402
import resource  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "baselines"))
sys.path.insert(0, str(ROOT / "scripts" / "split_confirmation"))
EQ = ROOT / "results" / "v2" / "B" / "equivalence"
SAMPLE = EQ / "sample.csv"
NODE = EQ / "node"
PARTS = ROOT / "third_party" / ".work" / "raw_parts"
RAW = ROOT / "results" / "v2" / "B" / "raw"
SPLIT = ROOT / "results" / "split_confirmation" / "raw_parts"
OURS = ["agentqo", "ref_random_search", "ref_structural", "ref_all_small", "ref_all_large"]
DRAW_SEED = 20261212
TOL = 1e-9
CAP_S = 3600


def finished_batch_jobs():
    """{(family, method): [(setting, key)]}: a CSV in raw_parts and last _jobs.csv status ok."""
    last = {}
    for r in csv.DictReader((RAW / "_jobs.csv").open()):
        last[(r["family"], r["method"], r["setting"], r["job"])] = r["status"]
    out = {}
    for f in sorted(PARTS.glob("*/*/*/*.csv")):
        fam, m, s, key = f.parts[-4], f.parts[-3], f.parts[-2], f.stem
        if last.get((fam, m, s, key)) == "ok":
            out.setdefault((fam, m), []).append((s, key))
    return out


def draw():
    assert not SAMPLE.exists(), f"{SAMPLE} exists: the sample is fixed once"
    rng = random.Random(DRAW_SEED)
    rows = []
    for (fam, m), jobs in sorted(finished_batch_jobs().items()):
        settings = sorted({s for s, _ in jobs})
        used_seeds, used_eps = set(), set()
        for s in rng.sample(settings, min(3, len(settings))):
            keys = sorted(k for ss, k in jobs if ss == s)
            seed = lambda k: k.split("_")[0]  # noqa: E731
            eps = lambda k: k.split("_e")[1] if "_e" in k else ""  # noqa: E731
            fresh = [k for k in keys if seed(k) not in used_seeds and eps(k) not in used_eps] or \
                    [k for k in keys if seed(k) not in used_seeds] or keys
            k = rng.choice(fresh)
            used_seeds.add(seed(k)); used_eps.add(eps(k)) if eps(k) else None  # noqa: E702
            rows.append(["batch", fam, m, s, k])
    ours = sorted(p.stem for p in (RAW / "agentqo").glob("*.csv"))
    rows += [["ours", "agentqo", "agentqo+refs", s, "all"] for s in rng.sample(ours, 3)]
    split_jobs = sorted((p.parent.name, p.stem) for p in SPLIT.glob("*/s*.csv") if not p.stem.endswith("_bias"))
    split_settings = sorted({s for s, _ in split_jobs})
    used = set()
    for s in rng.sample(split_settings, 3):
        k = rng.choice([k for ss, k in split_jobs if ss == s and k not in used] or [k for ss, k in split_jobs if ss == s])
        used.add(k)
        rows.append(["split", "split_confirmation", "AQ-full+AQ-split", s, k])
    EQ.mkdir(parents=True, exist_ok=True)
    with SAMPLE.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["kind", "family", "method", "setting", "key"])
        w.writerows(rows)
    print(f"{len(rows)} jobs -> {SAMPLE} (draw seed {DRAW_SEED})")


def sample():
    return list(csv.DictReader(SAMPLE.open()))


def _cap():
    resource.setrlimit(resource.RLIMIT_CPU, (CAP_S, CAP_S + 60))


def _ours(s):
    import run_ours
    run_ours.RAW = NODE / "raw"
    return run_ours.one(s)


def _split(s, key):
    import run as SR
    import agentqo.split_confirm as SC
    SR.OUT = NODE / "split"
    rows, brows = SR.job(s, int(key[1:]), SC.load_eval(s))
    (SR.OUT / s).mkdir(parents=True, exist_ok=True)
    SR.write(SR.OUT / s / f"{key}_bias.csv", SR.BCOLS, brows)
    SR.write(SR.OUT / s / f"{key}.csv", SR.COLS, rows)
    return s, key


def run(n_jobs):
    import run_baselines as rb
    jobs = sample()
    want = {(j["family"], j["method"], j["setting"], j["key"]) for j in jobs if j["kind"] == "batch"}
    NODE.mkdir(parents=True, exist_ok=True)
    (NODE / "mode").write_text("full\n")
    orig = rb.jobs
    rb.jobs = lambda *a, **k: [j for j in orig(*a, **k) if j[:4] in want]
    for k, v in dict(PARTS=NODE / "raw_parts", RAW=NODE / "raw", MODE_F=NODE / "mode", HOLD_F=NODE / "hold",
                     ALONE_F=NODE / "no_queue.txt", SEC=NODE / "secondary").items():
        setattr(rb, k, v)
    with ProcessPoolExecutor(min(n_jobs, 6), initializer=_cap, max_tasks_per_child=1) as ex:  # one CPU cap per job   # AgentQO and split: small, alongside the batch
        futs = [ex.submit(_ours, j["setting"]) for j in jobs if j["kind"] == "ours"]
        futs += [ex.submit(_split, j["setting"], j["key"]) for j in jobs if j["kind"] == "split"]
        sys.argv = ["run_baselines.py", "--families", *sorted({f for f, *_ in want}), "--jobs", str(n_jobs)]
        rb.main()
        for f in futs:
            print("done", f.result(), flush=True)


def _num(x):
    try:
        return float(x)
    except ValueError:
        return None


def same(a: Path, b: Path):
    """(verdict, detail): identical | within 1e-9 | MISMATCH | missing."""
    if not a.exists() or not b.exists():
        return "missing", f"mac={a.exists()} node={b.exists()}"
    if a.read_bytes() == b.read_bytes():
        return "identical", ""
    ra, rb_ = list(csv.reader(a.open())), list(csv.reader(b.open()))
    if ra[:1] != rb_[:1] or len(ra) != len(rb_):
        return "MISMATCH", f"header or rows differ ({len(ra)} vs {len(rb_)})"
    worst, where = 0.0, ""
    for i, (x, y) in enumerate(zip(ra[1:], rb_[1:]), 1):
        for c, (u, v) in enumerate(zip(x, y)):
            if u == v:
                continue
            parts_u, parts_v = u.split(";"), v.split(";")   # est columns hold ';'-joined numbers
            nu, nv = [_num(p) for p in parts_u], [_num(p) for p in parts_v]
            if len(nu) != len(nv) or None in nu or None in nv:
                return "MISMATCH", f"row {i} col {ra[0][c]}: {u[:60]!r} vs {v[:60]!r}"
            d = max(abs(p - q) for p, q in zip(nu, nv))
            if d > worst:
                worst, where = d, f"row {i} col {ra[0][c]}"
    return ("within 1e-9", f"max abs diff {worst:.3g} at {where}") if worst <= TOL else \
           ("MISMATCH", f"max abs diff {worst:.3g} at {where}")


def compare():
    out = []
    for j in sample():
        s, k = j["setting"], j["key"]
        if j["kind"] == "batch":
            pairs = [(j["method"], PARTS / j["family"] / j["method"] / s / f"{k}.csv",
                      NODE / "raw_parts" / j["family"] / j["method"] / s / f"{k}.csv")]
        elif j["kind"] == "ours":
            pairs = [(m, RAW / m / f"{s}.csv", NODE / "raw" / m / f"{s}.csv") for m in OURS]
        else:
            pairs = [("split_confirmation", SPLIT / s / f"{k}{x}.csv", NODE / "split" / s / f"{k}{x}.csv")
                     for x in ("", "_bias")]
        for m, a, b in pairs:
            v, d = same(a, b)
            out.append([j["family"], m, s, k, a.name, v, d])
    with (EQ / "compare.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "method", "setting", "key", "file", "verdict", "detail"])
        w.writerows(out)
    by = {}
    for fam, m, *_, v, _d in out:
        by.setdefault((fam, m), []).append(v)
    lines = ["| family | method | files | identical | within 1e-9 | mismatch | missing | decision |", "|---|---|---|---|---|---|---|---|"]
    for (fam, m), vs in sorted(by.items()):
        bad = any(v in ("MISMATCH", "missing") for v in vs)
        dec = "rerun ALL its jobs on the node" if bad else "keep Mac results; node runs the rest"
        if any(v == "missing" for v in vs) and not any(v == "MISMATCH" for v in vs):
            dec = "INCOMPLETE (node output missing)"
        lines.append(f"| {fam} | {m} | {len(vs)} | {vs.count('identical')} | {vs.count('within 1e-9')} | "
                     f"{vs.count('MISMATCH')} | {vs.count('missing')} | {dec} |")
    (EQ / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["draw", "run", "compare"])
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    {"draw": draw, "compare": compare}.get(a.step, lambda: run(a.jobs))()

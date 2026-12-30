"""Equivalence of the node of 2026-12-29 (c06-14) with the registered outputs (fairness log 216). Reuses the unedited
equivalence_check.py, agentqo.latsim.predict and scripts/v2/deploy_cost_v2.py; writes only below
results/v2/B/equivalence/node_c06-14/ and third_party/.work/equiv_c0614/.

    python scripts/baselines/equivalence_newnode.py draw            # Mac, once, committed BEFORE any node run
    python scripts/baselines/equivalence_newnode.py batch|latsim|dep2   # node, independent, may run at the same time
    python scripts/baselines/equivalence_newnode.py compare         # node: byte comparison, exit 1 on any difference
"""
import csv
import hashlib
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import equivalence_check as E   # sets the single-thread variables before numpy

ROOT = E.ROOT
OUT = ROOT / "results/v2/B/equivalence/node_c06-14"
WORK = ROOT / "third_party/.work/equiv_c0614"
E.EQ, E.SAMPLE, E.NODE = OUT, OUT / "sample.csv", OUT / "node"
SEED = 20261229
N = {("agentopt", "cc_gittins"): 2, ("agentopt", "cc_gittins_3d"): 2, ("scope", "SCOPEOptimizer"): 3,
     ("malbo", "botorch_qlogehvi"): 2, ("llmselector", "official_no_diagnoser"): 2}
LARGE = {"math_tiers", "x3_cross_family", "complex_q15_7"}   # cc_gittins_3d reaches the 1-hour cap there: not sampled
LATSIM_TAG, LATSIM_SETTING = "latsim-frozen-20261117T133315Z", "math_q15_7"
DEP2_COMMIT = "85a3d83bfadd88540cb9d2c2cd2bbe996e8cb6da"     # the commit in the registered outputs' header
DEP2_FILES = ["deployments.csv", "tests.csv", "methods.csv", "per_cell.csv", "excluded_cells.csv", "crashes.txt",
              "DEPLOY2_20261219.md"]


def draw():
    assert not E.SAMPLE.exists(), "the sample is fixed once"
    rng, rows, jobs = random.Random(SEED), [], E.finished_batch_jobs()
    for (fam, m), n in N.items():
        js = [j for j in jobs[(fam, m)] if not (m == "cc_gittins_3d" and j[0] in LARGE)]
        for s in rng.sample(sorted({s for s, _ in js}), n):
            rows.append(["batch", fam, m, s, rng.choice(sorted(k for ss, k in js if ss == s))])
    ours = sorted(p.stem for p in (E.RAW / "agentqo").glob("*.csv"))
    rows += [["ours", "agentqo", "agentqo+refs", s, "all"] for s in rng.sample(ours, 4)]
    OUT.mkdir(parents=True, exist_ok=True)
    with E.SAMPLE.open("w", newline="") as fh:
        csv.writer(fh).writerows([["kind", "family", "method", "setting", "key"], *rows])
    print(E.SAMPLE.read_text())


def worktree(name, commit):
    w = WORK / name
    if not w.exists():
        subprocess.run(["git", "worktree", "add", "--detach", str(w), commit], cwd=ROOT, check=True)
    return w


def run_in(w, args):
    env = dict(os.environ, PYTHONPATH=str(w))
    subprocess.run([sys.executable, *args], cwd=w, env=env, check=True)


def latsim():
    """Code at the frozen tag, the registered params.json, one setting; all placements and K."""
    w = worktree("latsim", LATSIM_TAG)
    run_in(w, ["-c", f"""
import json
from agentqo.latsim import predict as P
from agentqo.latsim.baselines import baselines
rows = P.predict_all("results/v2", json.load(open("results/latsim/params.json")), settings=["{LATSIM_SETTING}"])
base = {{(b["setting"], b["plan"], b["placement"], b["k"]): b for b in baselines("results/v2", "{LATSIM_SETTING}")}}
empty = {{"h3c_p50": "", "h3c_p95": "", "mean_sum_p50": "", "mean_sum_p95": ""}}
for r in rows:
    b = base.get((r["setting"], r["plan"], r["placement"], r["k"]), empty)
    r.update({{k: b[k] for k in empty}})
P.write_csv("{OUT}/latsim_{LATSIM_SETTING}.csv", rows)
print(len(rows), "predictions")
"""])


def dep2():
    w = worktree("dep2", DEP2_COMMIT)
    for p in ("results/v2/deploy2/reruns", "results/v2/deploy2/check_reruns.csv", "third_party/.work/matrices"):
        if not (w / p).exists():
            (w / p).parent.mkdir(parents=True, exist_ok=True)
            (w / p).symlink_to(ROOT / p)
    run_in(w, ["scripts/v2/deploy_cost_v2.py"])


def body(p: Path) -> bytes:
    """File without its run-identity text: the 'host=... commit=... tag=...' line and the report's 'Run <time>.'."""
    t = re.sub(rb"(?m)^(# )?host=.*\n", b"", p.read_bytes())
    return re.sub(rb"Run \d{4}-\d\d-\d\d \d\d:\d\d:\d\d \w+\.", b"Run.", t)


def compare():
    rows = []
    for j in E.sample():
        s, k = j["setting"], j["key"]
        pairs = [(m, E.RAW / m / f"{s}.csv", E.NODE / "raw" / m / f"{s}.csv") for m in E.OURS] if j["kind"] == "ours" else \
            [(j["method"], *(b / j["family"] / j["method"] / s / f"{k}.csv" for b in (E.PARTS, E.NODE / "raw_parts")))]
        rows += [[m, s, k, a, b, *E.same(a, b)] for m, a, b in pairs]
    reg = (ROOT / "results/latsim/predictions.csv").read_bytes().splitlines(keepends=True)
    want = WORK / "latsim_registered_rows.csv"
    want.write_bytes(b"".join([reg[0]] + [x for x in reg if x.startswith(LATSIM_SETTING.encode() + b",")]))
    got = OUT / f"latsim_{LATSIM_SETTING}.csv"
    rows.append(["latsim frozen", LATSIM_SETTING, f"{len(want.read_bytes().splitlines()) - 1} rows", want, got, *E.same(want, got)])
    d = WORK / "dep2/results/v2/deploy2"
    new = {"DEPLOY2_20261219.md": max((p.name for p in d.glob("DEPLOY2_*.md")), default="missing.md")}
    for f in DEP2_FILES:
        a, b = ROOT / "results/v2/deploy2" / f, d / new.get(f, f)
        v = "missing" if not (a.exists() and b.exists()) else "identical" if body(a) == body(b) else "MISMATCH"
        rows.append(["DEP2 scoring", f, "without host/run-time line", a, b, v, ""])
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""  # noqa: E731
    with (OUT / "compare.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["what", "setting", "job", "verdict", "detail", "sha_registered", "sha_node"])
        w.writerows([m, s, k, v, det, sha(a), sha(b)] for m, s, k, a, b, v, det in rows)
    for r in rows:
        print(f"{r[5]:12} {r[0]} {r[1]} {r[2]} {r[6]}")
    bad = sum(r[5] != "identical" for r in rows)
    print(f"{len(rows)} files, {len(rows) - bad} byte-identical, {bad} not")
    sys.exit(bool(bad))


if __name__ == "__main__":
    {"draw": draw, "batch": lambda: E.run(20), "latsim": latsim, "dep2": dep2, "compare": compare}[sys.argv[1]]()

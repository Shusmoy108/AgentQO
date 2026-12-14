#!/usr/bin/env python3
"""S4b (prereg/s4b_plan_latsim_v1.md, tag prereg-s4b-v1): plan search with latsim placement.

The search code is the exploratory commit 5572a92e, checked out as a git worktree (third_party/.work/s4b_wt) and
imported from there; nothing of it is edited. Two stages:
    python3 scripts/search/s4b.py repro [--workers 2]   # gate: job_s4_redesign must reproduce its CSV bit for bit
    python3 scripts/search/s4b.py run   [--workers 2]   # refuses to run unless the gate passed
Outputs: results/search/s4b/ (repro.txt, runs.csv, S4B.md).
"""
from __future__ import annotations

import argparse
import csv
import glob
import io
import math
import os
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
REPO = Path(__file__).resolve().parents[2]
WT = REPO / "third_party" / ".work" / "s4b_wt"
COMMIT = "5572a92e388d63d1449fa6a64cf50db40ed1966a"
REV1 = "latsim-rev1-20261117T134155Z"
OUT = REPO / "results" / "search" / "s4b"
PRIMARY = ["math_q15_7", "hotpot_q15_7", "math_granite", "math_phi"]
LOADS = [4, 8, 32]
SEEDS = range(30)

if not WT.exists():
    subprocess.run(["git", "-C", str(REPO), "worktree", "add", "--detach", str(WT), COMMIT], check=True)
head = subprocess.run(["git", "-C", str(WT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
assert head == COMMIT, head
dirty = subprocess.run(["git", "-C", str(WT), "status", "--porcelain", "agentqo", "scripts"], capture_output=True, text=True).stdout
assert not dirty, dirty
sys.path.insert(0, str(WT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import agentqo.search.ground_truth as GT  # noqa: E402
from agentqo.search.ground_truth import PLACEMENTS, SETTINGS, hv3, load_setting, pareto_mask  # noqa: E402
from agentqo.search.metrics import BUDGET_FRACS, budget_for, true_hv3  # noqa: E402
from agentqo.search.methods import METHODS_3D, run_s4_plans_only, run_surrogate_search  # noqa: E402
from agentqo.search.surrogates import label_terms  # noqa: E402
import scripts.search.exploratory as EX  # noqa: E402
from scripts.search.summarize import TAU, ci  # noqa: E402

assert Path(GT.__file__).is_relative_to(WT) and Path(EX.__file__).is_relative_to(WT), "must import the commit's code"


# ------------------------------------------------------------------ gate
def repro(workers):
    chunks = [list(range(k, min(k + 5, 30))) for k in range(0, 30, 5)]   # exploratory.main's chunks (--seeds 30)
    with Pool(workers) as pool:
        d = pd.DataFrame([r for rs in pool.map(EX.job_s4_redesign, [(n, c) for n in SETTINGS for c in chunks]) for r in rs])
    got = d.to_csv(index=False).encode()
    ref = (WT / "results" / "search" / "exploratory" / "s4_redesign_plans_only.csv").read_bytes()
    ok = got == ref
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "repro_s4_redesign_plans_only.csv").write_bytes(got)
    (OUT / "repro.txt").write_text(f"{'PASS' if ok else 'FAIL'}: job_s4_redesign at {COMMIT} vs "
                                   f"results/search/exploratory/s4_redesign_plans_only.csv: {len(got)} vs {len(ref)} bytes, "
                                   f"{'identical' if ok else 'NOT identical'}\n")
    print((OUT / "repro.txt").read_text(), end="")
    return ok


# ------------------------------------------------------------------ truth
def x1b():
    """(setting, plan, placement, K) -> X1b p95, mean of its repeats (superseded runs left out)."""
    v = {}
    for f in glob.glob(str(REPO / "results/v2/X1b*/*/*/placement_summary.csv")):
        if "superseded" in f:
            continue
        s = Path(f).parts[-3]
        for r in csv.DictReader(open(f)):
            if r["placement"] in PLACEMENTS and int(r["k"]) in LOADS:
                v.setdefault((s, r["plan"], r["placement"], int(r["k"])), []).append(float(r["p95_s"]))
    return {k: float(np.mean(x)) for k, x in v.items()}


def rev1():
    txt = subprocess.run(["git", "-C", str(REPO), "show", f"{REV1}:results/latsim/rev1/predictions.csv"],
                         check=True, capture_output=True, text=True).stdout
    return {(r["setting"], r["plan"], r["placement"], int(r["k"])): float(r["pred_p95"])
            for r in csv.DictReader(io.StringIO(txt)) if int(r["k"]) in LOADS}


def primary_truth(s, K, meas, pred):
    """Latency of every (plan, placement) point, rows [separate plans..., shared plans...], and a timed flag."""
    lat, timed = [], []
    for pl in PLACEMENTS:
        for n in s.names:
            k = (s.name, n, pl, K)
            lat.append(meas.get(k, pred[k]))
            timed.append(k in meas)
    return np.array(lat), np.array(timed)


# ------------------------------------------------------------------ runs and scores
def arms(s, b, seed, t):
    P = run_surrogate_search(s, b, np.random.default_rng(seed), "pairwise_corrected_m3", terms=t).rows
    J = list(dict.fromkeys(r for r, _ in METHODS_3D["joint_nsga2_pairwise_m3"](s, b, np.random.default_rng(seed), terms=t).items))
    L = run_s4_plans_only(s, b, np.random.default_rng(seed), "joint", terms=t)
    return {"P": list(P), "J": J, "L": list(L)}


def job(args):
    name, seeds, meas, pred = args
    s = load_setting(name)
    t = label_terms(s)
    acc2, cost2 = np.r_[s.acc, s.acc], np.r_[s.cost, s.cost]
    lat16 = np.r_[s.latency["separate"], s.latency["shared"]]
    full16 = true_hv3(s)
    prim = {K: primary_truth(s, K, meas, pred) for K in LOADS} if name in PRIMARY else {}
    out = []
    for b in sorted({budget_for(s.size, f) for f in BUDGET_FRACS}):
        for seed in seeds:
            for arm, rows in arms(s, b, seed, t).items():
                idx = np.r_[rows, np.array(rows, dtype=int) + s.size]
                base = {"setting": name, "B": b, "seed": seed, "arm": arm, "plans": len(rows)}
                out.append({**base, "K": 16, "truth": "S4 (X1 + latsim frozen)",
                            "hv3": hv3(acc2[idx], cost2[idx], lat16[idx], cost2.max(), lat16.max()) / full16})
                for K, (lat, timed) in prim.items():
                    full = hv3(acc2, cost2, lat, cost2.max(), lat.max())
                    m = timed[idx]
                    tf = hv3(acc2[timed], cost2[timed], lat[timed], cost2[timed].max(), lat[timed].max())
                    front = pareto_mask(np.c_[cost2[idx], lat[idx], -acc2[idx]])
                    out.append({**base, "K": K, "truth": "partly simulated (X1b + latsim rev1)",
                                "hv3": hv3(acc2[idx], cost2[idx], lat[idx], cost2.max(), lat.max()) / full,
                                "hv3_timed_only": hv3(acc2[idx][m], cost2[idx][m], lat[idx][m], cost2[timed].max(),
                                                      lat[timed].max()) / tf if m.any() else 0.0,
                                "front_timed_frac": float(m[front].mean())})
    return out


def sign_p(w, l):
    n, k = w + l, min(w, l)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def wtl(d, metric, a, b):
    """Per distinct cell (setting, K, B): WIN / TIE / LOSS of a vs b, the S4 rule (tau and the 95% t CI over seeds)."""
    res = {}
    for key, g in d.groupby(["setting", "K", "B"]):
        x = g[g.arm == a].set_index("seed")[metric]
        y = g[g.arm == b].set_index("seed")[metric]
        dd = (x - y).dropna()
        lo, hi = ci(dd)
        res[key] = "W" if dd.mean() > TAU and lo > 0 else "L" if dd.mean() < -TAU and hi < 0 else "T"
    return res


def count(res, dup=None):
    c = {"W": 0, "T": 0, "L": 0}
    for k, v in res.items():
        c[v] += dup[k] if dup else 1
    return c


def report(d):
    sizes = {n: load_setting(n, with_latency=False).size for n in SETTINGS}
    dup = {}   # distinct cell -> how many of the 5 budget fractions round to its B (the S4-style 60/55-cell count)
    for n, P in sizes.items():
        for f in BUDGET_FRACS:
            for K in [16] + LOADS:
                dup[(n, K, budget_for(P, f))] = dup.get((n, K, budget_for(P, f)), 0) + 1
    L = ["# S4b results (prereg/s4b_plan_latsim_v1.md, tag prereg-s4b-v1)\n",
         f"Search code: commit {COMMIT} (git worktree, unedited); reproduction gate: {(OUT / 'repro.txt').read_text().strip()}\n",
         "Cells: one per distinct (setting, load K, B); W/T/L by the S4 rule (tau 0.0134, 95% t CI over 30 seeds). "
         "Sign test: two-sided exact, on the non-tied distinct cells. The 60-cell (55-cell for K = 16) count is the "
         "S4-style count, includes duplicates, for comparability only. Cells at different loads score the same search "
         "runs, so they are not independent; the sign test over cells is approximate; read the verdict with the "
         "per-setting W/T/L.\n"]
    prim = d[d.truth.str.startswith("partly")]
    allk = pd.concat([d[d.truth.str.startswith("S4")], prim])
    for title, data, metric, primary in [
            ("PRIMARY data (X1b loads, partly simulated truth)", prim, "hv3", True),
            ("Secondary, timed only (points X1b timed)", prim, "hv3_timed_only", False),
            ("Secondary, ALL data (not independent of the exploratory result): 11 settings at K = 16 (S4 truth) + PRIMARY",
             allk, "hv3", False)]:
        L += [f"## {title}\n", "| comparison | distinct cells W/T/L | sign test p (non-ties) | verdict | S4-style count W/T/L "
              "(includes duplicates, for comparability only) |", "|---|---|---|---|---|"]
        for a, b, label in [("L", "P", "L vs P (PRIMARY)" if primary else "L vs P"), ("L", "J", "L vs J")]:
            r = wtl(data, metric, a, b)
            c, c60 = count(r), count(r, dup)
            p = sign_p(c["W"], c["L"])
            v = "HOLDS" if c["W"] > c["L"] and p < 0.05 else "NOT HELD"   # the same rule for every comparison
            L.append(f"| {label} | {c['W']}/{c['T']}/{c['L']} | {p:.4f} | {v} | {c60['W']}/{c60['T']}/{c60['L']} |")
        L += ["", "Per setting (distinct cells), L vs P and L vs J:", "", "| setting | L vs P W/T/L | L vs J W/T/L |", "|---|---|---|"]
        rp, rj = wtl(data, metric, "L", "P"), wtl(data, metric, "L", "J")
        for n in sorted({k[0] for k in rp}):
            cp = count({k: v for k, v in rp.items() if k[0] == n})
            cj = count({k: v for k, v in rj.items() if k[0] == n})
            L.append(f"| {n} | {cp['W']}/{cp['T']}/{cp['L']} | {cj['W']}/{cj['T']}/{cj['L']} |")
        L.append("")
    g = prim.groupby(["arm", "K"]).front_timed_frac.mean().unstack(1).round(3)
    L += ["## Fraction of each arm's front (non-dominated scored points, PRIMARY truth) that X1b timed (mean over cells and seeds)\n",
          "| arm | " + " | ".join(f"K = {k}" for k in g.columns) + " |", "|---|" + "---|" * len(g.columns)]
    L += [f"| {a} | " + " | ".join(f"{v:.3f}" for v in g.loc[a]) + " |" for a in g.index]
    (OUT / "S4B.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["repro", "run"])
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.stage == "repro":
        sys.exit(0 if repro(a.workers) else 1)
    if not (OUT / "repro.txt").exists() or not (OUT / "repro.txt").read_text().startswith("PASS"):
        sys.exit("reproduction gate has not passed: run the repro stage first (prereg: no score before it passes)")
    meas, pred = x1b(), rev1()
    for (s, n, pl, K) in meas:
        assert (s, n, pl, K) in pred, ("X1b plan not in the plan space", s, n, pl, K)
    chunks = [list(range(k, min(k + 5, 30))) for k in range(0, 30, 5)]
    with Pool(a.workers) as pool:
        d = pd.DataFrame([r for rs in pool.map(job, [(n, c, meas, pred) for n in SETTINGS for c in chunks]) for r in rs])
    d.to_csv(OUT / "runs.csv", index=False)
    report(d)


if __name__ == "__main__":
    main()

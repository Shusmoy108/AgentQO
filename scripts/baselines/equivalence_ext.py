"""Extended Mac vs node check (fairness log 144; rule fixed before any run). Reuses equivalence_check.py's run and match
rule with its own sample and output folder (results/v2/B/equivalence/ext/).

    python scripts/baselines/equivalence_ext.py draw            # fixes the sample (once)
    python scripts/baselines/equivalence_ext.py run --jobs 8    # node: reruns exactly the sampled jobs, <= 8 at a time
    python scripts/baselines/equivalence_ext.py compare         # registered Mac file vs node file, per job and per method

Sample: for every method whose registered (final, ok) PRIMARY rows include Mac-run jobs (no host row in _jobs_host.csv,
i.e. run before the node), all its Mac-run jobs on complex_q15_7, math_tiers and x3_cross_family with seed 0-4 (every
eps for the SCOPE-repo methods; LLMSelector's per-setting job), plus 10 more of its Mac-run jobs drawn with
random.Random(20261217) (methods in sorted order, one generator). A node job that hits the time cap is "inconclusive".
"""
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import equivalence_check as E  # noqa: E402

EXT = E.EQ / "ext"
E.SAMPLE, E.NODE = EXT / "sample.csv", EXT / "node"
LARGE = {"complex_q15_7", "math_tiers", "x3_cross_family"}
SEED = 20261217


def mac_run():
    hosted = set()
    for r in csv.reader((E.RAW / "_jobs_host.csv").open()):
        if r and r[0] != "family" and r[5] == "agentqo-test":
            hosted.add(tuple(r[:4]))
    return {fm: [(s, k) for s, k in jobs if (*fm, s, k) not in hosted] for fm, jobs in E.finished_batch_jobs().items()}


def draw():
    assert not E.SAMPLE.exists(), f"{E.SAMPLE} exists: the sample is fixed once"
    rng, rows = random.Random(SEED), []
    for (fam, m), jobs in sorted(mac_run().items()):
        if not jobs:
            continue
        seed = lambda k: int(k[1:].split("_")[0]) if k[1:].split("_")[0].isdigit() else -1  # noqa: E731
        core = sorted((s, k) for s, k in jobs if s in LARGE and (k == "all" or 0 <= seed(k) <= 4))
        rest = sorted(set(jobs) - set(core))
        extra = rng.sample(rest, min(10, len(rest)))
        rows += [["batch", fam, m, s, k, "large seeds 0-4"] for s, k in core]
        rows += [["batch", fam, m, s, k, "random"] for s, k in sorted(extra)]
    EXT.mkdir(parents=True, exist_ok=True)
    with E.SAMPLE.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["kind", "family", "method", "setting", "key", "why"])
        w.writerows(rows)
    by = {}
    for r in rows:
        by.setdefault(r[2], [0, 0])[r[5] == "random"] += 1
    for m, (c, x) in sorted(by.items()):
        print(f"{m}: {c} large-table + {x} random")
    print(f"{len(rows)} jobs -> {E.SAMPLE}")


def compare():
    import agentqo.baselines.metrics as M
    import agentqo.baselines.tables as T
    st = {}
    for r in csv.DictReader((E.NODE / "raw" / "_jobs.csv").open()):
        st[(r["family"], r["method"], r["setting"], r["job"])] = r["status"]
    out, tabs = [], {}
    for j in E.sample():
        fam, m, s, k = j["family"], j["method"], j["setting"], j["key"]
        a = E.PARTS / fam / m / s / f"{k}.csv"
        b = E.NODE / "raw_parts" / fam / m / s / f"{k}.csv"
        status = st.get((fam, m, s, k), "not run")
        if status == "time cap":
            v, d = "inconclusive", "node job hit the time cap"
        else:
            v, d = E.same(a, b)
        hv = ""
        if v in ("MISMATCH", "missing") and a.exists() and b.exists():
            t = tabs.setdefault(s, T.load(s))
            f = lambda r: M.hv_ratio(t, [t.plans.index(p) for p in r["plans"].split(";")]) if r["plans"] else 0.0  # noqa: E731
            hv = "; ".join(f"{x['budget']}{'/' + x['eps'] if x.get('eps') else ''}: mac {f(x):.6f} node {f(y):.6f}"
                           for x, y in zip(csv.DictReader(a.open()), csv.DictReader(b.open())))
        out.append([fam, m, s, k, j["why"], status, v, d, hv])
    with (EXT / "compare.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "method", "setting", "key", "why", "node_status", "verdict", "detail", "hv_ratio_by_budget"])
        w.writerows(out)
    by = {}
    for r in out:
        by.setdefault((r[0], r[1]), []).append(r[6])
    L = ["| family | method | jobs checked | identical | within 1e-9 | differs | inconclusive | missing |", "|---|---|---|---|---|---|---|---|"]
    for (fam, m), vs in sorted(by.items()):
        L.append(f"| {fam} | {m} | {len(vs)} | {vs.count('identical')} | {vs.count('within 1e-9')} | {vs.count('MISMATCH')} | "
                 f"{vs.count('inconclusive')} | {vs.count('missing')} |")
    (EXT / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "draw":
        draw()
    elif step == "run":
        E.run(int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 8)
    else:
        compare()

"""L5 (prereg-liu-L5-v1): logging-only reruns of EGE-SR 3 obj., EGE-SH 3 obj. and CoPSI, which DEP2 did not log. Node only.

The registered job (same adapter, arguments, working directory, environment, CPU cap) with the evaluation log on, as DEP2's
reruns (fairness log 200). The frozen adapter logs the EGE methods itself; for CoPSI this module hands their `replay` the same
recording table. A rerun counts only if its output is byte-identical to the registered job's.

    third_party/.venvs/main/bin/python -m scripts.v2.liu3.logged unit    # before the tag: seed 0 of the smallest setting
    third_party/.venvs/main/bin/python -m scripts.v2.liu3.logged run     # after the tag: 3 methods, 6 settings, 20 seeds
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
METHODS = ("ege_sr_3d", "ege_sh_3d", "copsi")
SITE = "offline_pareto_baselines.py:210"          # their puller's only observation read (DEP2's site for APE-k)
KEEP = ("_b0.05", "_b0.1")
LOGS = ROOT / "results/v2/liu3/logs"


def child():
    """Inside the agentopt environment: the frozen adapter's main(), with CoPSI's table recorded and a filtered .gz log."""
    import agentqo.baselines.adapters.agentopt as A
    from agentqo.baselines import evallog
    data, method = Path(sys.argv[1]), sys.argv[2]
    if method == "copsi":
        import experiments.combined_objective.run_cost_aware_pareto as R
        plans, orig = json.loads((data / "metadata.json").read_text())["plans"], R.replay

        def replay(models, questions, table, *, seed, budget_fraction, **kw):
            t = evallog.recording_table(table, questions, plans.__getitem__, [f"s{seed}_b{budget_fraction}"])
            return orig(models, questions, t, seed=seed, budget_fraction=budget_fraction, **kw)
        R.replay = replay

    def write():
        with gzip.GzipFile(os.environ[evallog.ENV], "wb", mtime=0) as fh:
            fh.write("run,plan,col\n".encode())
            fh.writelines(f"{r},{p},{c}\n".encode() for r, _, p, c, s in evallog._rows if s == SITE and r.endswith(KEEP))
    evallog.write = write
    A.main()


def one(job):
    from scripts.v2.deploy2_rerun import env, rb, rb_cap
    m, s, seed, base = job
    out = base / m / s / f"s{seed}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    argv = [rb.V / "agentopt/bin/python", "-c", "from scripts.v2.liu3.logged import child; child()", rb.MAT / s, m, seed, "--out", out]
    r = subprocess.run([str(x) for x in argv], cwd=rb.WORK, env=env(out.with_suffix(".evals.csv.gz")), capture_output=True, text=True,
                       preexec_fn=rb_cap)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""  # noqa: E731
    row = {"method": m, "setting": s, "seed": seed, "exit": r.returncode, "sha_rerun": sha(out),
           "sha_registered": sha(rb.PARTS / "agentopt" / m / s / f"s{seed}.csv"), "log_ok": False}
    row["identical"] = row["sha_rerun"] != "" and row["sha_rerun"] == row["sha_registered"]
    if r.returncode:
        print(m, s, seed, r.stderr[-400:], flush=True)
        return row
    cells: dict = {}
    for x in csv.DictReader(gzip.open(out.with_suffix(".evals.csv.gz"), "rt")):
        cells.setdefault(x["run"], []).append((x["plan"], x["col"]))
    want = {f"s{seed}_b{x['budget']}": int(x["evaluations"]) for x in csv.DictReader(out.open()) if x["budget"] in ("0.05", "0.1")}
    # EGE: the log equals the run. CoPSI is cut at the last checkpoint within the budget, so its log can be longer.
    row["log_ok"] = all(len(set(cells.get(k, []))) == len(cells.get(k, [])) and
                        (len(cells.get(k, [])) >= n if m == "copsi" else len(cells.get(k, [])) == n) for k, n in want.items())
    return row


def main():
    from scripts.v2.deploy2_rerun import SETTINGS
    unit = sys.argv[1] == "unit"
    if not unit:
        from scripts.v2.liu3.l5 import require_tag
        require_tag()
    base = LOGS.with_name("unit") if unit else LOGS
    jobs = [(m, s, k, base) for m in METHODS for s in (SETTINGS[:1] if unit else SETTINGS) for k in ((0,) if unit else range(20))]
    with ThreadPoolExecutor(44) as ex:
        rows = list(ex.map(one, jobs))
    with open(base / "check.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    good = sum(r["identical"] and r["log_ok"] for r in rows)
    print(f"{good} of {len(rows)} jobs byte-identical to the registered output with a valid log", flush=True)
    sys.exit(good != len(rows))


if __name__ == "__main__":
    main()

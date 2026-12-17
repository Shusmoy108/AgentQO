"""Count of every registered row produced on the Mac, and the node-rerun plan (fairness log 146-148). Reads only.

    python scripts/baselines/node_rerun_plan.py      # writes results/v2/B/node_rerun/plan.csv and count.md

A Mac-run job: its final _jobs.csv row has no node host row (_jobs_host.csv, host agentqo-test). Mac CPU seconds: the Mac
runner log's "cpu X" for that job, else its wall seconds from _jobs.csv (>= CPU; the wall-clock era logged no CPU).
Tier (entry 147): short (< 600 s) up to 48 at a time; long (>= 600 s) at most 8. Phase (entry 147): a = entry 144's
sample, b = other jobs on the three large tables, d = everything else (c = AgentQO, counted separately).
Node time estimate: Mac seconds x node/Mac speed ratio, measured on the jobs of entry 88's sample run on both machines.
"""
import csv
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
B, W = ROOT / "results/v2/B", ROOT / "third_party/.work"
KEY = ["family", "method", "setting", "job"]
LARGE = {"complex_q15_7", "math_tiers", "x3_cross_family"}
LINE = re.compile(r"^(\S+) (\S+) (\S+) (s\d+\S*|all) (?:SECONDARY )?(.+?) ([\d.]+) cpu ([\d.]+)\s*$")


def cpu_from(files):
    out = {}
    for f in files:
        for ln in open(f, errors="replace"):
            m = LINE.match(ln)
            if m:
                out[(m[1], m[2], m[3], m[4])] = float(m[7])
    return out


def main():
    j = pd.read_csv(B / "raw/_jobs.csv", dtype=str, keep_default_na=False).drop_duplicates(KEY, keep="last")
    hosted = set()
    for r in csv.reader((B / "raw/_jobs_host.csv").open()):
        if r and r[0] != "family" and r[5] == "agentqo-test":
            hosted.add(tuple(r[:4]))
    j["node"] = [tuple(r) in hosted for r in j[KEY].itertuples(index=False)]
    mac = j[~j.node & ~j.method.str.endswith("-")].copy()   # SCOPEOptimizer-/-- ablations: not registered (fairness log 31)
    cpu = cpu_from(sorted(W.glob("run_baselines*.log")))
    mac["mac_cpu_s"] = [cpu.get(tuple(r)) for r in mac[KEY].itertuples(index=False)]
    mac["mac_s"] = mac.mac_cpu_s.fillna(mac.seconds.astype(float))
    mac["mac_s_source"] = mac.mac_cpu_s.notna().map({True: "cpu", False: "wall"})
    samp = pd.read_csv(B / "equivalence/ext/sample.csv", dtype=str)
    a = {tuple(r) for r in samp[["family", "method", "setting", "key"]].itertuples(index=False)}
    mac["phase"] = ["a" if tuple(r) in a else ("b" if r[2] in LARGE else "d") for r in mac[KEY].itertuples(index=False)]
    mac["tier"] = (mac.mac_s >= 600).map({True: "long", False: "short"})

    # node/Mac speed ratio on entry 88's sample (same jobs run on both machines)
    eq = pd.read_csv(B / "equivalence/sample.csv", dtype=str)
    ncpu = cpu_from([W / "node_logs/equivalence_run.log"])
    ratios = []
    for r in eq[eq.kind == "batch"].itertuples(index=False):
        k = (r.family, r.method, r.setting, r.key)
        mrow = mac[(mac.family == r.family) & (mac.method == r.method) & (mac.setting == r.setting) & (mac.job == r.key)]
        if k in ncpu and len(mrow) and mrow.mac_s.iloc[0] > 5:
            ratios.append(ncpu[k] / mrow.mac_s.iloc[0])
    ratio = float(pd.Series(ratios).median()) if ratios else 1.5

    d = B / "node_rerun"
    d.mkdir(parents=True, exist_ok=True)
    mac.drop(columns=["node"]).to_csv(d / "plan.csv", index=False)
    per = mac.groupby(["family", "method"]).agg(mac_jobs=("job", "size"), ok=("status", lambda s: (s == "ok").sum()),
                                                 mac_s_total=("mac_s", "sum"), cpu_logged=("mac_s_source", lambda s: (s == "cpu").sum()),
                                                 long_jobs=("tier", lambda s: (s == "long").sum())).reset_index()
    ph = mac.groupby(["phase", "tier"]).agg(jobs=("job", "size"), mac_s=("mac_s", "sum")).reset_index()
    ph["node_h_est"] = ph.mac_s * ratio / 3600 / ph.tier.map({"short": 48, "long": 8})

    aq = pd.read_csv(B / "raw/agentqo/complex_q15_7.csv", dtype=str)  # shape check only
    n_aq = sum(len(pd.read_csv(f, dtype=str).seed.unique()) for f in sorted((B / "raw/agentqo").glob("*.csv")))
    L = ["# Registered rows produced on the Mac, and the node-rerun plan (fairness log 146-148)\n", __doc__.split("\n", 1)[1],
         f"\nMac-run batch jobs (final status, no node host row): {len(mac)} of {len(j)}; statuses: "
         + ", ".join(f"{k} {v}" for k, v in mac.status.value_counts().items()),
         f"\nNode/Mac CPU ratio (median over {len(ratios)} jobs of entry 88's sample): {ratio:.2f}\n",
         "\n## Per method\n", per.to_csv(index=False), "\n## Per phase and tier\n", ph.round(2).to_csv(index=False),
         "\n## Jobs that may reach the 1-hour cap on the node (Mac s x ratio > 3000)\n",
         mac[mac.mac_s * ratio > 3000][KEY + ["mac_s"]].to_csv(index=False),
         f"\nAgentQO (run_ours.py, Mac): {n_aq} (setting, seed) rows; 60 on the three large tables are already node rows "
         f"(entry 138), so {n_aq - 60} remain, plus the fixed references run_ours.py writes alongside (ref_random_search per "
         "(setting, seed, budget); ref_structural, ref_all_small, ref_all_large per setting).\n"]
    (d / "count.md").write_text("\n".join(L))
    print("\n".join(L))
    _ = aq


if __name__ == "__main__":
    main()

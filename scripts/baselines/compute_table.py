"""Compute and error tables per method (registered batch; descriptive). Writes results/v2/B/compute/by_method.csv,
errors.csv and compute.md.
  - final status per job: last _jobs.csv row (PRIMARY) and last _jobs_secondary.csv row (SECONDARY)
  - host: last _jobs_host.csv row; jobs without one ran before host rows existed (their runner log says where)
  - CPU seconds: the runner logs' "cpu X" (Mac third_party/.work/run_baselines*.log, node node_logs/run_baselines*.log), last
    line per job, node_rerun*.log (the node reruns of Mac jobs) read last; jobs from the wall-clock era have none
  - peak memory: exact "# PEAK_RSS_GB" (VmHWM) lines in job logs where present; else the governor's 30-s RSS samples
    (node_logs/governor.log; integer GiB, lower bound; the governor logs a job only above 4 GiB, so an empty
    value means never above 4 GiB on the node, or a job that ran on the Mac)
  - errors: every superseded row (a status later replaced by a rerun) and every final status other than ok / time cap /
    skipped after seed 0 hit the cap
"""
import glob
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
B, W = ROOT / "results/v2/B", ROOT / "third_party/.work"
N = W / "node_logs" if (W / "node_logs").is_dir() else W   # on the node itself its logs live directly under .work
KEY = ["family", "method", "setting", "job"]
LINE = re.compile(r"^(\S+) (\S+) (\S+) (s\d+\S*|all) (SECONDARY )?(.+?) ([\d.]+) cpu ([\d.]+)\s*$")
GOV = re.compile(r"\| (?:raw_parts(?:_secondary)?/)?(\w+)/(\w+)/(\w+)/(s\d+\S*)\.part (\d+)GB")


def md(df):
    cols = list(df.columns)
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] +
                     ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in df.itertuples(index=False)])


def main():
    j = pd.read_csv(B / "raw/_jobs.csv", dtype=str, keep_default_na=False)
    fin = j.drop_duplicates(KEY, keep="last")
    sec = pd.read_csv(B / "raw/_jobs_secondary.csv", dtype=str, keep_default_na=False).drop_duplicates(KEY, keep="last")
    h = pd.read_csv(B / "raw/_jobs_host.csv", dtype=str, keep_default_na=False, header=None)
    h = h[h[0] != "family"].iloc[:, :6]
    h.columns = KEY + ["status", "host"]
    h = h.drop_duplicates(KEY, keep="last")[KEY + ["host"]]

    cpu = {}
    logs = sorted(glob.glob(str(W / "run_baselines*.log"))) + (sorted(glob.glob(str(N / "run_baselines*.log"))) if N != W else [])
    logs += sorted(glob.glob(str(N / "node_rerun*.log")))   # the node reruns of Mac jobs (fairness log 149), read last
    for f in logs:
        for ln in open(f, errors="replace"):
            m = LINE.match(ln)
            if m:
                cpu[(m[1], m[2], m[3], m[4], bool(m[5]))] = float(m[8])
    peak = {}
    for ln in open(N / "governor.log", errors="replace"):
        for m in GOV.finditer(ln):
            k = (m[1], m[2], m[3], m[4])
            peak[k] = max(peak.get(k, 0), int(m[5]))
    exact = {}
    for f in glob.glob(str(N / "raw_parts*/*/*/*/*.log")):
        p = Path(f)
        for ln in open(f, errors="replace"):
            if ln.startswith("# PEAK_RSS_GB"):
                exact[(p.parts[-4], p.parts[-3], p.parts[-2], p.stem)] = float(ln.split()[2])

    rows = []
    for (fam, m), g in fin.groupby(["family", "method"]):
        gh = g.merge(h, on=KEY, how="left")
        s = sec[(sec.family == fam) & (sec.method == m)]
        keys = [tuple(r) for r in g[KEY].itertuples(index=False)] + [tuple(r) for r in s[KEY].itertuples(index=False)]
        c_p = [cpu.get((fam, m, st, k, False)) for fam_, m_, st, k in g[KEY].itertuples(index=False)]
        c_s = [cpu.get((fam, m, st, k, True)) for fam_, m_, st, k in s[KEY].itertuples(index=False)]
        cs = [x for x in c_p + c_s if x is not None]
        ex = [exact[k] for k in keys if k in exact]
        sm = [peak[k] for k in keys if k in peak]
        rows.append({
            "family": fam, "method": m, "primary_jobs": len(g), "ok": (g.status == "ok").sum(),
            "time_cap": (g.status == "time cap").sum(), "skipped_after_cap": (g.status == "skipped after seed 0 hit the cap").sum(),
            "other": (~g.status.isin(["ok", "time cap", "skipped after seed 0 hit the cap"])).sum(),
            "secondary_jobs": len(s),
            "hosts": "; ".join(f"{k} {v}" for k, v in gh.host.fillna("(no host row)").value_counts().items()),
            "cpu_s_total": round(sum(cs), 1), "cpu_s_jobs_with_value": len(cs), "cpu_s_max": max(cs) if cs else None,
            "peak_gb_exact_max": max(ex) if ex else None, "peak_gb_exact_jobs": len(ex),
            "peak_gb_sampled_max": max(sm) if sm else None, "peak_gb_sampled_jobs": len(sm)})
    out = pd.DataFrame(rows)
    d = B / "compute"
    d.mkdir(exist_ok=True)
    out.to_csv(d / "by_method.csv", index=False)

    j["n"] = range(len(j))
    last = j.groupby(KEY).n.transform("max")
    err = j[(j.n != last) | ~j.status.isin(["ok", "time cap", "skipped after seed 0 hit the cap"])].copy()
    err["superseded"] = err.n != last[err.index]
    err["final_status"] = err.merge(fin[KEY + ["status"]], on=KEY, how="left", suffixes=("", "_f")).status_f.to_numpy()
    err.drop(columns="n").to_csv(d / "errors.csv", index=False)
    e = err.groupby(["status", "final_status"]).size().reset_index(name="rows").sort_values("rows", ascending=False)

    L = ["# Compute and errors per method (registered batch; descriptive)\n", __doc__.split("\n", 1)[1], "\n## Per method\n",
         md(out), "\n## Superseded or non-final rows (results/v2/B/compute/errors.csv)\n",
         "Each row: a job status later replaced by a rerun (cause in the fairness log at that time), grouped by status.\n",
         md(e)]
    (d / "compute.md").write_text("\n".join(L) + "\n")
    print(out[["method", "primary_jobs", "ok", "time_cap", "skipped_after_cap", "other", "cpu_s_jobs_with_value",
               "peak_gb_exact_max", "peak_gb_sampled_max"]].to_string(index=False))
    print(e.to_string(index=False))


if __name__ == "__main__":
    main()

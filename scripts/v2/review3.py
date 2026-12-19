#!/usr/bin/env python3
"""Review 3 (fairness log 190): descriptive, post hoc; no registered test. Node only, no refit.
Item 1: stopped at the input check (STATUS question 8); only the min-gap confirmation from the existing A2 outputs.
Item 2: latsim error diagnosis on the 938 X1 K=16 pairs.
    third_party/.venvs/main/bin/python scripts/v2/review3.py   -> results/v2/review/REVIEW3_20261219.md (+ review3_*.csv)"""
import glob
import json
import platform
import socket
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.latsim.fit import betas_for  # noqa: E402
from agentqo.latsim.predict import load_setting  # noqa: E402
from agentqo.latsim.sim import pct, simulate  # noqa: E402

K = 16
OUT = ROOT / "results/v2/review"
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "") \
    if Path("/proc/cpuinfo").exists() else platform.processor()
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
md = ["# Review 3: descriptive, post hoc (fairness log 190; no registered test; registered A2 results unchanged)",
      f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", ""]


def table(df, fmt="{:.3f}"):
    rows = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return rows + [""]


# ---------------- item 1: stop note and min-gap confirmation (existing outputs only)
g1 = pd.DataFrame([{"setting": p.parent.name, "grid rows": len(g), "min gap (pts)": 100 * g.gap.min(),
                    "rows with gap < 0": int((g.gap < 0).sum())}
                   for p in sorted((ROOT / "results/v2/P6").glob("*/pareto_gpusneeded"))
                   for g in [pd.read_csv(p / "limit_gaps.csv")]])
assert len(g1) == 10
g1.to_csv(OUT / "review3_item1_min_gap.csv", index=False)
md += ["## 1. A2 with latsim predictions: STOPPED at the input check (STATUS question 8)",
       "The registered A2 (P6 pareto_gpusneeded) does not use measured values. Its p95 comes from pareto.py's LatencyModel "
       "(h3_calls per-agent latency, configs/v2_interference.yaml betas, K=16), and its GPU cost from plan_costs.csv "
       "(P5 token-rate estimates, plus fallback_latency). Its candidates include shared_mps. Measured X1 values at K=16 exist "
       "for 6 of the 10 settings, separate and shared only. So the choices cannot be scored on measured values without "
       "changing A2's candidate set. No A2-with-latsim number was computed.", "",
       "Confirmation requested (existing A2, gpus=needed): minimum gap per setting.", ""] + table(g1, "{:.1f}")
md += [f"Minimum gap >= 0 in all 10 settings: {'YES' if (g1['rows with gap < 0'] == 0).all() else 'NO'}. "
       "By construction: the two-step choices are candidates of the joint search, scored by the same model.", ""]

# ---------------- item 2: latsim error diagnosis
lt = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(str(ROOT / "results/v2/B/tables/*_latency.parquet"))))
lt = lt[(lt.flag == "measured") & (lt.k == K) & lt.placement.isin(["separate", "shared"])][["setting", "plan", "placement"]]
assert len(lt) == 938
params = json.loads((ROOT / "results/latsim/params.json").read_text())
pc = pd.read_csv(ROOT / "results/latsim/predictions.csv")
pc = pc[pc.k == K].set_index(["setting", "plan", "placement"])
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
cov = cov[cov.k == K]

rows, prob = [], []
for s, gs in lt.groupby("setting"):
    probs = load_setting(str(ROOT / "results/v2"), s)
    for pl, gp in gs.groupby("placement"):
        dirs = [ROOT / "results/v2" / Path(f).parent for f in cov[(cov.setting == s) & (cov.placement == pl)].summary]
        summ = pd.concat(pd.read_csv(d / "placement_summary.csv").assign(src_dir=str(d)) for d in dirs)
        summ = summ[summ.k == K]
        for plan in gp.plan:
            models = sorted({c[0] for p in probs[plan] for c in p})
            lat = simulate(probs[plan], params["models"], K, betas_for(models, pl, params))
            ref = pc.loc[(s, plan, pl)]
            if abs(pct(lat, 0.5) - ref.pred_p50) > 1e-9 or abs(pct(lat, 0.95) - ref.pred_p95) > 1e-9:
                sys.exit(f"STOP: frozen latsim does not reproduce predictions.csv for {s} {plan} {pl}")
            m = summ[summ.plan == plan]
            assert len(m) >= 2, (s, plan, pl)
            per_rep = []
            for r in m.itertuples():
                run = pd.read_csv(Path(r.src_dir) / f"run_{plan}_r{r.repeat}.csv")
                calls = pd.read_csv(Path(r.src_dir) / f"calls_{plan}_r{r.repeat}.csv")
                assert len(run) == r.n, (s, plan, pl, r.repeat)
                union = {}
                for t, c in calls.groupby("task_id"):
                    iv = sorted(zip(c.request_start_s, c.request_end_s))
                    tot, (a, b) = 0.0, iv[0]
                    for x, y in iv[1:]:
                        if x > b:
                            tot, a, b = tot + b - a, x, y
                        else:
                            b = max(b, y)
                    union[t] = tot + b - a
                out = 1 - run.task_id.map(union) / run.latency_s
                assert out.notna().all()
                prob += [{"setting": s, "placement": pl, "plan": plan, "repeat": r.repeat, "outside_share": v} for v in out]
                per_rep.append({"mean_lat": run.latency_s.mean(), "conc": run.latency_s.sum() / run.wall_s.iloc[0],
                                "tput_check": r.throughput_per_s * run.wall_s.iloc[0] / r.n})
            pr = pd.DataFrame(per_rep)
            rows.append({"setting": s, "placement": pl, "plan": plan,
                         "pred_p50": pct(lat, 0.5), "pred_mean": float(np.mean(lat)), "pred_p95": pct(lat, 0.95),
                         "meas_p50": m.p50_s.mean(), "meas_p95": m.p95_s.mean(), "meas_mean_little": K / m.throughput_per_s.mean(),
                         "meas_mean_latency": pr.mean_lat.mean(), "eff_concurrency": pr.conc.mean(), "tput_x_wall_over_n": pr.tput_check.mean()})
    print(f"{s}: done", flush=True)
d = pd.DataFrame(rows)
assert len(d) == 938
pb = pd.DataFrame(prob)
task = lambda s: "complex (10-agent)" if s.startswith("complex") else ("math" if s.startswith("math") else "HotpotQA")
d["task"], pb["task"] = d.setting.map(task), pb.setting.map(task)
d["r_p50"] = d.pred_p50 / d.meas_p50
d["r_mean_little"] = d.pred_mean / d.meas_mean_little
d["r_mean_latency"] = d.pred_mean / d.meas_mean_latency
d["r_p95"] = d.pred_p95 / d.meas_p95
d["little_over_latency"] = d.meas_mean_little / d.meas_mean_latency
d.to_csv(OUT / "review3_item2_pairs.csv", index=False)
pb.to_csv(OUT / "review3_item2_outside_share_per_problem.csv", index=False)

pairshare = pb.groupby(["setting", "placement", "plan"]).outside_share.median().rename("outside").reset_index()
d = d.merge(pairshare, on=["setting", "placement", "plan"])


def summarize(keys):
    a = d.groupby(keys).agg(pairs=("plan", "size"), p50=("r_p50", "median"), mean_little=("r_mean_little", "median"),
                            mean_latency=("r_mean_latency", "median"), p95=("r_p95", "median"),
                            little_over_latency=("little_over_latency", "median"), eff_conc=("eff_concurrency", "median"),
                            tput_check=("tput_x_wall_over_n", "median")).reset_index()
    b = pb.groupby(keys).outside_share.median().rename("outside_share_median").reset_index()
    return a.merge(b, on=keys)


t_task = summarize(["task", "placement"])
t_set = summarize(["setting", "placement"])
t_task.to_csv(OUT / "review3_item2_by_task.csv", index=False)
t_set.to_csv(OUT / "review3_item2_by_setting.csv", index=False)
names = {"p50": "p50 pred/meas", "mean_little": "mean pred/(K/tput)", "mean_latency": "mean pred/meas latency",
         "p95": "p95 pred/meas", "little_over_latency": "(K/tput)/meas mean latency", "eff_conc": "eff. concurrency",
         "tput_check": "tput x wall / n", "outside_share_median": "share outside calls"}
md += ["## 2. latsim error diagnosis (938 X1 pairs, K=16; frozen latsim, no refit)",
       "Medians over pairs of predicted / measured. Measured mean two ways: K / throughput (Little's law, as the deployment "
       "analysis uses) and the mean per-problem latency from run_*.csv. Effective concurrency = sum of problem latencies / "
       "wall time, against K = 16. Share outside calls = 1 - (union of the problem's call intervals, client-side request "
       "start to end) / problem latency; median over problems and repeats.", ""]
md += table(t_task.rename(columns=names))
md += ["By setting:", ""] + table(t_set.rename(columns=names))
(OUT / "REVIEW3_20261219.md").write_text("\n".join(md))
print("\n".join(md))

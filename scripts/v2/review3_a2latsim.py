#!/usr/bin/env python3
"""Review 3 item 1, option A (fairness log 192): A2 and the W1 front chosen on latsim predictions, scored on X1 measurements.
Descriptive, post hoc; registered A2 unchanged. Node only.
    third_party/.venvs/main/bin/python scripts/v2/review3_a2latsim.py   -> appends section 1A to results/v2/review/REVIEW3_20261219.md"""
import heapq
import json
import socket
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines.metrics import REF  # noqa: E402
from agentqo.latsim.fit import betas_for  # noqa: E402
from agentqo.latsim.predict import load_setting  # noqa: E402
from agentqo.latsim.sim import pct, simulate  # noqa: E402
from agentqo.metrics.cost_model import gpus_for, load_prices, measured_throughput_costs  # noqa: E402
from agentqo.policies.v2_rules import plan_name  # noqa: E402
from agentqo.search.ground_truth import hv3, pareto_mask  # noqa: E402
from scripts.run_real_pipeline import WORKFLOWS  # noqa: E402
from scripts.v2.pareto import two_step  # noqa: E402
from scripts.v2.rules_report import parse_upgraded  # noqa: E402

K, PL = 16, ("separate", "shared")
OUT = ROOT / "results/v2/review"
RATE = load_prices(ROOT / "configs/v2_prices.yaml")["gpu_hour_usd"]
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), "")
COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
params = json.loads((ROOT / "results/latsim/params.json").read_text())
pc = pd.read_csv(ROOT / "results/latsim/predictions.csv")
pc = pc[pc.k == K].set_index(["setting", "plan", "placement"]).pred_p95
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
SETTINGS = sorted(s for s, g in cov.groupby("setting") if set(g.placement) == set(PL))
assert len(SETTINGS) == 6


def makespan(lat, k):
    """The closed loop of sim.simulate: the first k problems start at 0; each later one when the earliest running one ends."""
    ends = list(lat[:k])
    heapq.heapify(ends)
    for x in lat[k:]:
        heapq.heappush(ends, heapq.heappop(ends) + x)
    return max(ends)


def pick(pool, c, l):
    ok = [p for p in pool if p["pcost"] <= c and p["pp95"] <= l]
    return min(ok, key=lambda p: (-p["accuracy"], p["pcost"], p["pp95"], p["plan"], PL.index(p["placement"]))) if ok else None


def pick_meas(pool, c, l):
    ok = [p for p in pool if p["mcost"] <= c and p["mp95"] <= l]
    return min(ok, key=lambda p: (-p["accuracy"], p["mcost"], p["mp95"], p["plan"], PL.index(p["placement"]))) if ok else None


a2, w1, rowsout = [], [], []
for s in SETTINGS:
    cfg = json.loads((ROOT / f"results/v2/P6/{s}/pareto_gpusneeded/run_config.v2.json").read_text())
    topo = list(WORKFLOWS[cfg["workflow"]][1]().topological_order)
    hp = ROOT / cfg["plans"]
    h3 = pd.read_csv(hp if hp.exists() else Path(str(hp) + ".gz"))
    acc = {parse_upgraded(r.upgraded, topo): float(r.accuracy) for r in h3.itertuples()}
    summ = pd.concat(pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary)
    summ = summ[summ.k == K]
    probs = load_setting(str(ROOT / "results/v2"), s)
    tab = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet")
    nm = tab.drop_duplicates("plan").set_index("plan").genome.map(lambda g: len(set(g)))
    tacc = tab[tab.split == "eval"].groupby("plan").correct.mean()
    mcost = pd.DataFrame(measured_throughput_costs(summ.to_dict("records"), RATE, "needed", nm.to_dict())
                         ).set_index(["plan", "placement"]).gpu_usd_throughput
    mp95 = summ.groupby(["plan", "placement"]).p95_s.mean()
    nprob = summ.groupby(["plan", "placement"]).n.first()
    names = {plan_name(ps, topo): ps for ps in acc}
    if set(names) != set(summ.plan):
        sys.exit(f"STOP: A2 plans and X1 plans differ in {s}: {sorted(set(names) ^ set(summ.plan))[:5]}")
    pts = []
    for name, ps in sorted(names.items()):
        models = sorted({c[0] for p in probs[name] for c in p})
        assert len(models) == nm[name] and len(probs[name]) == 64
        for pl in PL:
            lat = simulate(probs[name], params["models"], K, betas_for(models, pl, params))
            if abs(pct(lat, 0.95) - pc[(s, name, pl)]) > 1e-9:
                sys.exit(f"STOP: frozen latsim does not reproduce predictions.csv for {s} {name} {pl}")
            assert nprob[(name, pl)] == len(lat)
            ms = makespan(lat, K)
            p = {"setting": s, "plan": name, "plan_set": ps, "placement": pl, "accuracy": acc[ps], "table_acc": tacc[name],
                 "mixed": nm[name] > 1, "pp95": pct(lat, 0.95), "pcost": gpus_for(pl, nm[name], "needed") * ms / len(lat) * RATE / 3600,
                 "pred_conc": float(np.sum(lat)) / ms, "mp95": mp95[(name, pl)], "mcost": mcost[(name, pl)]}
            pts.append(p)
    rowsout += pts
    # ---- A2 chosen on predictions, scored on measurements
    seq = two_step([{**p, "cost": p["pcost"], "p95_latency": p["pp95"]} for p in pts], len(topo))
    seq_m = two_step([{**p, "cost": p["mcost"], "p95_latency": p["mp95"]} for p in pts], len(topo))
    mc, ml = [p["mcost"] for p in pts], [p["mp95"] for p in pts]
    for qc in range(10, 101, 10):
        for ql in range(10, 101, 10):
            c, l = float(np.percentile(mc, qc)), float(np.percentile(ml, ql))
            q, j = pick(seq, c, l), None
            qm, jm = pick_meas(seq_m, c, l), pick_meas(pts, c, l)
            row = {"setting": s, "cost_pct": qc, "p95_pct": ql, "cost_limit": c, "p95_limit_s": l, "pred_row": q is not None,
                   "meas_row": qm is not None, "meas_gap": 100 * (jm["accuracy"] - qm["accuracy"]) if qm is not None else np.nan}
            if q is not None:
                j = pick(pts, c, l)
                row |= {"joint": f"{j['plan']}|{j['placement']}", "seq": f"{q['plan']}|{q['placement']}",
                        "gap": 100 * (j["accuracy"] - q["accuracy"]),
                        "joint_breaks_p95": j["mp95"] > l, "seq_breaks_p95": q["mp95"] > l,
                        "joint_breaks_cost": j["mcost"] > c, "seq_breaks_cost": q["mcost"] > c}
            a2.append(row)
    # ---- W1 front chosen on predictions, scored on measurements
    d = pd.DataFrame(pts)
    sep = (d.placement == "separate").to_numpy()
    a, pcs, pl95, mcs, ml95 = (d[x].to_numpy(float) for x in ("table_acc", "pcost", "pp95", "mcost", "mp95"))
    on = pareto_mask(np.c_[pcs, pl95, -a])
    on_sep = np.zeros(len(d), bool)
    on_sep[np.flatnonzero(sep)[pareto_mask(np.c_[pcs[sep], pl95[sep], -a[sep]])]] = True
    on_meas = pareto_mask(np.c_[mcs, ml95, -a])
    cmax, lmax = REF * mcs.max(), REF * ml95.max()
    sh_mixed = on & ~sep & d.mixed.to_numpy()
    w1.append({"setting": s, "pred joint front": int(on.sum()), "shared mixed on pred front": int(sh_mixed.sum()),
               "of them on measured front": int((sh_mixed & on_meas).sum()),
               "shared mixed on measured front": int((on_meas & ~sep & d.mixed.to_numpy()).sum()),
               "HV sep/joint (pred fronts, measured)": hv3(a[on_sep], mcs[on_sep], ml95[on_sep], cmax, lmax) / hv3(a[on], mcs[on], ml95[on], cmax, lmax),
               "HV sep/joint (W1 measured)": hv3(a[sep], mcs[sep], ml95[sep], cmax, lmax) / hv3(a, mcs, ml95, cmax, lmax)})
    print(f"{s}: done", flush=True)

pd.DataFrame(rowsout).drop(columns="plan_set").to_csv(OUT / "review3_item1A_pairs.csv", index=False)
g = pd.DataFrame(a2)
g.to_csv(OUT / "review3_item1A_limit_grid.csv", index=False)
w = pd.DataFrame(w1)
w.to_csv(OUT / "review3_item1A_w1.csv", index=False)
t = []
for s, x in g.groupby("setting"):
    p = x[x.pred_row]
    both_ok = p[~p.joint_breaks_p95 & ~p.seq_breaks_p95]
    t.append({"setting": s, "limits": len(p), "gap max": p.gap.max(), "gap median": p.gap.median(), "gap mean": p.gap.mean(),
              "joint worse (breaks p95, seq not)": f"{(p.joint_breaks_p95 & ~p.seq_breaks_p95).mean():.1%}",
              "joint breaks p95": f"{p.joint_breaks_p95.mean():.1%}", "seq breaks p95": f"{p.seq_breaks_p95.mean():.1%}",
              "joint breaks cost": f"{p.joint_breaks_cost.mean():.1%}", "seq breaks cost": f"{p.seq_breaks_cost.mean():.1%}",
              "gap mean, both meet p95": both_ok.gap.mean(), "pairs both meet": len(both_ok),
              "control (measured choice): max / median / mean": f"{x.meas_gap.max():.1f} / {x.meas_gap.median():.1f} / {x.meas_gap.mean():.1f}"})
t = pd.DataFrame(t)
t.to_csv(OUT / "review3_item1A_summary.csv", index=False)
pr = pd.DataFrame(rowsout)
conc = pr.groupby(["setting", "placement"]).pred_conc.median().round(1)


def table(df, fmt="{:.1f}"):
    rows = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return rows + [""]


md = ["", "## 1A. A2 and the W1 front chosen on latsim, scored on X1 (PI option A; fairness log 192)",
      f"host={socket.gethostname()} cpu={CPU} commit={COMMIT}", "",
      "6 X1 settings, separate and shared only; A2's accuracy input (h3_plans) and A2's grid rule (deciles 10..100 of cost and "
      "p95), with the deciles taken over the measured values. Throughput: N / simulated makespan. latsim simulates the same "
      f"finite closed loop as X1 (N = 64, K = 16, drain included); median simulated concurrency (sum of latencies / makespan) "
      f"by setting and placement: {', '.join(f'{a} {b} {v}' for (a, b), v in conc.items())}. GPU cost with gpus=needed. "
      "The gap cannot be negative: both rules use the same accuracy, and joint's pool contains sequential's. So joint is "
      "'worse' when its choice breaks the measured p95 limit and sequential's does not. Limits = limit pairs where sequential "
      "has a predicted-feasible choice (as A2). Control = the same grid, choosing and scoring both on measured values.", ""]
md += table(t)
md += ["W1 front built from predictions, scored on measurements (W1's accuracy input: eval-split table):", ""]
md += table(w, "{:.3f}")
with open(OUT / "REVIEW3_20261219.md", "a") as f:
    f.write("\n".join(md) + "\n")
print("\n".join(md))

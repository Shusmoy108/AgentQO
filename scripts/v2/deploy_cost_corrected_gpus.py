#!/usr/bin/env python3
"""POST HOC CORRECTION of prereg-deploy-v1 (PI 2026-12-19; fairness log 203c, 206), favoring AgentQO: a copy of the
registered scripts/v2/deploy_cost.py with ONE line fixed: AgentQO's predicted GPU cost charges the GPUs the registered
rule needs per placement (cost_model.gpus_for(placement, n_models, "needed"): 1 on shared) instead of nmod GPUs on both
placements. Everything else is the registered analysis. The registered script and its outputs are unchanged.

    third_party/.venvs/main/bin/python scripts/v2/deploy_cost_corrected_gpus.py   (node only; writes results/v2/deploy/corrected_gpus/)
"""
import json
import math
import platform
import socket
import subprocess
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
TAG = "prereg-deploy-v1"


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


tag = git("rev-parse", "-q", "--verify", f"{TAG}^{{commit}}").stdout.strip()
if not tag or git("merge-base", "--is-ancestor", tag, "HEAD").returncode != 0:
    sys.exit(f"REFUSED: tag {TAG} is missing or HEAD does not contain it")

from agentqo.latsim.fit import betas_for  # noqa: E402
from agentqo.latsim.predict import load_setting  # noqa: E402
from agentqo.latsim.sim import pct, simulate  # noqa: E402
from agentqo.metrics.cost_model import gpus_for, load_prices, measured_throughput_costs  # noqa: E402

OUT = ROOT / "results/v2/deploy/corrected_gpus"
OUT.mkdir(parents=True, exist_ok=True)
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), platform.processor()) \
    if Path("/proc/cpuinfo").exists() else platform.processor()
HEAD = f"# host={socket.gethostname()} cpu={CPU} commit={git('rev-parse', 'HEAD').stdout.strip()} tag={TAG}@{tag} POST HOC CORRECTION (gpus_for), favors AgentQO"
SETTINGS = ["hotpot_iso_q15_7", "hotpot_q15_7", "math_granite", "math_phi", "math_q15_7", "math_q3_14"]
PLACEMENTS = ("separate", "shared")
K, D, C, BUDGETS, SEEDS, NB = 16, (1.34, 3, 5, 10), (1.0, 1.25, 1.5, 2.0), ("0.1", "0.05"), list(range(20)), 10_000
RATE = load_prices(ROOT / "configs/v2_prices.yaml")["gpu_hour_usd"]
COMPARATORS = {"CC-Gittins 2obj": "agentopt_cc_gittins", "CC-Gittins 3obj": "agentopt_cc_gittins_3d",
               "MALBO": "malbo_botorch_qlogehvi", "SCOPE": "scope_SCOPEOptimizer",
               "LLMSelector": "llmselector_official_no_diagnoser", "APE-k 3obj": "agentopt_ape_k_3d",
               "random questions": "agentopt_random_questions"}


def write(df: pd.DataFrame, name: str) -> None:
    with open(OUT / name, "w") as f:
        f.write(HEAD + "\n")
        df.to_csv(f, index=False)


# ------------------------------------------------------------------ truth and latsim predictions
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
params = json.loads((ROOT / "results/latsim/params.json").read_text())
pred_csv = pd.read_csv(ROOT / "results/latsim/predictions.csv")
pred_csv = pred_csv[pred_csv.k == K].set_index(["setting", "plan", "placement"]).pred_p95
TR, S6 = {}, []
for s in SETTINGS:
    tab = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet")
    genome = tab.drop_duplicates("plan").set_index("plan").genome
    nmod = genome.map(lambda g: len(set(g)))
    acc = tab[tab.split == "eval"].groupby("plan").correct.mean()
    new = tab[tab.split == "new"].groupby("plan").correct.mean()
    summ = pd.concat([pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary])
    summ = summ[summ.k == K]
    cost = pd.DataFrame(measured_throughput_costs(summ.to_dict("records"), RATE, "needed", nmod.to_dict())
                        ).set_index(["plan", "placement"]).gpu_usd_throughput
    p95 = summ.groupby(["plan", "placement"]).p95_s.mean()
    tput = summ.groupby(["plan", "placement"]).throughput_per_s.mean()
    plans = sorted(summ.plan.unique())
    assert all((p, pl) in cost.index for p in plans for pl in PLACEMENTS) and set(plans) <= set(acc.index), s
    probs = load_setting(str(ROOT / "results/v2"), s)
    pp95, pcost = {}, {}
    for p in plans:
        models = sorted({c[0] for pr in probs[p] for c in pr})
        for pl in PLACEMENTS:
            lat = simulate(probs[p], params["models"], K, betas_for(models, pl, params))
            if abs(pct(lat, 0.95) - pred_csv[(s, p, pl)]) > 1e-9:
                sys.exit(f"STOP: frozen latsim p95 does not reproduce predictions.csv for {s} {p} {pl}")
            mean = float(np.mean(lat))
            pp95[(p, pl)] = pct(lat, 0.95)
            pcost[(p, pl)] = gpus_for(pl, int(nmod[p]), "needed") * (mean / K) * RATE / 3600   # CORRECTED (was nmod[p])
            S6.append({"setting": s, "plan": p, "placement": pl, "pred_mean_s": mean, "pred_tput": K / mean,
                       "meas_tput": tput[(p, pl)]})
    TR[s] = dict(plans=plans, acc=acc, new=new, p95={k: p95[k] for k in cost.index}, cost=cost.to_dict(),
                 pp95=pp95, pcost=pcost)
    print(f"{s}: truth and frozen latsim ready ({len(plans)} plans; latsim p95 reproduced)", flush=True)


# ------------------------------------------------------------------ cells and deployment rules
def cells(s: str, truth: str = "acc"):
    t, out, excl = TR[s], [], 0
    acc = t[truth]
    for d in D:
        for c in C:
            floor, ceil = acc["all_large"] - d / 100, c * t["p95"][("all_large", "separate")]
            ok = [t["cost"][(p, pl)] for p in t["plans"] for pl in PLACEMENTS
                  if p in acc.index and acc[p] >= floor and t["p95"][(p, pl)] <= ceil]
            if ok:
                out.append((d, c, floor, ceil, min(ok)))
            else:
                excl += 1
    return out, excl


def deploy(s, est: dict, floor, ceil, rule):
    """rule: 'true', 'pred', or ('naive', placement). Returns (plan, placement, fallback)."""
    t = TR[s]
    if isinstance(rule, tuple):
        pl = rule[1]
        opts = [(t["cost"][(p, pl)], p, 0) for p, e in est.items() if e >= floor]
        if opts:
            _, p, _ = min(opts)
            return p, pl, False
        return "all_large", pl, True
    p95, cost = (t["p95"], t["cost"]) if rule == "true" else (t["pp95"], t["pcost"])
    opts = [(cost[(p, pl)], p, i) for p, e in est.items() if e >= floor for i, pl in enumerate(PLACEMENTS)
            if p95[(p, pl)] <= ceil]
    if opts:
        _, p, i = min(opts)
        return p, PLACEMENTS[i], False
    ok = [(cost[("all_large", pl)], i) for i, pl in enumerate(PLACEMENTS) if p95[("all_large", pl)] <= ceil]
    i = min(ok)[1] if ok else min((p95[("all_large", pl)], i) for i, pl in enumerate(PLACEMENTS))[1]
    return "all_large", PLACEMENTS[i], True


def raw(folder: str) -> pd.DataFrame:
    x = pd.concat(pd.read_csv(ROOT / f"results/v2/B/raw/{folder}/{s}.csv", keep_default_na=False) for s in SETTINGS)
    x = x[~x.method.astype(str).str.contains("[ref_free]", regex=False)]
    x["budget"] = pd.to_numeric(x.budget, errors="coerce").map(lambda v: f"{v:g}" if v == v else "")
    x = x[x.budget.isin(BUDGETS) & x.seed.isin(SEEDS)]
    x["eps"] = x.eps.astype(str)
    assert not x.duplicated(["setting", "seed", "budget", "eps"]).any(), folder
    return x


def plan_list(v) -> list:
    return [p for p in str(v).split(";") if p]


AQ = raw("agentqo")
SPLIT = pd.read_csv(ROOT / "results/split_confirmation/raw/runs.csv", keep_default_na=False)
SPLIT = SPLIT[(SPLIT.arm == "AQ-split") & (SPLIT.ref == "large")]
SPLIT["budget"] = SPLIT.budget.map(lambda v: f"{float(v):g}")


def run_method(variant: str, name: str, rows: pd.DataFrame, agentqo: bool) -> list:
    out = []
    truth = "new" if variant == "S3" else "acc"
    sets = [s for s in SETTINGS if not (variant in ("S3", "S4") and s == "math_q3_14")]
    for r in rows.itertuples(index=False):
        s = r.setting
        if s not in sets:
            continue
        t = TR[s]
        plans = plan_list(r.plans)
        assert set(plans) <= set(t["plans"]), (name, s, set(plans) - set(t["plans"]))
        if agentqo and variant != "S1":
            ests = [float(e) for e in str(r.est).split(";") if e] if variant != "S4" else [float(r.est)]
            assert len(ests) == len(plans), (name, s, r.seed)
            est, rule = dict(zip(plans, ests)), "pred"
        else:
            est = {p: t["acc"][p] for p in plans}
            rule = "true"
            if not agentqo and variant.startswith("S2_"):
                rule = ("naive", variant[3:])
        for d, c, floor, ceil, oracle in cells(s, truth)[0]:
            p, pl, fb = deploy(s, est, floor, ceil, rule)
            tacc = t[truth][p]
            feas = bool(tacc >= floor and t["p95"][(p, pl)] <= ceil)
            out.append({"variant": variant, "method": name, "budget": r.budget, "eps": r.eps, "setting": s,
                        "seed": int(r.seed), "d": d, "c": c, "plan": p, "placement": pl, "fallback": fb,
                        "empty_list": not plans, "feasible": feas, "cost": t["cost"][(p, pl)], "oracle": oracle})
    return out


VARIANTS = ["primary", "S1", "S2_separate", "S2_shared", "S3", "S4"]
dep, crashes = [], []
for v in VARIANTS:
    if v == "S4":
        aq = SPLIT[SPLIT.setting.isin(SETTINGS) & SPLIT.budget.isin(BUDGETS) & (SPLIT.pick != "")].copy()
        aq = aq.assign(plans=aq.pick, est=aq.B_acc, eps="")
        assert not aq.duplicated(["setting", "seed", "budget"]).any()
    else:
        aq = AQ
    dep += run_method(v, "AgentQO", aq, True)
    for name, folder in COMPARATORS.items():
        try:
            x = raw(folder)
            if name == "SCOPE":
                for e, g in x.groupby("eps"):
                    dep += run_method(v, f"SCOPE eps{float(e):g}", g, False)
            else:
                dep += run_method(v, name, x, False)
        except Exception:                                   # logged; fixed only for technical reasons (fairness log)
            crashes.append(f"{v} {name}: {traceback.format_exc()}")
            print(f"CRASH {v} {name}", flush=True)
    print(f"{v}: deployments computed", flush=True)
dep = pd.DataFrame(dep)
dep["log_cost"] = np.log(dep.cost)
dep["ratio"] = dep.cost / dep.oracle

# SCOPE best eps per (variant, setting, budget): highest feasible rate, then lowest mean log cost (feasible), then smaller eps
best = []
for (v, s, b), g in dep[dep.method.str.startswith("SCOPE eps")].groupby(["variant", "setting", "budget"]):
    sc = {m: (-h.feasible.mean(), h[h.feasible].log_cost.mean() if h.feasible.any() else 1e9, float(m[9:]))
          for m, h in g.groupby("method")}
    best.append(g[g.method == min(sc, key=sc.get)].assign(method="SCOPE best eps"))
dep = pd.concat([dep] + best, ignore_index=True)
BASE = [m for m in dep.method.unique() if m != "AgentQO"]

# best baseline per cell (after the fact): feasible first, then lowest true cost; not tested
key = ["variant", "budget", "setting", "seed", "d", "c"]
bb = dep[dep.method.isin([m for m in BASE if m != "SCOPE best eps"])].sort_values(key + ["feasible", "cost", "method"],
                                                                                    ascending=[True] * 6 + [False, True, True])
bb = bb.drop_duplicates(key).assign(method="best baseline (after the fact)")
dep = pd.concat([dep, bb], ignore_index=True)
write(dep, "deployments.csv")


# ------------------------------------------------------------------ statistics
def boot(clusters: pd.DataFrame, num: str, den: str, seed: int = 0):
    rng = np.random.default_rng(seed)
    n, d = clusters[num].to_numpy(float), clusters[den].to_numpy(float)
    idx = rng.integers(0, len(n), size=(NB, len(n)))
    with np.errstate(invalid="ignore", divide="ignore"):
        st = n[idx].sum(1) / d[idx].sum(1)
    return float(n.sum() / d.sum()) if d.sum() else float("nan"), float(np.nanpercentile(st, 2.5)), float(np.nanpercentile(st, 97.5))


def compare(v: str, b: str, m: str, sub=None) -> dict:
    A = dep[(dep.variant == v) & (dep.budget == b) & (dep.method == "AgentQO")].set_index(key[2:])
    B = dep[(dep.variant == v) & (dep.budget == b) & (dep.method == m)].set_index(key[2:])
    j = A.join(B, lsuffix="_a", rsuffix="_b", how="inner")
    if sub is not None:
        j = j[sub(j)]
    j["both"] = j.feasible_a & j.feasible_b
    j["lr"] = np.where(j.both, j.log_cost_a - j.log_cost_b, 0.0)
    cl = j.groupby(["setting", "seed"]).agg(lr=("lr", "sum"), both=("both", "sum"), fa=("feasible_a", "sum"),
                                            fb=("feasible_b", "sum"), n=("both", "size"))
    cl["dfeas"] = cl.fa - cl.fb
    d1, d1lo, d1hi = boot(cl, "lr", "both")
    d2, d2lo, d2hi = boot(cl, "dfeas", "n")
    per = j[j.both].groupby("setting").lr.mean()
    return {"variant": v, "budget": b, "comparator": m, "cells": len(j), "both_feasible": int(j.both.sum()),
            "D1_mean_log": d1, "D1_lo": d1lo, "D1_hi": d1hi, "D1_pct": 100 * (math.exp(d1) - 1) if d1 == d1 else float("nan"),
            "D1_holds": bool(d1 < 0 and d1hi < 0), "feas_agentqo": float(j.feasible_a.mean()), "feas_b": float(j.feasible_b.mean()),
            "D2_diff": d2, "D2_lo": d2lo, "D2_hi": d2hi, "D2_holds": bool(d2lo >= -0.05),
            "DEP": bool(d1 < 0 and d1hi < 0 and d2lo >= -0.05),
            "same_deployment": float(((j.plan_a == j.plan_b) & (j.placement_a == j.placement_b)).mean()),
            "both_all_large": float(((j.plan_a == "all_large") & (j.plan_b == "all_large")).mean()),
            "fallback_b": float(j.fallback_b.mean()), "fallback_agentqo": float(j.fallback_a.mean()),
            "per_setting_D1": ";".join(f"{s}:{v_:+.3f}" for s, v_ in per.items()),
            "settings_negative": int((per < 0).sum()), "settings": int(len(per))}


stats = []
for v in VARIANTS:
    for b in BUDGETS:
        for m in BASE + ["best baseline (after the fact)"]:
            try:
                stats.append(compare(v, b, m))
                if v == "primary":   # flags: without cells where B fell back; leave one setting out
                    stats.append({**compare(v, b, m, lambda j: ~j.fallback_b), "variant": "primary, B not fallback"})
                    for s in SETTINGS:
                        stats.append({**compare(v, b, m, lambda j, s=s: j.index.get_level_values("setting") != s),
                                      "variant": f"primary, without {s}"})
            except Exception:
                crashes.append(f"stats {v} {b} {m}: {traceback.format_exc()}")
st = pd.DataFrame(stats)
write(st, "tests.csv")
summ = dep.groupby(["variant", "budget", "method"]).agg(
    deployments=("feasible", "size"), feasible=("feasible", "mean"), cost_over_oracle=("ratio", "mean"),
    fallback=("fallback", "mean"), empty_list=("empty_list", "mean")).reset_index()
summ["cost_over_oracle_feasible"] = summ.apply(lambda r: dep[(dep.variant == r.variant) & (dep.budget == r.budget)
                                                               & (dep.method == r.method) & dep.feasible].ratio.mean(), axis=1)
summ["fallbacks"] = dep.groupby(["variant", "budget", "method"]).fallback.sum().values
write(summ, "methods.csv")
percell = dep.groupby(["variant", "budget", "method", "d", "c"]).agg(feasible=("feasible", "mean"), cost_over_oracle=("ratio", "mean"),
                                                                     fallback=("fallback", "mean")).reset_index()
write(percell, "per_cell.csv")
excl = pd.DataFrame([{"truth": tr, "setting": s, "excluded_cells": cells(s, tr)[1]} for tr in ("acc", "new")
                     for s in SETTINGS if not (tr == "new" and s == "math_q3_14")])
write(excl, "excluded_cells.csv")
s6 = pd.DataFrame(S6)
s6["err"] = (s6.pred_tput / s6.meas_tput - 1).abs()
s6g = s6.groupby(["setting", "placement"]).agg(plans=("err", "size"), mape=("err", "mean"),
                                               within10=("err", lambda e: float((e <= 0.10).mean()))).reset_index()
write(s6, "s6_latsim_throughput.csv")
write(s6g, "s6_latsim_throughput_summary.csv")
(OUT / "crashes.txt").write_text(HEAD + "\n" + ("\n".join(crashes) if crashes else "no crash\n"))
pd.set_option("display.width", 250)
cols = ["comparator", "both_feasible", "D1_mean_log", "D1_lo", "D1_hi", "D1_pct", "D1_holds", "feas_agentqo", "feas_b",
        "D2_diff", "D2_lo", "D2_hi", "D2_holds", "DEP", "settings_negative"]
for v in VARIANTS + ["primary, B not fallback"]:
    for b in BUDGETS:
        print(f"\n== {v}, budget {b}")
        print(st[(st.variant == v) & (st.budget == b)][cols].to_string(index=False, float_format=lambda x: f"{x:.4f}"))
print("\nexcluded cells:", excl.to_dict("records"))
print("crashes:", len(crashes))

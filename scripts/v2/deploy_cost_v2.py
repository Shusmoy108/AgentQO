#!/usr/bin/env python3
"""Registered analysis prereg-deploy2-v1 (prereg/deployment_cost_v2.md; fairness log 200-): fair end-to-end deployment
cost with equal information. Refuses to run unless tag prereg-deploy2-v1 exists and HEAD contains it. Node only.

    third_party/.venvs/main/bin/python scripts/v2/deploy_cost_v2.py     -> results/v2/deploy2/ (DEPLOY2_<date>.md, CSVs)

Every method, AgentQO included, deploys with one rule. Estimate of a reported plan = mean correctness over the (plan,
problem) evaluations the method itself requested in that run (the logging-only reruns, results/v2/deploy2/reruns),
within the budget: the first `evaluations` distinct cells in the order the method requested them (methods that run once
per budget: all cells of that run). A reported plan the method never evaluated has no estimate and is not a candidate.
Candidates = reported plans whose estimate meets the floor; placement and cost from frozen latsim: predicted p95 meets the
ceiling, predicted GPU cost = GPUs needed (cost_model.gpus_for, "needed") / predicted throughput, throughput = N /
simulated makespan (N = 64, K = 16); deploy the lowest predicted cost; else all-large with its placement by the same rule.
Truth, grid, oracle, D1, D2, bootstrap: as prereg-deploy-v1 (scripts/v2/deploy_cost.py).
T1: the same, but placement and cost by true p95 and true cost. T2: AgentQO's safe mode (split confirmation) as its pick.
T3: same deployment / both all-large shares. T4: per-setting D1 signs. 5% budget secondary.
"""
import functools
import heapq
import json
import math
import platform
import socket
import subprocess
import sys
import time
import traceback
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
TAG = "prereg-deploy2-v1"


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


tag = git("rev-parse", "-q", "--verify", f"{TAG}^{{commit}}").stdout.strip()
if not tag or git("merge-base", "--is-ancestor", tag, "HEAD").returncode != 0:
    sys.exit(f"REFUSED: tag {TAG} is missing or HEAD does not contain it")

from agentqo.latsim.fit import betas_for  # noqa: E402
from agentqo.latsim.predict import load_setting  # noqa: E402
from agentqo.latsim.sim import pct, simulate  # noqa: E402
from agentqo.metrics.cost_model import gpus_for, load_prices, measured_throughput_costs  # noqa: E402

D2 = ROOT / "results/v2/deploy2"
RR = D2 / "reruns"
MAT = ROOT / "third_party/.work/matrices"
CPU = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), platform.processor()) \
    if Path("/proc/cpuinfo").exists() else platform.processor()
HEAD = f"# host={socket.gethostname()} cpu={CPU} commit={git('rev-parse', 'HEAD').stdout.strip()} tag={TAG}@{tag}"
SETTINGS = ["hotpot_iso_q15_7", "hotpot_q15_7", "math_granite", "math_phi", "math_q15_7", "math_q3_14"]
PLACEMENTS = ("separate", "shared")
K, D, C, BUDGETS, SEEDS, NB = 16, (1.34, 3, 5, 10), (1.0, 1.25, 1.5, 2.0), ("0.1", "0.05"), list(range(20)), 10_000
RATE = load_prices(ROOT / "configs/v2_prices.yaml")["gpu_hour_usd"]
CFG = json.loads((D2 / "registration_choices.json").read_text())   # committed before the tag: random-questions variant
RANDOM_Q = CFG["random_questions"]                                  # "agentopt/random_questions" (default) or "..._3d"
# comparator -> (family, method) of the reruns; same comparators as prereg-deploy-v1
COMPARATORS = {"CC-Gittins 2obj": ("agentopt", "cc_gittins"), "CC-Gittins 3obj": ("agentopt", "cc_gittins_3d"),
               "MALBO": ("malbo", "botorch_qlogehvi"), "SCOPE": ("scope", "SCOPEOptimizer"),
               "LLMSelector": ("llmselector", "official_no_diagnoser"), "APE-k 3obj": ("agentopt", "ape_k_3d"),
               "random questions": tuple(RANDOM_Q.split("/"))}
OBS = {"cc_gittins": {"offline_radial_gittins.py:2170", "offline_radial_gittins.py:3359"},          # fairness log 200, 202
       "cc_gittins_3d": {"offline_three_objective_gittins.py:186"}, "ape_k_3d": {"offline_pareto_baselines.py:210"},
       "random_questions_3d": {"offline_three_objective_random_search.py:85"},
       "random_questions": {"offline_multiobjective_random_search.py:213"},
       "official_no_diagnoser": {"llmselector:generate"}}
PER_BUDGET = {"ape_k_3d", "random_questions", "agentqo"}           # one run per budget; the others run once per seed


def write(df: pd.DataFrame, name: str) -> None:
    with open(D2 / name, "w") as f:
        f.write(HEAD + "\n")
        df.to_csv(f, index=False)


# ------------------------------------------------------------------ Step 3 exclusions (byte-identical check)
chk = pd.read_csv(D2 / "check_reruns.csv")
bad = chk[(chk.identical.astype(str) != "True") | (chk.log_ok.astype(str) != "True")]
EXCLUDED = {f"{f}:{m}": "mismatched or invalid log: " + ";".join(sorted(set(g.setting + "/" + g.job)))[:200]
            for (f, m), g in bad.groupby(["family", "method"])}
if "agentqo:agentqo" in EXCLUDED:
    sys.exit("STOP: AgentQO's reruns are not byte-identical; DEP2 cannot run (report to the PI)")


def makespan(lat, k):
    """The closed loop of sim.simulate: the first k problems start at 0; each later one when the earliest running one ends."""
    ends = list(lat[:k])
    heapq.heapify(ends)
    for x in lat[k:]:
        heapq.heappush(ends, heapq.heappop(ends) + x)
    return max(ends)


# ------------------------------------------------------------------ truth, latsim predictions, matrices
cov = pd.read_csv(ROOT / "results/latsim/X1_coverage.csv")
params = json.loads((ROOT / "results/latsim/params.json").read_text())
pred_csv = pd.read_csv(ROOT / "results/latsim/predictions.csv")
pred_csv = pred_csv[pred_csv.k == K].set_index(["setting", "plan", "placement"]).pred_p95
TR = {}
for s in SETTINGS:
    tab = pd.read_parquet(ROOT / f"results/v2/B/tables/{s}.parquet")
    nmod = tab.drop_duplicates("plan").set_index("plan").genome.map(lambda g: len(set(g)))
    acc = tab[tab.split == "eval"].groupby("plan").correct.mean()
    summ = pd.concat([pd.read_csv(ROOT / "results/v2" / f) for f in cov[cov.setting == s].summary])
    summ = summ[summ.k == K]
    cost = pd.DataFrame(measured_throughput_costs(summ.to_dict("records"), RATE, "needed", nmod.to_dict())
                        ).set_index(["plan", "placement"]).gpu_usd_throughput
    p95 = summ.groupby(["plan", "placement"]).p95_s.mean()
    plans = sorted(summ.plan.unique())
    probs = load_setting(str(ROOT / "results/v2"), s)
    pp95, pcost = {}, {}
    for p in plans:
        models = sorted({c[0] for pr in probs[p] for c in pr})
        for pl in PLACEMENTS:
            lat = simulate(probs[p], params["models"], K, betas_for(models, pl, params))
            if abs(pct(lat, 0.95) - pred_csv[(s, p, pl)]) > 1e-9:
                sys.exit(f"STOP: frozen latsim p95 does not reproduce predictions.csv for {s} {p} {pl}")
            pp95[(p, pl)] = pct(lat, 0.95)
            pcost[(p, pl)] = gpus_for(pl, int(nmod[p]), "needed") * (makespan(lat, K) / len(lat)) * RATE / 3600
    meta = json.loads((MAT / s / "metadata.json").read_text())
    am = pd.read_csv(MAT / s / "accuracy_matrix.csv", index_col=0)
    row = {meta["plans"][m]: i for i, m in enumerate(am.index)}
    corr = am.to_numpy(float)
    assert all(abs(corr[row[p]].mean() - acc[p]) < 1e-12 for p in plans), f"matrix and table accuracy differ: {s}"
    TR[s] = dict(plans=plans, acc=acc, p95={k: p95[k] for k in cost.index}, cost=cost.to_dict(), pp95=pp95, pcost=pcost,
                 row=row, corr=corr)
    print(f"{s}: truth and latsim ready ({len(plans)} plans)", flush=True)


def cells(s: str):
    t, out, excl = TR[s], [], 0
    for d in D:
        for c in C:
            floor, ceil = t["acc"]["all_large"] - d / 100, c * t["p95"][("all_large", "separate")]
            ok = [t["cost"][(p, pl)] for p in t["plans"] for pl in PLACEMENTS
                  if t["acc"][p] >= floor and t["p95"][(p, pl)] <= ceil]
            if ok:
                out.append((d, c, floor, ceil, min(ok)))
            else:
                excl += 1
    return out, excl


def deploy(s, est: dict, floor, ceil, rule):
    """rule 'pred' (registered: latsim p95 and cost) or 'true' (T1). Returns (plan, placement, fallback)."""
    t = TR[s]
    p95, cost = (t["p95"], t["cost"]) if rule == "true" else (t["pp95"], t["pcost"])
    opts = [(cost[(p, pl)], p, i) for p, e in est.items() if e >= floor for i, pl in enumerate(PLACEMENTS)
            if p95[(p, pl)] <= ceil]
    if opts:
        _, p, i = min(opts)
        return p, PLACEMENTS[i], False
    ok = [(cost[("all_large", pl)], i) for i, pl in enumerate(PLACEMENTS) if p95[("all_large", pl)] <= ceil]
    i = min(ok)[1] if ok else min((p95[("all_large", pl)], i) for i, pl in enumerate(PLACEMENTS))[1]
    return "all_large", PLACEMENTS[i], True


# ------------------------------------------------------------------ reruns: reported plans and requested evaluations
def rerun_rows(fam: str, m: str) -> pd.DataFrame:
    x = pd.concat(pd.read_csv(f, keep_default_na=False) for s in SETTINGS for f in sorted((RR / fam / m / s).glob("*.csv"))
                  if not f.name.endswith(".evals.csv"))
    x = x[~x.method.astype(str).str.contains("[ref_free]", regex=False)]
    x["budget"] = pd.to_numeric(x.budget, errors="coerce").map(lambda v: f"{v:g}" if v == v else "")
    x = x[x.budget.isin(BUDGETS) & x.seed.isin(SEEDS)]
    x["eps"] = x.eps.astype(str)
    assert not x.duplicated(["setting", "seed", "budget", "eps"]).any(), (fam, m)
    return x


_logs = {}


def log_cells(fam, m, s, seed, budget, eps):
    """Distinct observed cells of the run, in request order, as (plan, col)."""
    key = "all" if fam in ("agentqo", "llmselector") else f"s{seed}" + (f"_e{eps}" if fam == "scope" else "")
    f = RR / fam / m / s / f"{key}.evals.csv"
    if f not in _logs:
        runs = defaultdict(dict)
        for r in pd.read_csv(f, dtype={"run": str, "plan": str, "site": str}).itertuples(index=False):
            if m in OBS and r.site not in OBS[m]:
                continue
            runs[r.run].setdefault((r.plan, int(r.col)), None)
        _logs[f] = {k: list(v) for k, v in runs.items()}
    if m in PER_BUDGET:
        lab = f"s{seed}_b{budget}"
    elif fam == "scope":
        lab = f"s{seed}_e{float(eps)}"
    else:
        lab = f"s{seed}"
    return _logs[f].get(lab, [])


@functools.lru_cache(maxsize=None)
def _alloc(f: Path) -> pd.DataFrame:
    al = pd.read_csv(f, dtype={"run": str, "plan": str, "site": str})
    return al[al.site == "llmselector:allocation"]


def recommended(fam, m, r) -> list:
    """Plans the method may deploy at this budget: its reported plans; for LLMSelector every allocation recommended so far
    (logged allocation after each iteration with the cells evaluated by then; fairness log 203). SCOPE's rows already list
    every recommendation so far."""
    if m != "official_no_diagnoser":
        return plan_list(r.plans)
    al = _alloc(RR / fam / m / r.setting / "all.evals.csv")
    al = al[(al.run == f"s{r.seed}") & (al.col <= int(r.evaluations))]
    assert r.plans in set(al.plan), (r.setting, r.seed, r.budget)
    return list(dict.fromkeys(al.plan))


def estimates(fam, m, r) -> dict:
    t = TR[r.setting]
    cl = log_cells(fam, m, r.setting, int(r.seed), r.budget, r.eps)
    n = int(r.evaluations)
    if len(cl) < n or (m in PER_BUDGET and len(cl) != n):
        raise RuntimeError(f"log has {len(cl)} cells, row says {n}: {fam}:{m} {r.setting} s{r.seed} b{r.budget} e{r.eps}")
    by = defaultdict(list)
    for p, c in cl[:n]:
        by[p].append(t["corr"][t["row"][p], c])
    return {p: float(np.mean(by[p])) for p in recommended(fam, m, r) if by.get(p)}


def plan_list(v) -> list:
    return [p for p in str(v).split(";") if p]


SPLIT = pd.read_csv(ROOT / "results/split_confirmation/raw/runs.csv", keep_default_na=False)
SPLIT = SPLIT[(SPLIT.arm == "AQ-split") & (SPLIT.ref == "large")]
SPLIT["budget"] = SPLIT.budget.map(lambda v: f"{float(v):g}")


def run_method(variant, name, fam, m, rows, rule, est_fn):
    out = []
    for r in rows.itertuples(index=False):
        s = r.setting
        t = TR[s]
        est = est_fn(r)
        plans = plan_list(r.plans)
        assert set(plans) | set(est) <= set(t["plans"]), (name, s, set(plans) | set(est) - set(t["plans"]))
        for d, c, floor, ceil, oracle in cells(s)[0]:
            p, pl, fb = deploy(s, est, floor, ceil, rule)
            feas = bool(t["acc"][p] >= floor and t["p95"][(p, pl)] <= ceil)
            out.append({"variant": variant, "method": name, "budget": r.budget, "eps": r.eps, "setting": s,
                        "seed": int(r.seed), "d": d, "c": c, "plan": p, "placement": pl, "fallback": fb,
                        "reported": len(plans), "with_estimate": len(est), "feasible": feas, "cost": t["cost"][(p, pl)],
                        "oracle": oracle})
    return out


dep, crashes, check = [], [], []
AQ = rerun_rows("agentqo", "agentqo")
for r in AQ.itertuples(index=False):   # AgentQO's own est column = the log-based estimate (mapping check)
    e = estimates("agentqo", "agentqo", r)
    reg = dict(zip(plan_list(r.plans), [float(v) for v in str(r.est).split(";") if v]))
    check.append(max((abs(e[p] - reg[p]) for p in reg), default=0.0))
if max(check) > 1e-12:
    sys.exit(f"STOP: AgentQO's log-based estimates differ from its est column (max {max(check):.2e})")
for v, rule in (("primary", "pred"), ("T1", "true")):
    dep += run_method(v, "AgentQO", "agentqo", "agentqo", AQ, rule, lambda r: estimates("agentqo", "agentqo", r))
    for name, (fam, m) in COMPARATORS.items():
        if f"{fam}:{m}" in EXCLUDED:
            continue
        try:
            x = rerun_rows(fam, m)
            fn = lambda r, fam=fam, m=m: estimates(fam, m, r)  # noqa: E731
            if name == "SCOPE":
                for e, g in x.groupby("eps"):
                    dep += run_method(v, f"SCOPE eps{float(e):g}", fam, m, g, rule, fn)
            else:
                dep += run_method(v, name, fam, m, x, rule, fn)
        except Exception:                                   # logged; fixed only for technical reasons (fairness log)
            crashes.append(f"{v} {name}: {traceback.format_exc()}")
            print(f"CRASH {v} {name}", flush=True)
    print(f"{v}: deployments computed", flush=True)
# T2: AgentQO's safe mode (split confirmation pick and its own split-B accuracy), baselines as in primary
aq = SPLIT[SPLIT.setting.isin(SETTINGS) & SPLIT.budget.isin(BUDGETS) & (SPLIT.pick != "")].copy()
aq = aq.assign(plans=aq.pick, eps="")
assert not aq.duplicated(["setting", "seed", "budget"]).any()
dep += run_method("T2", "AgentQO", None, None, aq, "pred", lambda r: {r.pick: float(r.B_acc)})
dep += [{**d, "variant": "T2"} for d in dep if d["variant"] == "primary" and d["method"] != "AgentQO"
        and d["setting"] in set(aq.setting)]
dep = pd.DataFrame(dep)
dep["log_cost"] = np.log(dep.cost)
dep["ratio"] = dep.cost / dep.oracle

best = []   # SCOPE best eps per (variant, setting, budget), after the fact, as prereg-deploy-v1
for (v, s, b), g in dep[dep.method.str.startswith("SCOPE eps")].groupby(["variant", "setting", "budget"]):
    sc = {m: (-h.feasible.mean(), h[h.feasible].log_cost.mean() if h.feasible.any() else 1e9, float(m[9:]))
          for m, h in g.groupby("method")}
    best.append(g[g.method == min(sc, key=sc.get)].assign(method="SCOPE best eps"))
dep = pd.concat([dep] + best, ignore_index=True)
BASE = [m for m in dep.method.unique() if m != "AgentQO"]
key = ["variant", "budget", "setting", "seed", "d", "c"]
bb = dep[dep.method.isin([m for m in BASE if m != "SCOPE best eps"])].sort_values(key + ["feasible", "cost", "method"],
                                                                                    ascending=[True] * 6 + [False, True, True])
bb = bb.drop_duplicates(key).assign(method="best baseline (after the fact)")
dep = pd.concat([dep, bb], ignore_index=True)
write(dep, "deployments.csv")


# ------------------------------------------------------------------ statistics (as prereg-deploy-v1)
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
    pc = lambda x: 100 * (math.exp(x) - 1) if x == x else float("nan")  # noqa: E731
    return {"variant": v, "budget": b, "comparator": m, "cells": len(j), "both_feasible": int(j.both.sum()),
            "D1_mean_log": d1, "D1_lo": d1lo, "D1_hi": d1hi, "D1_pct": pc(d1), "D1_pct_lo": pc(d1lo), "D1_pct_hi": pc(d1hi),
            "D1_holds": bool(d1 < 0 and d1hi < 0), "feas_agentqo": float(j.feasible_a.mean()), "feas_b": float(j.feasible_b.mean()),
            "D2_diff": d2, "D2_lo": d2lo, "D2_hi": d2hi, "D2_holds": bool(d2lo >= -0.05),
            "DEP2": bool(d1 < 0 and d1hi < 0 and d2lo >= -0.05),
            "same_deployment": float(((j.plan_a == j.plan_b) & (j.placement_a == j.placement_b)).mean()),
            "both_all_large": float(((j.plan_a == "all_large") & (j.plan_b == "all_large")).mean()),
            "fallback_b": float(j.fallback_b.mean()), "fallback_agentqo": float(j.fallback_a.mean()),
            "per_setting_D1": ";".join(f"{s}:{v_:+.3f}" for s, v_ in per.items()),
            "settings_negative": int((per < 0).sum()), "settings": int(len(per))}


stats = []
for v in ("primary", "T1", "T2"):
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
    fallback=("fallback", "mean"), fallbacks=("fallback", "sum")).reset_index()
summ["cost_over_oracle_feasible"] = summ.apply(lambda r: dep[(dep.variant == r.variant) & (dep.budget == r.budget)
                                                               & (dep.method == r.method) & dep.feasible].ratio.mean(), axis=1)
write(summ, "methods.csv")
write(dep.groupby(["variant", "budget", "method", "d", "c"]).agg(feasible=("feasible", "mean"), cost_over_oracle=("ratio", "mean"),
                                                                 fallback=("fallback", "mean")).reset_index(), "per_cell.csv")
excl = pd.DataFrame([{"setting": s, "excluded_cells": cells(s)[1]} for s in SETTINGS])
write(excl, "excluded_cells.csv")
(D2 / "crashes.txt").write_text(HEAD + "\n" + ("\n".join(crashes) if crashes else "no crash\n"))


# ------------------------------------------------------------------ report
def f1(x):
    return f"{x:+.1f}"


def tbl(df, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    return out + ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in df.to_dict("records")]


def verdicts(v, b):
    x = st[(st.variant == v) & (st.budget == b)]
    return pd.DataFrame([{"comparator": r.comparator,
                          "D1: cost AgentQO vs B": f"{f1(r.D1_pct)}% [{f1(r.D1_pct_lo)}, {f1(r.D1_pct_hi)}]",
                          "cells both feasible": r.both_feasible,
                          "D2: feasible AgentQO / B": f"{100 * r.feas_agentqo:.1f}% / {100 * r.feas_b:.1f}%",
                          "D2 diff": f"{100 * r.D2_diff:+.1f} [{100 * r.D2_lo:+.1f}, {100 * r.D2_hi:+.1f}]",
                          "D1": "holds" if r.D1_holds else "fails", "D2": "holds" if r.D2_holds else "fails",
                          "DEP2": "HOLDS" if r.DEP2 else "fails", "same pair (T3)": f"{100 * r.same_deployment:.0f}%",
                          "both all-large (T3)": f"{100 * r.both_all_large:.0f}%",
                          "T4: settings with D1 < 0": f"{r.settings_negative}/{r.settings}"} for r in x.itertuples()])


md = [f"# DEP2: fair end-to-end deployment test, equal information (prereg-deploy2-v1)", HEAD[2:], "",
      f"Run {time.strftime('%Y-%m-%d %H:%M:%S %Z')}. Registration: prereg/deployment_cost_v2.md (tag {TAG}). "
      f"Excluded comparators (Step 3): {', '.join(f'{k} ({v})' for k, v in EXCLUDED.items()) or 'none'}. "
      f"Random questions = {RANDOM_Q}. Crashes: {len(crashes)}.", "",
      "## Registered tests, budget 10% (primary)", ""]
cols = list(verdicts("primary", "0.1").columns)
md += tbl(verdicts("primary", "0.1"), cols)
md += ["", "D1 = mean of log(cost AgentQO / cost B) over cells where both are truly feasible, shown as % cost difference "
       "(negative = AgentQO cheaper) with the 95% cluster-bootstrap interval; D1 holds if the upper end is below 0. "
       "D2 = feasible-rate difference; holds if its lower end is at least -5 points. 'SCOPE best eps' and 'best baseline' "
       "are chosen after the fact.", "", "## Budget 5% (secondary)", ""]
md += tbl(verdicts("primary", "0.05"), cols)
m10 = summ[(summ.variant == "primary")].copy()
m10["cost / oracle"] = m10.cost_over_oracle.map(lambda x: f"{x:.3f}")
m10["cost / oracle, feasible only"] = m10.cost_over_oracle_feasible.map(lambda x: f"{x:.3f}")
m10["feasible"] = m10.feasible.map(lambda x: f"{100 * x:.1f}%")
m10["fallback rate"] = m10.fallback.map(lambda x: f"{100 * x:.1f}%")
md += ["", "## Mean cost relative to the oracle, and fallback rate, per method (primary)", ""]
md += tbl(m10, ["budget", "method", "deployments", "feasible", "cost / oracle", "cost / oracle, feasible only", "fallback rate", "fallbacks"])
md += ["", "## T1: true latency and true cost for placement (plan sets and accuracy estimates only), not tested", ""]
md += tbl(verdicts("T1", "0.1"), cols)
md += ["", "## T2: AgentQO's safe mode as its pick (baselines as primary), not tested", ""]
md += tbl(verdicts("T2", "0.1"), cols)
md += ["", "## Flags (primary, 10%)", ""]
for r in st[(st.variant == "primary") & (st.budget == "0.1")].itertuples():
    nf = st[(st.variant == "primary, B not fallback") & (st.budget == "0.1") & (st.comparator == r.comparator)].iloc[0]
    loo = st[st.variant.str.startswith("primary, without") & (st.budget == "0.1") & (st.comparator == r.comparator)]
    md.append(f"- {r.comparator}: DEP2 {'HOLDS' if r.DEP2 else 'fails'}; B fell back in {100 * r.fallback_b:.1f}% of cells "
              f"(AgentQO {100 * r.fallback_agentqo:.1f}%); without B's fallback cells D1 {f1(nf.D1_pct)}% "
              f"[{f1(nf.D1_pct_lo)}, {f1(nf.D1_pct_hi)}] ({'holds' if nf.D1_holds else 'fails'}), DEP2 "
              f"{'holds' if nf.DEP2 else 'fails'}; leave one setting out: DEP2 holds in {int(loo.DEP2.sum())}/{len(loo)}.")
md += ["", f"Excluded requirement cells (no pair truly meets both limits): "
       f"{', '.join(f'{r.setting} {r.excluded_cells}' for r in excl.itertuples())}.", "",
       "Files: deployments.csv, tests.csv (all variants and flags), methods.csv, per_cell.csv, excluded_cells.csv, crashes.txt."]
(D2 / f"DEPLOY2_{time.strftime('%Y%m%d')}.md").write_text("\n".join(md) + "\n")
print("\n".join(md))

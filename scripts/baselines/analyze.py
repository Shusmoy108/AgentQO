"""Every metric, the HB1-HB4 verdicts and the figures, from the replay tables and results/v2/B/raw only.

    third_party/.venvs/main/bin/python scripts/baselines/analyze.py
Writes results/v2/B/{metrics/*.csv, hb/*.csv, figures/*.png, summary_tables.md}. Deterministic (bootstrap seed 0).
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines import metrics as M  # noqa: E402
from agentqo.baselines import tables as T  # noqa: E402
from agentqo.baselines.agentqo_method import CONFIG, split_confirm  # noqa: E402
from agentqo.baselines.shapley_exact import shapley_agents  # noqa: E402
from agentqo.search.ground_truth import hv2, hv3, pareto_mask  # noqa: E402

B = ROOT / "results" / "v2" / "B"
RAW = B / "raw"
PARTS = ROOT / "third_party" / ".work" / "raw_parts"
SEC = ROOT / "third_party" / ".work" / "raw_parts_secondary"
DECISION = RAW / "_primary_by_decision.txt"   # pairs counted in PRIMARY by PI decision (fairness log 142, 143)
LITERAL = "--literal-cap" in sys.argv          # sensitivity: the cap rule as registered, decision rows left out
OUT = B / "sensitivity_literal_cap" if LITERAL else B
TAU = CONFIG["tau"]
BUDGETS = [0.01, 0.05, 0.10, 0.30]
N_SEEDS = 20                                  # registered seeds 0-19
_DET = B / "configs" / "deterministic.txt"    # methods identical on seeds 0 and 1 (run with seed 0 only; fairness log)
DETERMINISTIC = {x.split("#")[0].strip() for x in _DET.read_text().splitlines()} - {""} if _DET.exists() else set()
CELL_CUTOFF = 0.90                            # flag a run that used < 90% of its allowed cells (fairness log)
NATURAL_STOP = ("scope:", "llmselector:")          # registered: reported at their natural stop in HB3

LABEL = {
    "agentqo": "AgentQO (frozen)",
    "agentopt:cc_gittins": "CC-Gittins (agentopt-research)",
    "agentopt:cc_gittins_3d": "CC-Gittins 3-objective (agentopt-research)",
    "llmselector:official_no_diagnoser": "LLMSelector (official code, no diagnoser)",
    "malbo:botorch_qlogehvi": "MALBO (BoTorch qLogEHVI)",
    "scope:SCOPEOptimizer": "SCOPE (SCOPEOptimizer)",
    "scope:BayesianOptimizer": "Bayesian/cEI (implementation from the SCOPE repo)",
    "scope:ConfigOptimizer": "CONFIG (implementation from the SCOPE repo)",
    "scope:SafeOptimizer": "SafeOpt (implementation from the SCOPE repo)",
    "scope:RandomSearcher": "Random search (implementation from the SCOPE repo)",
    "scope:LLMSelectorOptimizer": "LLMSelector (SCOPE-repo version)",
    "scope:AbacusOptimizer": "Abacus (SCOPE-repo version)",
    "ref:random_search": "Random search (reference)",
    "ref:structural_rule": "Structural rule (reference)",
    "ref:all_small": "all_small (reference)",
    "ref:all_large": "all_large (reference)",
}


def label(m: str) -> str:
    base = m.replace("[ref_free]", "")
    if base.startswith("agentopt:") and base not in LABEL:
        name = base.split(":", 1)[1]
        out = f"{name.replace('_3d', '').upper().replace('_', '-')}{' 3-objective' if name.endswith('_3d') else ''} (agentopt-research)"
    else:
        out = LABEL.get(base, base)
    return out + (" [reference uncharged]" if "[ref_free]" in m else "")


# ------------------------------------------------------------------------------------------------ raw
def merge_parts() -> None:
    """Adapter outputs (one CSV per job) -> results/v2/B/raw/<family>_<method>/<setting>.csv."""
    groups = {}
    for f in sorted(glob.glob(str(PARTS / "*" / "*" / "*" / "*.csv"))):
        fam, m, s = Path(f).parts[-4:-1]
        groups.setdefault((fam, m, s), []).append(f)
    for (fam, m, s), fs in groups.items():
        d = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fs], ignore_index=True)
        out = RAW / f"{fam}_{m}" / f"{s}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        d.sort_values(["method", "seed", "eps", "budget"], key=lambda c: c.map(str), kind="stable").to_csv(out, index=False)


def decision_rows(have: pd.DataFrame) -> pd.DataFrame:
    """Rows of the pairs in _primary_by_decision.txt: seeds 0-19 from raw_parts_secondary, the listed budgets only."""
    out = []
    for ln in DECISION.read_text().splitlines() if DECISION.exists() else []:
        ln = ln.split("#")[0].split()
        if not ln:
            continue
        fam, m, st = ln[0].split(":")
        assert not ((have.method == f"{fam}:{m}") & (have.setting == st)).any(), f"PRIMARY rows exist: {ln[0]}"
        for k in range(20):
            r = pd.read_csv(SEC / fam / m / st / f"s{k}.csv", dtype=str, keep_default_na=False)
            r = r[r.budget.isin(ln[1:])]
            assert sorted(r.budget) == sorted(ln[1:]), (ln[0], k, list(r.budget))
            out.append(r)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def load_raw() -> pd.DataFrame:
    fs = [f for f in glob.glob(str(RAW / "*" / "*.csv")) if "/atlas/" not in f and not f.endswith("_jobs.csv")]
    d = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fs], ignore_index=True)
    if not LITERAL:
        d = pd.concat([d, decision_rows(d)], ignore_index=True)
    d["evaluations"] = d.evaluations.astype(float)
    return d


# ------------------------------------------------------------------------------------------- metrics
def score(d: pd.DataFrame, tabs: dict) -> pd.DataFrame:
    out = []
    for r in d.itertuples(index=False):
        t = tabs[r.setting]
        rows = [t.plans.index(p) for p in r.plans.split(";")] if r.plans else []
        gd, igd = M.gd_igd(t, rows)
        try:                                            # allowed cells E at a numeric budget; none for "natural" / "any"
            E = int(np.floor(float(r.budget) * t.P * t.Q + 1e-9))
        except ValueError:
            E = 0
        out.append({"allowed_cells": E or np.nan, "cells_used_frac": r.evaluations / E if E else np.nan,
                    "under_cutoff": float(r.evaluations < CELL_CUTOFF * E) if E else np.nan,
                    "hv_ratio": M.hv_ratio(t, rows) if rows else 0.0,
                    "hv_ratio_repo": M.hv_ratio(t, rows, ref=1.0) if rows else 0.0,
                    "gd": gd, "igd": igd, "n_plans": len(set(rows)), "eval_frac": r.evaluations / (t.P * t.Q)})
    return pd.concat([d.reset_index(drop=True), pd.DataFrame(out)], axis=1)


def pooled_two_ways(s: pd.DataFrame) -> pd.DataFrame:
    """Pooled HV ratio per (method, eps, budget), two ways: hv_primary = mean over settings of each setting's mean over
    the seeds it has; hv_secondary = the same over the settings with all 20 seeds only (deterministic methods and
    seedless references count as complete). fewer_seeds lists the settings left out of the secondary."""
    per = s.groupby(["method", "eps", "budget", "setting"]).agg(
        hv=("hv_ratio", "mean"), n=("seed", "nunique"), seedless=("seed", lambda x: (x == "").all())).reset_index()
    per["full"] = (per.n >= N_SEEDS) | per.method.map(is_det) | per.seedless
    rows = []
    for (m, e, b), g in per.groupby(["method", "eps", "budget"]):
        f = g[g.full]
        rows.append({"method": m, "eps": e, "budget": b, "hv_primary": g.hv.mean(), "settings_primary": len(g),
                     "hv_secondary": f.hv.mean() if len(f) else np.nan, "settings_secondary": len(f),
                     "fewer_seeds": "; ".join(f"{r.setting} ({r.n})" for r in g[~g.full].itertuples())})
    return pd.DataFrame(rows)


def is_baseline(m: str) -> bool:
    return m != "agentqo" and "[ref_free]" not in m


# ------------------------------------------------------------------------------------------------ HB1
def hb1(s: pd.DataFrame) -> tuple:
    rows, diffs = [], {}
    for b in (0.05, 0.10):
        x = s[s.budget.isin([str(b), "any"])]           # "any": the references that use no evaluations
        for st, g in x.groupby("setting"):
            means = g.groupby(["method", "eps"]).hv_ratio.mean()
            ours = means.loc[("agentqo", "")]
            base = means[[is_baseline(m) for m, _ in means.index]]
            (bm, be), best = base.idxmax(), base.max()
            pub = base[[not m.startswith("ref:") for m, _ in base.index]]
            if pub.empty:                                   # no published baseline finished on this setting
                pub = pd.Series([np.nan], index=pd.MultiIndex.from_tuples([("none", "")]))
            rows.append({"budget": b, "setting": st, "agentqo": ours, "best_baseline": label(bm) + (f" eps={be}" if be else ""),
                         "best_hv": best, "gap": ours - best, "within_0.02": ours >= best - 0.02,
                         "best_published": "none" if pub.isna().all() else label(pub.idxmax()[0]) + (f" eps={pub.idxmax()[1]}" if pub.idxmax()[1] else ""),
                         "best_published_hv": pub.max(), "within_0.02_published": ours >= pub.max() - 0.02})
            diffs.setdefault(b, {})[st] = p = paired(g, bm, be, "hv_ratio")
            rows[-1]["best_baseline_seeds"] = p["seeds"]
    return pd.DataFrame(rows), diffs


def is_det(m: str) -> bool:
    """Deterministic by the seed-0 vs seed-1 check (configs/deterministic.txt): run with seed 0 only, compared with every seed."""
    return m.replace("[ref_free]", "") in DETERMINISTIC


def paired(g: pd.DataFrame, m: str, e: str, col: str):
    """One setting, AgentQO against method m (eps e). None if m has no run there. Otherwise: mean_diff = AgentQO mean minus
    m's mean over the seeds each has (PRIMARY); full = seed-by-seed differences over the 20 registered seeds, or None if
    m has fewer (SECONDARY); seeds = m's seed count. A method without seeds (references) or deterministic by the seed
    check is compared with every AgentQO seed."""
    a = g[g.method == "agentqo"].groupby("seed")[col].mean()
    o = g[(g.method == m) & (g.eps == e)].groupby("seed")[col].mean()
    if o.empty:
        return None
    if list(o.index) == [""] or is_det(m):
        return {"mean_diff": a.mean() - o.mean(), "full": (a - o.mean()).to_numpy(), "seeds": "deterministic"}
    c = a.index.intersection(o.index)
    return {"mean_diff": a.mean() - o.mean(), "full": (a[c] - o[c]).to_numpy() if len(c) == N_SEEDS else None,
            "seeds": len(o)}


def compare(pairs: dict) -> dict:
    """pairs: setting -> paired(...). Both analyses use the same settings for both methods:
    PRIMARY: every setting where both ran, each as its per-setting mean difference (a capped setting counts with the
    seeds it has), bootstrap over settings. SECONDARY: only the settings where both have all 20 seeds, seed-paired,
    bootstrap over settings x seeds. Settings with fewer seeds and settings with no run are listed, never dropped
    silently."""
    nan = (float("nan"), float("nan"))
    ran = {s: p for s, p in pairs.items() if p is not None}
    prim = np.array([[p["mean_diff"]] for p in ran.values()])
    full = [p["full"] for p in ran.values() if p["full"] is not None]
    return {"primary_mean": float(prim.mean()) if len(prim) else float("nan"), "primary_n": len(prim),
            "primary_ci": [float(v) for v in M.bootstrap(prim)] if len(prim) else nan,
            "secondary_mean": float(np.mean(full)) if full else float("nan"), "secondary_n": len(full),
            "secondary_ci": [float(v) for v in M.bootstrap(np.array(full))] if full else nan,
            "fewer_seeds": sorted(f"{s} (n={p['seeds']})" for s, p in ran.items() if p["full"] is None),
            "no_run": sorted(s for s, p in pairs.items() if p is None)}


# ------------------------------------------------------------------------------------------------ HB2
def iso_mean(setting: str, genome: str, prof: pd.DataFrame) -> float:
    g = T.graph(setting)
    p = prof[prof.setting == setting]
    tiers = ["small", "large", "xl"]
    lat = {}
    for a, k in zip(g, genome):
        row = p[(p.role == a) & (p.tier == tiers[int(k)])]
        if row.empty:
            row = p[(p.role == "__llm__") & (p.tier == tiers[int(k)])]
        lat[a] = float(row.mean_s.iloc[0])
    return float(T.critical_path(g, lat))


def hb2_groups(tabs: dict):
    """Every (setting, placement, K) group with measured p95: plans, true accuracy and cost, measured p95, each estimate."""
    prof = pd.read_parquet(B / "tables" / "isolated_profiles.parquet")
    atlas = pd.read_csv(RAW / "atlas" / "latency_estimates.csv")
    for st in sorted(set(prof.setting)):
        t = tabs[st]
        lt = pd.read_parquet(B / "tables" / f"{st}_latency.parquet")
        gen = pd.read_parquet(B / "tables" / f"{st}.parquet", columns=["plan", "genome"]).drop_duplicates("plan").set_index("plan").genome
        at = atlas[atlas.setting == st].set_index("plan")
        for (pl, k), g in lt[lt.flag == "measured"].groupby(["placement", "k"]):
            g = g[g.plan.isin(t.plans) & g.latsim_frozen_p95.notna()].set_index("plan")
            if g.empty:
                continue
            rows = [t.plans.index(p) for p in g.index]
            est = {"latsim": g.latsim_frozen_p95.to_numpy(), "atlas_p99": at.loc[g.index, "atlas_p99_s"].to_numpy(),
                   "atlas_p95": at.loc[g.index, "atlas_p95_s"].to_numpy(),
                   "isolated_mean": np.array([iso_mean(st, gen[p], prof) for p in g.index])}
            yield dict(setting=st, placement=pl, k=int(k), plans=list(g.index), rows=rows, acc=t.acc[rows], usd=t.usd[rows],
                       meas=g.measured_p95.to_numpy(), est=est, cmax=1.1 * t.usd.max(), lmax=1.1 * g.measured_p95.max(),
                       coverage=len(rows) / t.P, primary=int(k) == 16 and pl in ("separate", "shared"))


def select_score(G: dict, e: str, keep=None):
    """3-objective Pareto set on (accuracy, cost, estimated p95) among the candidates, scored by HV on measured p95."""
    idx = np.arange(len(G["rows"])) if keep is None else np.asarray(keep, dtype=int)
    if not len(idx):
        return 0.0, idx
    acc, usd, v, meas = G["acc"][idx], G["usd"][idx], G["est"][e][idx], G["meas"][idx]
    sel = idx[pareto_mask(np.c_[-acc, usd, v])]
    full = hv3(G["acc"], G["usd"], G["meas"], G["cmax"], G["lmax"])
    return hv3(G["acc"][sel], G["usd"][sel], G["meas"][sel], G["cmax"], G["lmax"]) / full, sel


def hb2(tabs: dict) -> tuple:
    groups, detail = [], []
    for G in hb2_groups(tabs):
        rec = {k: G[k] for k in ("setting", "placement", "k", "coverage", "primary")}
        rec["measured_plans"] = len(G["rows"])
        for e, v in G["est"].items():
            rec[f"hv_{e}"], sel = select_score(G, e)
            rec[f"n_{e}"] = len(sel)
            rec[f"under20_{e}"] = float(np.mean(G["meas"][sel] > 1.2 * v[sel]))
            detail += [{"setting": G["setting"], "placement": G["placement"], "k": G["k"], "estimator": e, "plan": G["plans"][i],
                        "estimate_s": v[i], "measured_p95_s": G["meas"][i]} for i in sel]
        groups.append(rec)
    return pd.DataFrame(groups), pd.DataFrame(detail)


def hb2_own(d: pd.DataFrame, tabs: dict) -> pd.DataFrame:
    """Exploratory: the same selection, restricted to each search method's own recommended plans (10% budget; natural
    stop for SCOPE-repo and LLMSelector), registered groups only. Plans without a measured p95 are dropped (coverage)."""
    out = []
    for G in (G for G in hb2_groups(tabs) if G["primary"]):
        x = d[(d.setting == G["setting"]) & ~d.method.str.contains("ref_free", regex=False)]
        x = x[(x.budget == "natural") == x.method.str.startswith(NATURAL_STOP)]
        x = x[x.budget.isin(["0.1", "natural", "any"])]
        pos = {p: i for i, p in enumerate(G["plans"])}
        for r in x.itertuples(index=False):
            rec = r.plans.split(";") if r.plans else []
            keep = sorted({pos[p] for p in rec if p in pos})
            o = {"method": r.method, "eps": r.eps, "seed": r.seed, "setting": G["setting"], "placement": G["placement"],
                 "recommended": len(set(rec)), "measured": len(keep)}
            for e in ("latsim", "atlas_p99", "isolated_mean"):
                o[f"hv_{e}"] = select_score(G, e, keep)[0]
            out.append(o)
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------ HB3
def hb3(d: pd.DataFrame, tabs: dict) -> pd.DataFrame:
    out = []
    for st in T.NEW:
        t = tabs[st]
        x = d[d.setting == st]
        for (m, e), g in x.groupby(["method", "eps"]):
            if "[ref_free]" in m:
                continue
            nat = m.startswith(NATURAL_STOP)
            g = g[g.budget == ("natural" if nat else "0.1")] if not m.startswith("ref:") or m == "ref:random_search" else g
            for r in g.itertuples(index=False):
                rows = [t.plans.index(p) for p in r.plans.split(";")] if r.plans else []
                for c in M.CAPS:
                    cap = M.cap_usd(t, c)
                    seed = int(r.seed) if r.seed != "" else 0
                    pick = split_confirm(t, rows, cap, seed) if m == "agentqo" else M.best_under(t, rows, cap)
                    out.append({"setting": st, "method": m, "eps": e, "seed": r.seed, "cap": c, "budget": r.budget,
                                "pick": t.plans[pick] if pick is not None else "", "regret": M.new_regret(t, pick, cap)})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------ HB4
def hb4(tabs: dict) -> pd.DataFrame:
    out = []
    for st in T.NEW:
        t = tabs[st]
        base = t.acc[t.all_small]
        uv = np.array([t.acc[t.row(np.eye(t.n, dtype=int)[i])] - base for i in range(t.n)])
        sh = shapley_agents(t)
        two = [i for i in range(t.P) if t.genomes[i].max() <= 1]
        for k in (1, 2, 3):
            ok = [i for i in two if t.genomes[i].sum() == k]
            best = t.new_acc[ok].max()
            pu, ps = M.uv_topk(t, k, uv), M.uv_topk(t, k, sh)
            ru, rs = best - t.new_acc[pu], best - t.new_acc[ps]
            out.append({"setting": st, "k": k, "uv_pick": t.plans[pu], "shapley_pick": t.plans[ps], "regret_uv": ru,
                        "regret_shapley": rs, "holds": ru <= rs + TAU, "registered": k in (1, 2),
                        "x11": st in T.X11})
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------------------- constrained
def constrained(d: pd.DataFrame, tabs: dict) -> pd.DataFrame:
    out = []
    single = ("scope:", "llmselector:")
    for r in d.itertuples(index=False):
        if r.budget not in ("0.05", "0.1", "0.3", "natural") or r.method.startswith("ref:all"):
            continue
        t = tabs[r.setting]
        rows = [t.plans.index(p) for p in r.plans.split(";")] if r.plans else []
        est = [float(x) for x in r.est.split(";")] if getattr(r, "est", "") else []
        for eps in M.EPS:
            if r.eps and float(r.eps) != eps:
                continue
            thr = (1 - eps) * t.acc[t.all_large]
            feas = t.acc >= thr - 1e-12
            best = t.usd[feas].min()
            ok = [i for i in rows if feas[i]]
            gap = min(t.usd[ok]) / best if ok else np.nan
            if r.method.startswith(single):
                pick = rows[-1] if rows else None          # their final recommendation / allocation
            elif r.method == "agentqo":
                cand = [i for i, a in zip(rows, est) if a >= thr - 1e-12]
                pick = min(cand, key=lambda i: t.usd[i]) if cand else None
            else:
                pick = "n/a"
            out.append({"method": r.method, "setting": r.setting, "seed": r.seed, "budget": r.budget, "eps": eps,
                        "cost_gap": gap, "feasible_recommended": bool(ok),
                        "final_pick_feasible": (np.nan if pick == "n/a" else float(pick is not None and feas[pick]))})
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------------------------- main
def main():
    merge_parts()
    tabs = {s: T.load(s) for s in T.SETTINGS}
    d = load_raw()
    if "est" not in d:
        d["est"] = ""
    d["est"] = d.est.fillna("")
    s = score(d, tabs)
    (OUT / "metrics").mkdir(parents=True, exist_ok=True)
    (OUT / "hb").mkdir(parents=True, exist_ok=True)
    s.drop(columns=["plans", "est"]).to_csv(OUT / "metrics" / "search_metrics.csv", index=False)
    s["label"] = s.method.map(label)
    summ = (s[s.budget.isin([str(b) for b in BUDGETS] + ["natural"])]
            .groupby(["label", "method", "eps", "budget"])
            .agg(settings=("setting", "nunique"), runs=("hv_ratio", "size"), hv_ratio=("hv_ratio", "mean"),
                 hv_ratio_repo=("hv_ratio_repo", "mean"), gd=("gd", "mean"), igd=("igd", "mean"),
                 eval_frac=("eval_frac", "mean"), cells_used_frac=("cells_used_frac", "mean"),
                 under_cutoff=("under_cutoff", "mean")).reset_index())
    summ = summ.merge(pooled_two_ways(s), on=["method", "eps", "budget"], how="left")
    summ.to_csv(OUT / "metrics" / "pooled_by_method_budget.csv", index=False)
    per = s.groupby(["setting", "method", "eps", "budget"]).agg(
        seeds=("hv_ratio", "size"), hv_ratio=("hv_ratio", "mean"), hv_sd=("hv_ratio", "std"), igd=("igd", "mean"),
        eval_frac=("eval_frac", "mean")).reset_index()
    per.to_csv(OUT / "metrics" / "per_setting.csv", index=False)

    h1, diffs = hb1(s)
    h1.to_csv(OUT / "hb" / "hb1.csv", index=False)
    h1ci = {b: compare(v) for b, v in diffs.items()}
    g2, det = hb2(tabs)
    g2.to_csv(OUT / "hb" / "hb2_groups.csv", index=False)
    own = hb2_own(d, tabs)
    own.to_csv(OUT / "hb" / "hb2_own_plans.csv", index=False)
    det.to_csv(OUT / "hb" / "hb2_selected.csv", index=False)
    h3 = hb3(d, tabs)
    h3.to_csv(OUT / "hb" / "hb3_picks.csv", index=False)
    h4 = hb4(tabs)
    h4.to_csv(OUT / "hb" / "hb4.csv", index=False)
    con = constrained(d, tabs)
    con.to_csv(OUT / "metrics" / "constrained.csv", index=False)
    json.dump({str(k): v for k, v in h1ci.items()}, open(OUT / "hb" / "hb1_ci.json", "w"))
    import report
    report.OUT = OUT
    report.write(s, summ, h1, h1ci, g2, h3, h4, con, tabs, own)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main()

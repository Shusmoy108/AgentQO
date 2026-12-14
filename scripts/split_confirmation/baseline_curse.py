"""EXPLORATORY (fairness log 72): baselines' 10% picks scored on the new run, and their within-run optimism.
Reads exploratory/baseline_cells/*/*.json (baseline_record_all.py), the batch's 10% rows (results/v2/B/raw), the eval and
new tables, and raw/runs.csv for the AQ reference rows. Writes exploratory/baseline_curse.csv and baseline_curse.md.
    third_party/.venvs/main/bin/python scripts/split_confirmation/baseline_curse.py [--skip family:method ...]
--skip: methods stopped by the self-check (entry 72: a mismatch stops that method and is reported; fairness log 123).
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import agentqo.split_confirm as SC  # noqa: E402
from agentqo.split_confirm_score import cluster_ci, load_new  # noqa: E402

TAU, NB = SC.TAU, 10_000
D = ROOT / "results" / "split_confirmation"
X = D / "exploratory"
RAW = ROOT / "results" / "v2" / "B" / "raw"
PARETO = {"agentopt:cc_gittins", "agentopt:cc_gittins_3d", "malbo:botorch_qlogehvi"}


def batch_row(rec):
    d = RAW / rec["method"].replace(":", "_") / f"{rec['setting']}.csv"
    for r in csv.DictReader(d.open()):
        if r["method"] == rec["method"] and int(r["seed"]) == rec["seed"] and r["budget"] in ("0.1", "0.10") and \
                (rec["eps"] is None or float(r["eps"]) == rec["eps"]):
            return r
    raise KeyError(rec["method"], rec["setting"], rec["seed"], rec["eps"])


def share_ci(ok):
    m, lo, hi = cluster_ci(ok.cost_share.to_numpy(float), (ok.setting + "/" + ok.seed.astype(str)).to_numpy(), NB)
    return f"{m:.3f} [{lo:.3f}, {hi:.3f}]"


def rate_ci(ok, col):
    m, lo, hi = cluster_ci(ok[col].astype(float).to_numpy(), (ok.setting + "/" + ok.seed.astype(str)).to_numpy(), NB)
    return f"{m:.1%} [{lo:.1%}, {hi:.1%}]"


def main():
    skip = set(sys.argv[sys.argv.index("--skip") + 1:]) if "--skip" in sys.argv else set()
    tabs = {}
    rows = []
    for f in sorted((X / "baseline_cells").glob("*/*.json")):
        rec = json.loads(f.read_text())
        s, m = rec["setting"], rec["method"]
        if m in skip:
            continue
        b = batch_row(rec)                       # self-check: the replay gives the batch's own 10% answer
        assert int(b["evaluations"]) == rec["evaluations"] and [p for p in b["plans"].split(";") if p] == rec["plans"], f
        if s not in tabs:
            t = SC.load_eval(s)
            tabs[s] = (t, load_new(s, t.plans)["correct"], {p: i for i, p in enumerate(t.plans)}, {k: i for i, k in enumerate(t.tasks)})
        t, newc, pi, ti = tabs[s]
        AL = pi["all_large"]
        c, cost = t.correct, t.cost.mean(1)
        meas = {}
        for p, k in rec["cells"]:
            meas.setdefault(pi[p], set()).add(ti[k])
        s_star, s_new = c[AL].mean(), newc[AL].mean()
        cand = sorted((pi[p] for p in rec["plans"]), key=lambda r: (cost[r], t.plans[r]))
        if m in PARETO:
            prim = next((r for r in cand if meas.get(r) and c[r, sorted(meas[r])].mean() >= s_star - TAU - 1e-12), AL)
            both = lambda r: sorted(meas.get(r, set()) & meas.get(AL, set()))  # noqa: E731
            sec = AL if AL not in meas else next(
                (r for r in cand if both(r) and (c[r, both(r)] - c[AL, both(r)]).mean() >= -TAU - 1e-12), AL)
            picks = [("primary", prim), ("secondary", sec)]
        else:
            picks = [("own", pi[rec["plans"][-1]] if rec["plans"] else None)]
        for rule, p in picks:
            row = {"method": m, "rule": rule, "setting": s, "seed": rec["seed"], "eps": rec["eps"],
                   "all_large_measured": AL in meas, "pick": t.plans[p] if p is not None else ""}
            if p is not None:
                na = newc[p].mean()
                row.update(new_acc=na, all_large_new=s_new,
                           failure_common=bool(na < s_new - TAU),
                           failure_own=bool(na < (1 - rec["eps"]) * s_new) if m.startswith("scope:") else bool(na < s_new - TAU))
                M = sorted(meas.get(p, set()))
                U = sorted(set(range(c.shape[1])) - set(M))
                row.update(n_measured=len(M), n_unmeasured=len(U))
                if p != AL and M and U:
                    dm, du = (c[p, M] - c[AL, M]).mean(), (c[p, U] - c[AL, U]).mean()
                    row.update(optimism=dm - du, d_measured=dm, d_unmeasured=du,
                               all_large_acc_measured=c[AL, M].mean(), all_large_acc_unmeasured=c[AL, U].mean())
            rows.append(row)
    out = pd.DataFrame(rows)
    r = pd.read_csv(D / "raw" / "runs.csv", keep_default_na=False)
    r = r[(r.budget == 0.1) & (r.ref == "large") & (r.na.astype(str) == "False")]
    for arm, g in r.groupby("arm"):
        out = pd.concat([out, pd.DataFrame({"method": arm, "rule": "registered", "setting": g.setting, "seed": g.seed,
                                            "pick": g.pick, "failure_common": g.failure.astype(str) == "True",
                                            "failure_own": g.failure.astype(str) == "True"})], ignore_index=True)
    # POST HOC (fairness log 131): extra-cost share of the pick on the eval table, new-problem accuracy loss vs all-large
    for i, rw in out[out.pick.fillna("") != ""].iterrows():
        if rw.setting not in tabs:
            t = SC.load_eval(rw.setting)
            tabs[rw.setting] = (t, load_new(rw.setting, t.plans)["correct"], {p: j for j, p in enumerate(t.plans)}, None)
        t, newc, pi, _ = tabs[rw.setting]
        cost, p, AL, AS = t.cost.mean(1), pi[rw.pick], pi["all_large"], pi["all_small"]
        out.loc[i, "cost_share"] = (cost[p] - cost[AS]) / (cost[AL] - cost[AS])
        out.loc[i, "acc_loss_new"] = newc[AL].mean() - newc[p].mean()
    out.to_csv(X / "baseline_curse.csv", index=False)

    L = ["# Baselines' winner's curse (EXPLORATORY; fairness log 72)\n",
         "10% budget, seeds 0-19, the 9 settings with new-problem data. Every row's pick is scored on the same new run "
         "per setting. Own target: AQ arms, Pareto methods and LLMSelector fail when the pick's new accuracy is more "
         "than tau (1.34 points) below all-large's; SCOPE when it is below (1 - eps) x all-large's new accuracy. "
         "Common definition: more than tau below all-large, for every method.\n",
         "## (a) New-problem failure\n",
         "Post hoc (fairness log 131; added after these results were seen): extra-cost share = (pick's eval cost - "
         "all-small's) / (all-large's - all-small's), mean over runs with a pick, cluster-bootstrap 95% CI over (setting, "
         "seed) as in (b); new-problem accuracy loss = all-large's new accuracy minus the pick's, in points, mean.\n",
         "| method | rule | eps | runs | no pick | pick not all-large | all-large measured | failure, own target | failure, common definition | extra-cost share [95% CI] (post hoc) | new-problem acc loss vs all-large, points (post hoc) | failure, own target, 95% CI (post hoc) | failure, common, 95% CI (post hoc) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    keys = ["method", "rule", "eps"]
    out["eps"] = out["eps"].fillna("")
    for k, g in out.groupby(keys, sort=False):
        ok = g[g.pick != ""]
        am = g.all_large_measured.dropna()
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {len(g)} | {len(g) - len(ok)} | {(ok.pick != 'all_large').mean():.1%} | "
                 + (f"{am.astype(bool).mean():.1%}" if len(am) else "-") +
                 f" | {ok.failure_own.astype(bool).mean():.1%} | {ok.failure_common.astype(bool).mean():.1%} | "
                 + share_ci(ok) + f" | {100 * ok.acc_loss_new.mean():+.2f} | "
                 + rate_ci(ok, "failure_own") + " | " + rate_ci(ok, "failure_common") + " |")
    # POST HOC (fairness log 132): AQ-split minus each comparator, paired on (setting, seed)
    L += ["\n## (a2) Paired: AQ-split minus comparator (POST HOC, fairness log 132)\n",
          "Per (setting, seed) run, AQ-split's value minus the comparator's on the same run; mean and paired cluster-bootstrap "
          "95% CI over (setting, seed), 10,000 resamples, default_rng(0). Failure in percentage points; negative = AQ-split "
          "fails less or is cheaper.\n",
          "| comparator | paired runs | failure, common: diff [95% CI] | failure, own target: diff [95% CI] | extra-cost share: diff [95% CI] |",
          "|---|---|---|---|---|"]
    ok = out[out.pick.fillna("") != ""]
    A = ok[ok.method == "AQ-split"]
    for name, m, rule, eps in [("MALBO primary", "malbo:botorch_qlogehvi", "primary", ""),
                               ("SCOPE eps 0.01", "scope:SCOPEOptimizer", "own", 0.01),
                               ("SCOPE eps 0.02", "scope:SCOPEOptimizer", "own", 0.02), ("AQ-full", "AQ-full", "registered", "")]:
        B = ok[(ok.method == m) & (ok.rule == rule) & (ok.eps.astype(str) == str(eps))]
        j = A.merge(B, on=["setting", "seed"], suffixes=("_a", "_b"), validate="one_to_one")
        u = (j.setting + "/" + j.seed.astype(str)).to_numpy()
        cell = lambda c, k=1, d=2: "{:+.{d}f} [{:+.{d}f}, {:+.{d}f}]".format(*(k * v for v in cluster_ci(  # noqa: E731
            j[c + "_a"].astype(float).to_numpy() - j[c + "_b"].astype(float).to_numpy(), u, NB)), d=d)
        L.append(f"| {name} | {len(j)} | {cell('failure_common', 100)} | {cell('failure_own', 100)} | {cell('cost_share', 1, 3)} |")
    L += ["\n## (b) Within-run optimism of the pick (eval run only)\n",
          "d(M) - d(U): the pick's paired difference to all-large on the eval problems the method measured for the pick "
          "(M) minus the same on the other eval problems (U); picks other than all-large only. Cluster bootstrap over "
          "(setting, seed), 10,000 resamples, default_rng(0). All-large's accuracy on M and U shows whether the method's "
          "chosen problems differ in difficulty.\n",
          "| method | rule | eps | picks | d(M) - d(U) [95% CI] | mean \\|M\\| | mean \\|U\\| | all-large acc on M | on U |",
          "|---|---|---|---|---|---|---|---|---|"]
    skipped = []
    for k, g in out[out.method.str.contains(":")].groupby(keys, sort=False):
        o = g.dropna(subset=["optimism"]) if "optimism" in g else g.iloc[0:0]
        ne = g[(g.pick != "") & (g.pick != "all_large")]
        if o.empty:
            if len(ne) and (ne.n_unmeasured == 0).all():
                skipped.append(f"{k[0]} ({k[1]})")
            continue
        u = (o.setting + "/" + o.seed.astype(str)).to_numpy()
        ci = cluster_ci(o.optimism.to_numpy(float), u, NB)
        L.append(f"| {k[0]} | {k[1]} | {k[2]} | {len(o)} | {100 * ci[0]:+.2f} [{100 * ci[1]:+.2f}, {100 * ci[2]:+.2f}] | "
                 f"{o.n_measured.mean():.0f} | {o.n_unmeasured.mean():.0f} | {o.all_large_acc_measured.mean():.3f} | "
                 f"{o.all_large_acc_unmeasured.mean():.3f} |")
    L.append("\nSkipped for (b), pick measured on every eval problem: " + (", ".join(skipped) or "none") + ".")
    if skip:
        L.append("\nStopped by the self-check (entry 72; fairness log 123), not scored: " + ", ".join(sorted(skip)) + ".")
    (X / "baseline_curse.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

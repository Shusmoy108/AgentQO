"""Step 4 (prereg-split-v1): merge raw_parts into raw/ and write results/split_confirmation/summary.md, every registered
verdict included. Regenerates everything from raw_parts; no model call, no selection rerun.

    third_party/.venvs/main/bin/python scripts/split_confirmation/summarize.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import agentqo.split_confirm as SC  # noqa: E402
from agentqo.search.ground_truth import hv2  # noqa: E402
from agentqo.split_confirm_score import cluster_ci, load_new  # noqa: E402

D = ROOT / "results" / "split_confirmation"
TAU, NB = SC.TAU, 10_000
SUBSET7 = ["math_q15_7", "math_phi", "math_granite", "math_tiers", "complex_q15_7", "math500_q15_7", "code_c15_7"]


def merge():
    """raw/runs.csv and raw/bias.csv, rebuilt from raw_parts/ when it exists; the summary reads raw/ only."""
    parts = sorted((D / "raw_parts").glob("*/s*.csv"))
    if parts:
        runs = pd.concat([pd.read_csv(f, keep_default_na=False) for f in parts if not f.stem.endswith("_bias")], ignore_index=True)
        bias = pd.concat([pd.read_csv(f, keep_default_na=False) for f in parts if f.stem.endswith("_bias")], ignore_index=True)
        (D / "raw").mkdir(exist_ok=True)
        runs.sort_values(["setting", "seed", "ref", "budget", "arm"]).to_csv(D / "raw" / "runs.csv", index=False)
        bias.sort_values(["setting", "seed", "ref", "arm", "plan"]).to_csv(D / "raw" / "bias.csv", index=False)
    runs = pd.read_csv(D / "raw" / "runs.csv", keep_default_na=False)
    bias = pd.read_csv(D / "raw" / "bias.csv", keep_default_na=False)
    runs["na"] = runs.na.astype(str) == "True"
    for c in ("failure",):
        runs[c] = runs[c].astype(str) == "True"
    for c in ("extra_cost_share", "gap_to_ref", "R", "cells_A", "cells_B"):
        runs[c] = pd.to_numeric(runs[c], errors="coerce")
    for c in ("d_sel", "d_B", "d_eval_all", "d_new"):
        bias[c] = pd.to_numeric(bias[c], errors="coerce")
    return runs, bias


def applicable(runs):
    """(setting, budget, ref) pairs where every seed in both arms is applicable (registered)."""
    bad = runs.groupby(["setting", "budget", "ref"]).na.any()
    return runs[~runs.set_index(["setting", "budget", "ref"]).index.map(bad)]


def paired(runs, budget, ref="large", settings=None):
    r = runs[(runs.budget == budget) & (runs.ref == ref)]
    if settings is not None:
        r = r[r.setting.isin(settings)]
    w = r.pivot_table(index=["setting", "seed"], columns="arm", values=["failure", "extra_cost_share", "gap_to_ref"], aggfunc="first")
    return w.dropna()


def mcnemar(f_full, f_split):
    b = int((f_full & ~f_split).sum())          # control fails, treatment does not
    c = int((~f_full & f_split).sum())
    n, k = b + c, min(b, c)
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return b, c, p


def hs1ab(runs, budget, ref="large", settings=None):
    w = paired(runs, budget, ref, settings)
    if w.empty:
        return None
    ff, fs = w["failure"]["AQ-full"].astype(bool), w["failure"]["AQ-split"].astype(bool)
    b, c, p = mcnemar(ff.to_numpy(), fs.to_numpy())
    med = float(w["extra_cost_share"]["AQ-split"].median())
    a = fs.mean() < ff.mean() and p < 0.05
    return {"units": len(w), "fail_full": ff.mean(), "fail_split": fs.mean(), "b": b, "c": c, "p": p, "HS1a": a,
            "median_share_split": med, "median_share_full": float(w["extra_cost_share"]["AQ-full"].median()),
            "HS1b": med <= 0.60, "HS1": a and med <= 0.60}


def bias_test(bias, arm="AQ-split", ref="large", drop=(), settings=None):
    b = bias[(bias.arm == arm) & (bias.ref == ref) & (bias.budget == 0.1) & ~bias.setting.isin(drop)]
    if settings is not None:
        b = b[b.setting.isin(settings)]
    b = b[b.plan != ("all_xl" if ref == "xl" else "all_large")]          # the reference against itself carries no bias
    if b.empty:
        return None
    units = (b.setting + "/" + b.seed.astype(str)).to_numpy()
    second = "d_B" if arm == "AQ-split" else "d_eval_all"
    A = cluster_ci((b.d_sel - b.d_new).to_numpy(), units, NB)
    B = cluster_ci((b[second] - b.d_new).to_numpy(), units, NB)
    return {"plans": len(b), "units": len(set(units)), "bias_A": A, "bias_B": B, "holds": A[1] > 0 and B[1] <= 0 <= B[2]}


def boot_mean(x, n=NB, seed=0):
    x = np.asarray(x, float)
    i = np.random.default_rng(seed).integers(0, len(x), (n, len(x)))
    return float(x.mean()), *np.percentile(x[i].mean(1), [2.5, 97.5])


def hv_retention(runs):
    """HS1f, as scripts/search/s5c.py: HV of each arm's verified front with new-problem accuracy over HV with eval
    accuracy; true eval mean costs, cmax = the costliest plan."""
    out = []
    for s, g in runs[(runs.budget == 0.1) & (runs.ref == "large") & ~runs.na].groupby("setting"):
        t = SC.load_eval(s)
        new = load_new(s, t.plans)["correct"].mean(1)
        idx, cmax = {p: i for i, p in enumerate(t.plans)}, t.usd.max()
        for r in g.itertuples():
            rows = [idx[p] for p in str(r.front).split(";") if p]
            he = hv2(t.acc[rows], t.usd[rows], cmax)
            out.append({"setting": s, "seed": r.seed, "arm": r.arm, "retention": hv2(new[rows], t.usd[rows], cmax) / he if he else np.nan})
    return pd.DataFrame(out)


def fmt_ci(x):
    return f"{100 * x[0]:+.2f} [{100 * x[1]:+.2f}, {100 * x[2]:+.2f}]"


def exploratory(runs, bias):
    """EXPLORATORY (requested after the registered verdicts were final), read from raw/ and the eval/new tables only."""
    L = ["\n## Exploratory (not registered; read from raw/ after the registered verdicts were final)\n"]
    r10 = runs[(runs.budget == 0.1) & (runs.ref == "large") & ~runs.na]
    # E1, E2
    L.append("### E1-E2 (exploratory): cheap picks, and mean vs median extra-cost share, 10%\n\n"
             "| arm | runs | pick not all-large | failure rate, those runs | mean share, those runs | median share, those runs | "
             "failure rate, all runs | mean share, all runs | median share, all runs (registered) |\n|---|---|---|---|---|---|---|---|---|")
    for arm in ("AQ-full", "AQ-split"):
        g = r10[r10.arm == arm]
        c = g[g.pick != "all_large"]
        L.append(f"| {arm} | {len(g)} | {len(c)} ({len(c) / len(g):.1%}) | {c.failure.mean():.1%} | {c.extra_cost_share.mean():.1%} | "
                 f"{c.extra_cost_share.median():.1%} | {g.failure.mean():.1%} | {g.extra_cost_share.mean():.1%} | {g.extra_cost_share.median():.1%} |")
    L.append(f"| always all-large (reference) | {len(r10) // 2} | 0 (0.0%) | - | - | - | 0.0% | 100.0% | 100.0% |\n")
    # E3
    L.append("### E3 (exploratory): bias_A and bias_B per setting, 10%, AQ-split shortlist (all-large left out; cluster bootstrap "
             "over the setting's seeds, 10,000 resamples)\n\n| setting | plans | seeds | bias_A [95% CI] | bias_B [95% CI] |\n|---|---|---|---|---|")
    b = bias[(bias.arm == "AQ-split") & (bias.ref == "large") & (bias.budget == 0.1) & (bias.plan != "all_large")]
    for s, g in b.groupby("setting"):
        u = g.seed.astype(str).to_numpy()
        A, B = cluster_ci((g.d_sel - g.d_new).to_numpy(), u, NB), cluster_ci((g.d_B - g.d_new).to_numpy(), u, NB)
        L.append(f"| {s} | {len(g)} | {g.seed.nunique()} | {fmt_ci(A)} | {fmt_ci(B)} |")
    # E4
    x = runs[(runs.setting == "math_tiers") & (runs.budget == 0.1) & (runs.ref == "xl") & ~runs.na]
    bx = bias[(bias.setting == "math_tiers") & (bias.ref == "xl")]
    L.append("\n### E4 (exploratory): math_tiers with all-14B as the reference, 10%: what each arm picks\n\n"
             "| arm | pick | seeds | failures | pick's new acc | all-14B new acc | diff on new (points) | extra-cost share |\n"
             "|---|---|---|---|---|---|---|---|")
    for (arm, pk), g in x.groupby(["arm", "pick"]):
        L.append(f"| {arm} | `{pk}` | {len(g)} | {int(g.failure.sum())} | {pd.to_numeric(g.new_acc).mean():.3f} | "
                 f"{pd.to_numeric(g.ref_new_acc).mean():.3f} | {100 * (pd.to_numeric(g.new_acc) - pd.to_numeric(g.ref_new_acc)).mean():+.2f} | "
                 f"{g.extra_cost_share.mean():.1%} |")
    n_full = bx[bx.arm == "AQ-full"].n_sel.mean()
    n_split = bx[bx.arm == "AQ-split"].n_sel.mean()
    L.append(f"\nProblems behind each front plan's estimate: AQ-full {n_full:.0f} (of 200 eval problems), AQ-split phase A "
             f"{n_split:.0f} (of 100); AQ-split's race used all of B (100 problems) in {int((x[x.arm == 'AQ-split'].stop == 'B exhausted').sum())} "
             "of 20 seeds.\n")
    # E5
    L.append("### E5 (exploratory, post hoc): AQ-full with a stricter margin, 10%\n\nThe same AQ-full runs, with the pick required "
             "to clear all-large by +tau (paired mean difference on its measured problems >= +1.34 points) instead of >= -tau; no "
             "new run. Cheapest = lowest true eval mean cost; with the registered -tau margin this ranking reproduces every "
             "registered AQ-full pick (180 of 180, and 20 of 20 for all-14B on math_tiers).\n\n"
             "| rule | runs | pick not all-large | failure rate | mean extra-cost share | median extra-cost share |\n|---|---|---|---|---|---|")
    fb = bias[(bias.arm == "AQ-full") & (bias.ref == "large") & (bias.budget == 0.1)]
    usd, newc = {}, {}
    for s in fb.setting.unique():
        t = SC.load_eval(s)
        n = load_new(s, t.plans)
        usd[s] = dict(zip(t.plans, t.usd))
        newc[s] = (dict(zip(t.plans, n["correct"].mean(1))), dict(zip(t.plans, n["cost"].mean(1))))
    for name, thr in (("AQ-full, -tau (registered rule)", -TAU), ("AQ-full, +tau (post hoc)", +TAU)):
        rows = []
        for (s, seed), g in fb.groupby(["setting", "seed"]):
            ok = g[g.d_sel >= thr - 1e-12]
            pk = "all_large" if ok.empty else min(ok.plan, key=lambda p: (usd[s][p], p))
            acc, cost = newc[s]
            share = (cost[pk] - cost["all_small"]) / (cost["all_large"] - cost["all_small"])
            rows.append((pk != "all_large", acc[pk] < acc["all_large"] - TAU, share))
        a = np.array(rows, float)
        L.append(f"| {name} | {len(a)} | {a[:, 0].mean():.1%} | {a[:, 1].mean():.1%} | {a[:, 2].mean():.1%} | {np.median(a[:, 2]):.1%} |")
    g = r10[r10.arm == "AQ-split"]
    L.append(f"| AQ-split (registered) | {len(g)} | {(g.pick != 'all_large').mean():.1%} | {g.failure.mean():.1%} | "
             f"{g.extra_cost_share.mean():.1%} | {g.extra_cost_share.median():.1%} |")
    # E6
    L.append("\n### E6 (exploratory): within-run selection effect, 10%, AQ-split shortlist\n\n"
             "d_A - d_B for each shortlisted plan (all-large left out): its paired difference to all-large on the phase-A problems "
             "it was measured on minus the same on all of B. Both come from the eval run, so no run-to-run difference enters "
             "(equal to bias_A - bias_B row by row). Cluster bootstrap over (setting, seed), 10,000 resamples, numpy default_rng(0).\n\n"
             "| set | plans | units | d_A - d_B [95% CI] |\n|---|---|---|---|")
    b = bias[(bias.arm == "AQ-split") & (bias.ref == "large") & (bias.budget == 0.1) & (bias.plan != "all_large")]
    for name, g in [("pooled, all 9 settings", b), ("pooled, without MATH-500", b[b.setting != "math500_q15_7"])] + list(b.groupby("setting")):
        u = (g.setting + "/" + g.seed.astype(str)).to_numpy()
        L.append(f"| {name} | {len(g)} | {len(set(u))} | {fmt_ci(cluster_ci((g.d_sel - g.d_B).to_numpy(), u, NB))} |")
    return L


def main():
    runs, bias = merge()
    na_pairs = sorted({f"{s} at {b:.0%} (reference {r})" for s, b, r in runs[runs.na][["setting", "budget", "ref"]].itertuples(index=False)})
    runs = applicable(runs)
    L = ["# Split confirmation (HS1) and selection bias (HS1-B): results\n",
         "Registration: prereg/split_confirmation_v1.md (tag prereg-split-v1). Frozen AgentQO 680d17b7e. Implementation "
         "choices: fairness log 67. Everything here is regenerated by scripts/split_confirmation/summarize.py from "
         "results/split_confirmation/raw/. Accuracy differences and gaps in points (x 100); tau = 1.34 points.\n",
         f"Runs: {runs.groupby(['setting', 'seed']).ngroups} (setting, seed) units; not-applicable (setting, budget) pairs "
         "are left out as registered: " + (", ".join(na_pairs) or "none") + ".\n",
         "## Registered verdicts\n"]
    v = lambda x: "held" if x else "not held"  # noqa: E731
    h = hs1ab(runs, 0.1)
    L += [f"- **HS1a (safety), 10%: {v(h['HS1a'])}.** Failure rate AQ-split {h['fail_split']:.1%} vs AQ-full {h['fail_full']:.1%} "
          f"over {h['units']} (setting, seed) pairs; discordant pairs: AQ-full-only failures {h['b']}, AQ-split-only {h['c']}; "
          f"exact McNemar p = {h['p']:.4g}.",
          f"- **HS1b (still cheap), 10%: {v(h['HS1b'])}.** Median extra-cost share AQ-split {h['median_share_split']:.1%} "
          f"(<= 60%); AQ-full {h['median_share_full']:.1%}.",
          f"- **HS1 (primary): {v(h['HS1'])}.**"]
    bb = bias_test(bias)
    L.append(f"- **HS1-B (selection bias): {v(bb['holds'])}.** bias_A {fmt_ci(bb['bias_A'])}, bias_B {fmt_ci(bb['bias_B'])} "
             f"({bb['plans']} shortlisted plans in {bb['units']} (setting, seed) units; cluster bootstrap, {NB:,} resamples).")
    c_parts = []
    for b in (0.01, 0.05, 0.30):
        x = hs1ab(runs, b)
        c_parts.append(f"{b:.0%}: HS1a {v(x['HS1a'])} (split {x['fail_split']:.1%} vs full {x['fail_full']:.1%}, p = {x['p']:.3g}), "
                       f"HS1b {v(x['HS1b'])} (median {x['median_share_split']:.1%})" if x else f"{b:.0%}: not applicable")
    L.append("- **HS1c (other budgets):** " + "; ".join(c_parts) + ".")
    w = paired(runs, 0.1)
    per = w["failure"].astype(bool).groupby(level="setting").sum()
    worse = per["AQ-split"] - per["AQ-full"]
    hd = bool((worse <= 2).all())
    L.append(f"- **HS1d (per setting, no more than 2 of 20 seeds worse): {v(hd)}.** Largest excess of AQ-split failures over "
             f"AQ-full: {int(worse.max())} ({worse.idxmax()}).")
    gs, gf = boot_mean(w["gap_to_ref"]["AQ-split"]), boot_mean(w["gap_to_ref"]["AQ-full"])
    gd = boot_mean(w["gap_to_ref"]["AQ-split"] - w["gap_to_ref"]["AQ-full"])
    L.append(f"- **HS1e (mean signed gap to all-large on new problems):** AQ-split {fmt_ci(gs)}, AQ-full {fmt_ci(gf)}; "
             f"paired difference (split - full) {fmt_ci(gd)}.")
    hv = hv_retention(runs).pivot_table(index=["setting", "seed"], columns="arm", values="retention").dropna()
    hf = hv["AQ-split"].mean() >= hv["AQ-full"].mean() - 0.01
    L.append(f"- **HS1f (HV retention on new problems, split >= full - 0.01): {v(hf)}.** AQ-split {hv['AQ-split'].mean():.4f}, "
             f"AQ-full {hv['AQ-full'].mean():.4f} (definition of scripts/search/s5c.py; phase-A front for AQ-split).")
    g = bias_test(bias, arm="AQ-full")
    L.append(f"- **HS1g (AQ-full front plans):** estimate on the measured problems minus new {fmt_ci(g['bias_A'])}; "
             f"full-eval mean minus new {fmt_ci(g['bias_B'])} ({g['plans']} plans, {g['units']} units).\n")
    L.append("## Registered secondary analyses\n")
    x, y = hs1ab(runs, 0.1, settings=SUBSET7), bias_test(bias, settings=SUBSET7)
    L.append(f"- **7-setting subset (no HotpotQA):** HS1a {v(x['HS1a'])} (split {x['fail_split']:.1%} vs full {x['fail_full']:.1%}, "
             f"p = {x['p']:.3g}), HS1b {v(x['HS1b'])} (median {x['median_share_split']:.1%}), HS1 {v(x['HS1'])}; HS1-B "
             f"{v(y['holds'])} (bias_A {fmt_ci(y['bias_A'])}, bias_B {fmt_ci(y['bias_B'])}).")
    x, y = hs1ab(runs, 0.1, ref="xl", settings=["math_tiers"]), bias_test(bias, ref="xl", settings=["math_tiers"])
    L.append(f"- **math_tiers with all-14B as the reference:** HS1a {v(x['HS1a'])} (split {x['fail_split']:.1%} vs full "
             f"{x['fail_full']:.1%}, p = {x['p']:.3g}), HS1b {v(x['HS1b'])} (median {x['median_share_split']:.1%}); HS1-B "
             + (f"{v(y['holds'])} (bias_A {fmt_ci(y['bias_A'])}, bias_B {fmt_ci(y['bias_B'])})." if y else "no shortlisted plan."))
    z = bias_test(bias, drop=("math500_q15_7",))
    L.append(f"- **HS1-B without MATH-500:** {v(z['holds'])} (bias_A {fmt_ci(z['bias_A'])}, bias_B {fmt_ci(z['bias_B'])}).\n")
    L.append("## Per setting, 10% budget\n\n| setting | failure AQ-full | failure AQ-split | median extra-cost share full | "
             "median split | mean gap AQ-full [95% CI] | mean gap AQ-split [95% CI] |\n|---|---|---|---|---|---|---|")
    for s, g in w.groupby(level="setting"):
        L.append(f"| {s} | {g['failure']['AQ-full'].astype(bool).mean():.0%} | {g['failure']['AQ-split'].astype(bool).mean():.0%} | "
                 f"{g['extra_cost_share']['AQ-full'].median():.1%} | {g['extra_cost_share']['AQ-split'].median():.1%} | "
                 f"{fmt_ci(boot_mean(g['gap_to_ref']['AQ-full']))} | {fmt_ci(boot_mean(g['gap_to_ref']['AQ-split']))} |")
    L.append("\n## HS1-B table (10%, AQ-split shortlist)\n\n| set | plans | bias_A [95% CI] | bias_B [95% CI] | holds |\n|---|---|---|---|---|")
    for name, r in (("all 9 settings", bb), ("without MATH-500", z), ("7-setting subset", bias_test(bias, settings=SUBSET7))):
        L.append(f"| {name} | {r['plans']} | {fmt_ci(r['bias_A'])} | {fmt_ci(r['bias_B'])} | {v(r['holds'])} |")
    L.append("\n## Certification check (descriptive, Proposition 1(c))\n\nProblems needed to certify a tie with all-large: "
             "m >= 8 ln(2|S|R / 0.05) / tau^2, with the largest |S| seen in the setting at 10% and its R.\n\n"
             "| setting | \\|B\\| | max \\|S\\| | R at that \\|S\\| | m needed | m needed / \\|B\\| |\n|---|---|---|---|---|---|")
    sp = runs[(runs.arm == "AQ-split") & (runs.budget == 0.1) & (runs.ref == "large")]
    for s, g in sp.groupby("setting"):
        nS = int(g.S.map(lambda x: len([p for p in str(x).split(";") if p])).max())
        nB = SC.load_eval(s).Q - SC.load_eval(s).Q // 2
        R = SC.rounds_max(nB, int(g.budget_cells.iloc[0]), nS)
        m = 8 * math.log(2 * max(nS, 1) * max(R, 1) / 0.05) / TAU ** 2
        L.append(f"| {s} | {nB} | {nS} | {R} | {m:,.0f} | {m / nB:,.0f}x |")
    L += exploratory(runs, bias)
    (D / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

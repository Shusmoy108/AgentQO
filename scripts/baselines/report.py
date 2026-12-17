"""Markdown tables (results/v2/B/summary_tables.md) and figures (results/v2/B/figures) for analyze.py."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from agentqo.baselines import metrics as M  # noqa: E402
from agentqo.baselines import tables as T  # noqa: E402

B = Path(__file__).resolve().parents[2] / "results" / "v2" / "B"
OUT = B   # analyze.py sets it (sensitivity runs write to their own folder)
OKABE = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
STYLES = ["-", "--", ":", "-."]
MAIN = ["agentqo", "agentopt:cc_gittins", "agentopt:ege_sh", "agentopt:ege_sr", "agentopt:ape_k", "agentopt:qnehvi",
        "agentopt:copsi", "agentopt:cohv_ucb", "agentopt:cost_aware_qnehvi", "agentopt:random_configurations",
        "malbo:botorch_qlogehvi", "scope:SCOPEOptimizer", "scope:AbacusOptimizer", "scope:LLMSelectorOptimizer",
        "llmselector:official_no_diagnoser", "ref:random_search", "ref:structural_rule"]


def md(df: pd.DataFrame, floatfmt: str = "{:.3f}") -> str:
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == "f":
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else floatfmt.format(v))
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "".join("| " + " | ".join(map(str, r)) + " |\n" for r in df.itertuples(index=False))


def style(i):
    return dict(color=OKABE[i % 8], linestyle=STYLES[(i // 8) % 4], marker="os^vD<>p"[i % 8], markersize=4)


def pick_eps(x: pd.DataFrame) -> pd.DataFrame:
    """For constrained optimizers keep the eps with the best mean (as in HB1)."""
    best = x.groupby(["method", "eps"]).hv_ratio.mean().reset_index().sort_values("hv_ratio").groupby("method").tail(1)
    return x.merge(best[["method", "eps"]], on=["method", "eps"])


def figures(s, h1, g2, h3, con, label):
    f = OUT / "figures"
    f.mkdir(exist_ok=True)
    x = s[s.method.isin(MAIN) & s.budget.isin(["0.01", "0.05", "0.1", "0.3"])].copy()
    x["b"] = x.budget.astype(float) * 100
    x = pick_eps(x)
    fig, ax = plt.subplots(figsize=(12, 5.5))
    for i, m in enumerate(MAIN):
        y = x[x.method == m].groupby("b").hv_ratio.mean()
        if len(y):
            ax.plot(y.index, y.values, label=label(m), **style(i))
    ax.set_xscale("log")
    ax.set_xticks([1, 5, 10, 30], ["1%", "5%", "10%", "30%"])
    ax.set_xlabel("budget (% of exhaustive plan x problem evaluations)")
    ax.set_ylabel("hypervolume ratio (mean over settings and seeds)")
    ax.set_title("Accuracy-cost search: pooled over settings")
    ax.legend(fontsize=7, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.tight_layout()
    fig.savefig(f / "hv_vs_budget_pooled.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 5.5))
    for i, m in enumerate(MAIN):
        y = x[x.method == m].groupby("b")[["eval_frac", "hv_ratio"]].mean()
        if len(y):
            ax.plot(y.eval_frac * 100, y.hv_ratio, label=label(m), **style(i))
    ax.set_xscale("log")
    ax.set_xticks([1, 5, 10, 30], ["1%", "5%", "10%", "30%"])
    ax.set_xlabel("cells actually used (% of exhaustive plan x problem evaluations; mean per nominal budget)")
    ax.set_ylabel("hypervolume ratio (mean over settings and seeds)")
    ax.set_title("Accuracy-cost search against the evaluations each method actually used")
    ax.legend(fontsize=7, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.tight_layout()
    fig.savefig(f / "hv_vs_cells_used_pooled.png", dpi=160)
    plt.close(fig)

    sets = list(T.SETTINGS)
    fig, axs = plt.subplots(5, 4, figsize=(16, 18), sharex=True)
    for ax, st in zip(axs.flat, sets):
        for i, m in enumerate(MAIN):
            y = x[(x.method == m) & (x.setting == st)].groupby("b").hv_ratio.mean()
            if len(y):
                ax.plot(y.index, y.values, label=label(m), **style(i))
        ax.set_title(st, fontsize=9)
        ax.set_xscale("log")
        ax.set_xticks([1, 5, 10, 30], ["1%", "5%", "10%", "30%"])
        ax.set_ylabel("HV ratio", fontsize=8)
    for ax in list(axs.flat)[len(sets):]:
        ax.axis("off")
    h, lab = axs.flat[0].get_legend_handles_labels()
    axs.flat[-1].legend(h, lab, fontsize=7, loc="center")
    fig.supxlabel("budget (% of exhaustive plan x problem evaluations)")
    fig.tight_layout()
    fig.savefig(f / "hv_vs_budget_per_setting.png", dpi=110)
    plt.close(fig)

    p = g2[g2.primary].copy()
    p["group"] = p.setting + " / " + p.placement
    fig, ax = plt.subplots(figsize=(10, 5))
    w = 0.27
    for i, (e, name) in enumerate([("latsim", "latsim (AgentQO)"), ("atlas_p99", "Atlas stage profiles (p99)"),
                                   ("isolated_mean", "isolated mean per call")]):
        ax.bar(np.arange(len(p)) + (i - 1) * w, p[f"hv_{e}"], w, label=name, color=OKABE[[5, 6, 3][i]])
    ax.set_xticks(np.arange(len(p)), p.group, rotation=60, ha="right", fontsize=7)
    ax.set_ylabel("hypervolume ratio on measured p95")
    ax.set_ylim(min(0.5, p[[c for c in p if c.startswith("hv_")]].min().min() - 0.05), 1.01)
    ax.set_title("HB2: plans chosen by each latency estimate, scored on measured p95 (X1, K = 16)", fontsize=10)
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.45), ncol=3)
    fig.tight_layout()
    fig.savefig(f / "hb2_measured_hv_by_estimator.png", dpi=160)
    plt.close(fig)

    r = h3.groupby(["method", "eps"]).regret.mean().reset_index()
    r = r.sort_values("regret").groupby("method").head(1).sort_values("regret")
    fig, ax = plt.subplots(figsize=(8, 0.28 * len(r) + 1.5))
    ax.barh(range(len(r)), r.regret * 100, color=[OKABE[5] if m == "agentqo" else OKABE[2] for m in r.method])
    ax.set_yticks(range(len(r)), [label(m) + (f" eps={e}" if e else "") for m, e in zip(r.method, r.eps)], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("mean regret on new problems (accuracy points)")
    ax.set_title("HB3: pick under a cost cap (30/50/70%), 9 settings with new problems\n(constrained optimizers: their best eps shown)", fontsize=10)
    fig.tight_layout()
    fig.savefig(f / "hb3_new_problem_regret.png", dpi=160)
    plt.close(fig)

    c = con[con.budget.isin(["0.1", "natural"])].copy()
    c = c[(c.budget == "natural") == c.method.str.startswith(("scope:", "llmselector:"))]
    c = c[~c.method.str.contains("ref_free")]
    g = c.groupby(["method", "eps"]).cost_gap.mean().unstack()
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(g) + 1.5))
    for i, e in enumerate(g.columns):
        ax.barh(np.arange(len(g)) + (i - 1) * 0.27, g[e], 0.27, label=f"eps = {e}", color=OKABE[[1, 5, 6][i]])
    ax.set_yticks(range(len(g)), [label(m) for m in g.index], fontsize=7)
    ax.invert_yaxis()
    ax.axvline(1.0, color="grey", linewidth=0.8)
    ax.set_xlabel("feasible-cost gap\n(cheapest truly feasible recommended plan / cheapest feasible plan)")
    ax.set_title("SCOPE-style constrained metric\n(10% budget; SCOPE-repo and LLMSelector at their natural stop)", fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f / "feasible_cost_gap.png", dpi=160)
    plt.close(fig)


def pct(x):
    return f"{x:.0%}"


def ci_txt(ci, scale=1.0, fmt="{:+.4f}"):
    return f"[{fmt.format(ci[0] * scale)}, {fmt.format(ci[1] * scale)}]"


def hb3_ci(h3, m, e, settings):
    from analyze import compare, paired
    return compare({st: paired(h3[h3.setting == st].groupby(["method", "eps", "seed"]).regret.mean().reset_index(), m, e, "regret")
                    for st in settings})


def ci2_txt(c, scale=1.0, fmt="{:+.4f}"):
    """The two pooled analyses of analyze.compare, with the settings each leaves out marked."""
    t = (f"primary (all {c['primary_n']} settings, per-setting means, bootstrap over settings) "
         f"{fmt.format(c['primary_mean'] * scale)}, 95% CI {ci_txt(c['primary_ci'], scale, fmt)}; secondary (the "
         f"{c['secondary_n']} settings with all 20 seeds, seed-paired) {fmt.format(c['secondary_mean'] * scale)}, 95% CI "
         f"{ci_txt(c['secondary_ci'], scale, fmt)}")
    if c["fewer_seeds"]:
        t += "; fewer than 20 seeds (in the primary only): " + ", ".join(c["fewer_seeds"])
    if c["no_run"]:
        t += "; no run of the compared method (in neither): " + ", ".join(c["no_run"])
    return t


def write(s, summ, h1, h1ci, g2, h3, h4, con, tabs, own):
    from analyze import CELL_CUTOFF, DETERMINISTIC, is_det, label  # noqa: E402
    V, L, X = [], [], []        # verdicts, losses or ties, exploratory
    # ---------------------------------------------------------------- HB1
    ok = {}
    for name, sub0 in (("pooled (17 settings)", h1), ("X11 subset", h1[h1.setting.isin(T.X11)])):
        lines = []
        for b in (0.05, 0.10):
            sub = sub0[sub0.budget == b]
            share = sub["within_0.02"].mean()
            ok[(name, b)] = share >= 0.7
            lines.append(f"budget {int(round(b * 100))}%: within 0.02 of the best baseline in {sub['within_0.02'].sum()}/{len(sub)} "
                         f"settings ({pct(share)}), mean gap to the best baseline {sub.gap.mean():+.4f}"
                         + (f"; AgentQO minus the best baseline per setting: {ci2_txt(h1ci[b])}" if name.startswith("pooled") else "")
                         + f"; against published methods only (references excluded) {sub['within_0.02_published'].sum()}/{len(sub)}")
        verdict = "PASS" if ok[(name, 0.05)] and ok[(name, 0.10)] else "FAIL"
        V.append(f"- **HB1, {name}: {verdict}** (rule: at least 70% of settings at both 5% and 10%).\n" +
                 "".join(f"  - {x}\n" for x in lines))
    for r in h1[h1.gap < 0].itertuples():
        L.append(f"HB1 {int(round(r.budget * 100))}% budget, {r.setting}: AgentQO HV ratio {r.agentqo:.4f} vs {r.best_baseline} "
                 f"{r.best_hv:.4f} (gap {r.gap:+.4f}{', outside the 0.02 margin' if r.gap < -0.02 else ''})")
    # ---------------------------------------------------------------- HB2
    p = g2[g2.primary]
    wa, wb = (p.hv_latsim > p.hv_atlas_p99), (p.hv_latsim > p.hv_isolated_mean)
    v2 = "PASS" if wa.mean() >= 0.7 and wb.mean() >= 0.7 else "FAIL"
    V.append(f"- **HB2: {v2}** (rule: latsim's front strictly higher on measured p95 in at least 70% of the {len(p)} X1 K = 16 groups, "
             f"against both estimators). (a) Atlas: {wa.sum()}/{len(p)} ({pct(wa.mean())}); (b) isolated mean: {wb.sum()}/{len(p)} "
             f"({pct(wb.mean())}). Mean HV ratio on measured p95: latsim {p.hv_latsim.mean():.4f}, Atlas {p.hv_atlas_p99.mean():.4f}, "
             f"isolated mean {p.hv_isolated_mean.mean():.4f}. Share of chosen plans whose measured p95 exceeds the estimate by "
             f"more than 20%: latsim {p.under20_latsim.mean():.1%}, Atlas {p.under20_atlas_p99.mean():.1%}, isolated mean "
             f"{p.under20_isolated_mean.mean():.1%} (mean over groups). X11 subset: not testable (no latency measurement).\n")
    for r in p.itertuples():
        for e, nm in (("atlas_p99", "Atlas"), ("isolated_mean", "isolated mean")):
            a, o = r.hv_latsim, getattr(r, f"hv_{e}")
            if a <= o:
                L.append(f"HB2 {r.setting} / {r.placement}: latsim {a:.4f} {'ties' if a == o else 'loses to'} {nm} {o:.4f}")
    # ---------------------------------------------------------------- HB3
    for name, sub in (("pooled (9 settings)", h3), ("X11 subset", h3[h3.setting.isin(T.X11)])):
        r = sub.groupby(["method", "eps"]).regret.mean().reset_index()
        ours = r[r.method == "agentqo"].regret.iloc[0]
        others = r[r.method != "agentqo"].sort_values("regret")
        best = others.iloc[0]
        ci = hb3_ci(sub, best.method, best.eps, sorted(set(sub.setting)))
        v3 = "PASS" if (ours < others.regret).all() else "FAIL"
        V.append(f"- **HB3, {name}: {v3}** (rule: lower mean regret than every baseline). AgentQO {ours * 100:.2f} points; "
                 f"best baseline {label(best.method)}{' eps=' + best.eps if best.eps else ''} {best.regret * 100:.2f}; "
                 f"AgentQO minus that baseline: {ci2_txt(ci, 100, '{:+.2f}')}; "
                 f"{(others.regret <= ours).sum()} of {len(others)} baselines at or below AgentQO.\n")
        for o in others[others.regret <= ours].itertuples():
            L.append(f"HB3 {name}: {label(o.method)}{' eps=' + o.eps if o.eps else ''} regret {o.regret * 100:.2f} "
                     f"{'=' if o.regret == ours else '<'} AgentQO {ours * 100:.2f}")
    # ---------------------------------------------------------------- HB4
    reg = h4[h4.registered]
    for name, sub in (("all 9 settings", reg), ("X11 subset", reg[reg.x11])):
        V.append(f"- **HB4, {name}: {'PASS' if sub.holds.all() else 'FAIL'}** (rule: UV top-k regret <= exact Shapley top-k + "
                 f"1.34 points for k = 1, 2 in every setting): holds in {sub.holds.sum()}/{len(sub)}.\n")
    for r in h4[~h4.holds].itertuples():
        L.append(f"HB4 {r.setting} k = {r.k}{'' if r.registered else ' (exploratory)'}: UV picks {r.uv_pick} (regret "
                 f"{r.regret_uv * 100:.2f}) vs Shapley {r.shapley_pick} ({r.regret_shapley * 100:.2f})")
    for r in h4[h4.holds & (h4.regret_uv > h4.regret_shapley)].itertuples():
        L.append(f"HB4 {r.setting} k = {r.k}: within the margin but worse than Shapley ({r.regret_uv * 100:.2f} vs "
                 f"{r.regret_shapley * 100:.2f})")
    # ---------------------------------------------------------------- exploratory budgets 1% and 30%
    for b in ("0.01", "0.3"):
        x = s[s.budget.isin([b, "any"])]
        for st, g in x.groupby("setting"):
            means = g.groupby(["method", "eps"]).hv_ratio.mean()
            ours = means.get(("agentqo", ""), np.nan)
            base = means[[m != "agentqo" and "[ref_free]" not in m for m, _ in means.index]]
            if base.max() > ours:
                (m, e) = base.idxmax()
                L.append(f"Exploratory {float(b):.0%} budget, {st}: AgentQO {ours:.4f} < {label(m)}{' eps=' + e if e else ''} {base.max():.4f}")
    # ---------------------------------------------------------------- tables
    z = summ.copy()
    z["method"] = z.label + z.eps.map(lambda e: f" eps={e}" if e else "")
    few = z.groupby("method").fewer_seeds.agg(lambda v: "; ".join(sorted({x for f in v.dropna() for x in f.split("; ") if x})))
    piv = z.pivot_table(index="method", columns="budget", values="hv_primary")
    ev = z.pivot_table(index="method", columns="budget", values="eval_frac")
    piv.columns = [f"HV {c}" for c in piv.columns]
    ev.columns = [f"evals/exhaustive {c}" for c in ev.columns]
    X.append("### Accuracy-cost search, pooled over settings, PRIMARY (mean over settings of each setting's mean over the seeds "
             "it has; registered HV reference 1.1 x costliest plan). 'fewer than 20 seeds' marks the settings that count "
             "with fewer seeds\n\n" + md(pd.concat([piv, ev, few.rename("fewer than 20 seeds")], axis=1).reset_index()) + "\n")
    sec = z.pivot_table(index="method", columns="budget", values="hv_secondary")
    sec.columns = [f"HV {c}" for c in sec.columns]
    ns = z.pivot_table(index="method", columns="budget", values="settings_secondary")
    ns.columns = [f"settings {c}" for c in ns.columns]
    X.append("### Same, SECONDARY: only the settings where the method has all 20 seeds (deterministic methods and "
             "references count as complete); the settings marked in the primary table are left out here\n\n"
             + md(pd.concat([sec, ns.astype("Int64"), few.rename("left out (fewer than 20 seeds)")], axis=1).reset_index()) + "\n")
    cut = z[z.under_cutoff > 0][["method", "budget", "under_cutoff", "cells_used_frac"]]
    X.append(f"### Runs that used less than {CELL_CUTOFF:.0%} of their allowed cells (cutoff fixed after the seed-0 pass, "
             "before seeds 1-19; fairness log)\n\nunder_cutoff = share of the method's runs at that budget below the cutoff; "
             "cells_used_frac = mean cells used / allowed cells. Figure: hv_vs_cells_used_pooled.png.\n\n"
             + (md(cut.sort_values(["method", "budget"])) if len(cut) else "None.\n") + "\n")
    rp = z.pivot_table(index="method", columns="budget", values="hv_ratio_repo")
    rp.columns = [f"HV(1.0) {c}" for c in rp.columns]
    X.append("### Same, with the repo's earlier reference (1.0 x costliest plan)\n\n" + md(rp.reset_index()) + "\n")
    gi = z.pivot_table(index="method", columns="budget", values="igd")
    gi.columns = [f"IGD {c}" for c in gi.columns]
    X.append("### IGD (cost and accuracy normalised, lower is better)\n\n" + md(gi.reset_index(), "{:.4f}") + "\n")
    c = con[con.budget.isin(["0.1", "natural"])]
    c = c[((c.budget == "natural") == c.method.str.startswith(("scope:", "llmselector:"))) & ~c.method.str.contains("ref_free")]
    gc = c.groupby(["method", "eps"]).agg(cost_gap=("cost_gap", "mean"), any_feasible_recommended=("feasible_recommended", "mean"),
                                          final_pick_feasible=("final_pick_feasible", "mean"), runs=("cost_gap", "size")).reset_index()
    gc["method"] = gc.method.map(label)
    X.append("### SCOPE-style constrained metric (10% budget; SCOPE-repo and LLMSelector at their natural stop)\n\n"
             "cost_gap = cheapest truly feasible recommended plan / cheapest feasible plan (mean over runs that recommended a "
             "feasible plan); final_pick_feasible only for methods with one final answer (fairness log 30).\n\n" + md(gc) + "\n")
    nat = s[s.budget == "natural"].groupby("method").agg(eval_frac=("eval_frac", "mean"), hv=("hv_ratio", "mean")).reset_index()
    nat["method"] = nat.method.map(label)
    X.append("### Methods at their natural stopping cost (search cost = plan x problem cells / exhaustive)\n\n" + md(nat) + "\n")
    r = h3.groupby(["method", "eps"]).regret.agg(["mean", "size"]).reset_index().sort_values("mean")
    r["method"] = [label(m) + (f" eps={e}" if e else "") for m, e in zip(r.method, r.eps)]
    r["mean"] *= 100
    X.append("### HB3 detail: mean regret on new problems (points), all methods\n\n" +
             md(r[["method", "mean", "size"]].rename(columns={"mean": "regret", "size": "picks"}), "{:.2f}") + "\n")
    per = h3[h3.method == "agentqo"].groupby(["setting", "cap"]).regret.mean().unstack() * 100
    X.append("### HB3 detail: AgentQO regret per setting and cap (points)\n\n" + md(per.reset_index(), "{:.2f}") + "\n")
    hh = h4.copy()
    hh[["regret_uv", "regret_shapley"]] *= 100
    X.append("### HB4 detail (k = 3 is exploratory)\n\n" + md(hh, "{:.2f}") + "\n")
    cols = ["setting", "placement", "k", "measured_plans", "coverage", "hv_latsim", "hv_atlas_p99", "hv_atlas_p95", "hv_isolated_mean",
            "under20_latsim", "under20_atlas_p99", "under20_isolated_mean"]
    X.append("### HB2 detail: registered groups (K = 16) and exploratory groups (X1b K = 1, 4, 8, 32; Atlas with p95 profiles)\n\n"
             + md(g2[cols]) + "\n")
    o = own.groupby(["method", "eps"]).agg(runs=("seed", "size"), recommended=("recommended", "mean"), measured=("measured", "mean"),
                                           hv_latsim=("hv_latsim", "mean"), hv_atlas_p99=("hv_atlas_p99", "mean"),
                                           hv_isolated_mean=("hv_isolated_mean", "mean")).reset_index()
    o["method"] = [label(m) + (f" eps={e}" if e else "") for m, e in zip(o.method, o.eps)]
    X.append("### HB2 with each search method's own recommended plans (14 registered groups; measured-p95 HV ratio relative to "
             "all measured plans; 'measured' = recommended plans with a measurement)\n\n" + md(o.drop(columns="eps")) + "\n")
    # ---------------------------------------------------------------- what did not run
    import pandas as _pd
    j = _pd.read_csv(B / "raw" / "_jobs.csv").drop_duplicates(["family", "method", "setting", "job"], keep="last")
    bad = j[j.status != "ok"]
    dn = ("Not run by design: LLAMBO (SCOPE repo; needs OpenAI calls); LLMSelector with its diagnoser (paid LLM calls); "
          "SCOPEOptimizer- and SCOPEOptimizer-- (ablations, fairness log 31); AgentCARD's own code (not released); Abacus via "
          "Palimpzest (waiting, STEP 4); Atlas's hardware-tier MILP (our placements are fixed).\n\n")
    if len(bad):
        dn += "Jobs that did not finish (status from results/v2/B/raw/_jobs.csv):\n\n" + md(
            bad.groupby(["family", "method", "setting", "status"]).size().rename("jobs").reset_index()) + "\n"
    else:
        dn += "Every scheduled baseline job finished (results/v2/B/raw/_jobs.csv).\n"
    sd = s[(s.seed != "") & (s.budget != "natural") & ~s.method.map(is_det)].groupby(["method", "eps", "setting"]).seed.nunique()
    few = sd[sd < 20].rename("seeds").reset_index()
    if DETERMINISTIC:
        dn += ("\nDeterministic (identical results on seeds 0 and 1 on every setting checked; run with seed 0 only, which is "
               "compared with every AgentQO seed; fairness log): " + ", ".join(sorted(map(label, DETERMINISTIC))) + ".\n")
    if len(few):
        few["method"] = [label(m) + (f" eps={e}" if e else "") for m, e in zip(few.method, few.eps)]
        dn += ("\nFewer than the 20 registered seeds (seed 0 hit the 1-hour cap, or jobs did not run; see the fairness log). "
               "Their means are over the seeds shown; they count in the PRIMARY pooled results and CIs (one per-setting mean each) "
               "and are left out of the SECONDARY ones (20 seeds only):\n\n"
               + md(few.drop(columns="eps")) + "\n")
    out = ["# Baseline comparison: AgentQO against 2025-2026 methods (offline replay)\n\n",
           "Registered rules: prereg/baselines_hypotheses.md (tag prereg-baselines-v1). Every number here is regenerated by "
           "scripts/baselines/make_all.sh from results/v2/B/raw. Regret and accuracy gaps are in accuracy points (x 100).\n\n",
           "Latency scope: the 3-objective methods use the critical-path latency proxy on all 17 settings. Atlas and the "
           "isolated mean are scored on the 8 settings with measured p95 only, so every comparison scored on measured p95 "
           "(HB2 and its details) covers those 8 settings only (fairness log 48).\n\n",
           "## 1. Registered hypotheses\n\n", *V,
           "\n## 2. Where AgentQO loses or ties\n\n", *([f"- {x}\n" for x in L] or ["- none\n"]),
           "\n## 3. Exploratory results\n\nFigures: results/v2/B/figures/.\n\n", *X,
           "\n## 4. Baseline fidelity\n\n", (B / "fidelity.md").read_text(),
           "\nReproduction details: results/v2/B/reproduction_checks.md. Deviations: results/v2/B/fairness_log.md.\n",
           "\n## 5. Limitations\n\n", (B / "limitations.md").read_text(),
           "\n## 6. What did not run\n\n", dn]
    (OUT / "summary.md").write_text("".join(out))
    figures(s, h1, g2, h3, con, label)

#!/usr/bin/env python3
"""RQ2 interaction errors (v3 f4_interaction): |estimate - measured accuracy| for every plan of every response table.

    python3 scripts/v2/interaction_errors.py [--tables results/v2/B/tables] [--out results/v2/interaction]

Fairness log 169. Accuracy of a plan = mean `correct` over the table's eval split (primary; v3 "full eval problems")
and, reported beside it, over every problem in the table (eval + new). A plan is the set of options "position=tier"
for its agents not on the small tier (genome digit != 0), so singles are one agent at its assigned tier and pairs are
two agents; the estimators are the repo's (scripts/v2/rules_report.estimator_tables, agentqo.policies.v2_rules):
independence_additive = all-small + sum of single gains (clipped to [0, 1]), pairwise_corrected = additive + the
measured interaction of each top-3 pair. Errors in accuracy points; mean and max over all plans and over held-out
plans (plans none of the estimators was given). The unclipped additive estimate is also reported.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from scripts.v2.rules_report import estimator_tables  # noqa: E402

EST = ("independence_additive", "pairwise_corrected")


def options(genome: str) -> frozenset:
    return frozenset(f"{i}={g}" for i, g in enumerate(genome) if g != "0")


def setting_rows(name: str, table: pd.DataFrame, scope: str) -> dict:
    acc = table.groupby("genome")["correct"].mean()
    n_prob = table.groupby("genome")["task_id"].nunique()
    assert n_prob.nunique() == 1, f"{name} {scope}: plans scored on different problem counts"
    assert "0" * len(acc.index[0]) in acc.index, f"{name}: no all-small plan"
    true_acc = {options(g): float(a) for g, a in acc.items()}
    opts = sorted({o for p in true_acc for o in p})
    _, detail, _ = estimator_tables(true_acc, opts, 3)
    d = pd.DataFrame(detail)
    d["err"] = 100 * (d.estimate - d.accuracy).abs()
    row = {"setting": name, "scope": scope, "n_plans": len(true_acc), "n_problems": int(n_prob.iloc[0])}
    for e in EST:
        x = d[d.estimator == e]
        row[f"{e}_mean"], row[f"{e}_max"] = x.err.mean(), x.err.max()
        row[f"{e}_mean_held_out"], row[f"{e}_max_held_out"] = x[x.held_out].err.mean(), x[x.held_out].err.max()
    base = true_acc[frozenset()]
    raw = np.array([base + sum(true_acc[frozenset({o})] - base for o in p) for p in true_acc])
    err = 100 * np.abs(raw - np.array(list(true_acc.values())))
    row["additive_unclipped_mean"], row["additive_unclipped_max"] = err.mean(), err.max()
    return row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tables", default="results/v2/B/tables")
    ap.add_argument("--out", default="results/v2/interaction")
    a = ap.parse_args()
    files = sorted(f for f in Path(a.tables).glob("*.parquet")
                   if not f.stem.endswith("_latency") and f.stem != "isolated_profiles")
    assert len(files) == 17, [f.stem for f in files]
    rows = []
    for f in files:
        t = pd.read_parquet(f, columns=["genome", "task_id", "split", "correct"])
        rows += [setting_rows(f.stem, t[t.split == "eval"], "eval"), setting_rows(f.stem, t, "all problems")]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "interaction_errors.csv", index=False)
    show = df[["setting", "scope", "n_plans", "n_problems"] + [c for c in df if c.endswith(("_mean", "_max",
                                                                                           "held_out"))]]
    (out / "interaction_errors.md").write_text(
        "# RQ2 interaction errors (accuracy points; scripts/v2/interaction_errors.py, fairness log 169)\n\n"
        + "| " + " | ".join(show) + " |\n|" + "---|" * show.shape[1] + "\n"
        + "".join("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |\n"
                  for r in show.itertuples(index=False)))
    print(show.to_string(index=False, float_format=lambda v: f"{v:.2f}"))


if __name__ == "__main__":
    main()

"""EXPLORATORY (confound check 1c): per-plan, per-problem agreement between two lease runs of the same plans on the
same problems. Reads results/v2/<run>/h3_per_problem.csv only; writes results/split_confirmation/exploratory/run_to_run.csv
(one row per pair and plan) and prints one summary line per pair.
    third_party/.venvs/main/bin/python scripts/split_confirmation/run_to_run.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V2 = ROOT / "results" / "v2"
# pair, setting, run 1, run 2, what differs (from the lease queue logs and run configs)
PAIRS = [
    ("math_q15_7 P2 vs X4", "P2/math_q15_7/plans", "X4/math_q15_7/plans", "same VM-A, both len 8192, fresh cache: pure run-to-run"),
    ("hotpot_q15_7 P2 vs X4", "P2/hotpot_q15_7/plans", "X4/hotpot_q15_7/plans", "same VM-A, both len 8192, fresh cache: pure run-to-run"),
    ("math_granite P4 vs X10r", "P4/math_granite/plans", "X10r_vmB/math_granite/plans", "same VM-B, both len 8192, fresh cache: pure run-to-run"),
    ("math_phi P4b vs X10r", "P4b/math_phi/plans", "X10r_vmB/math_phi/plans", "same VM-B, both len 8192, fresh cache: pure run-to-run"),
    ("math_granite X10r vs X10", "X10r_vmB/math_granite/plans", "X10_vmB/math_granite/plans", "same VM-B, len 8192 -> 4096 (the X2 setting)"),
    ("math_phi X10r vs X10", "X10r_vmB/math_phi/plans", "X10_vmB/math_phi/plans", "same VM-B, len 8192 -> 4096 (the X2 setting)"),
    ("math_q15_7 all_small, eval: P2 vs X12", "P2/math_q15_7/plans", "X12/math_q15_7/eval", "VM-A, len 8192 -> 4096, fresh cache"),
    ("math_q15_7 all_small, new: X2 vs X12", "X2/math_q15_7/plans", "X12/math_q15_7/x2", "VM-A, both len 4096, fresh cache: pure run-to-run"),
    ("math_granite all_small, eval: P4 vs X12", "P4/math_granite/plans", "X12/math_granite/eval", "VM-B 8192 -> VM-A 4096"),
    ("math_granite all_small, new: X2 vs X12", "X2_vmB/math_granite/plans", "X12/math_granite/x2", "VM-B -> VM-A, both len 4096"),
]


def load(run):
    d = pd.read_csv(V2 / run / "h3_per_problem.csv", dtype={"task_id": str})
    return d.pivot(index="plan", columns="task_id", values="correct")


def main():
    rows = []
    for name, r1, r2, what in PAIRS:
        a, b = load(r1), load(r2)
        plans = a.index.intersection(b.index)
        tasks = a.columns.intersection(b.columns)
        a, b = a.loc[plans, tasks], b.loc[plans, tasks]
        for p in plans:
            dd = None
            if "all_large" in plans and p != "all_large":
                dd = 100 * ((b.loc[p] - b.loc["all_large"]).mean() - (a.loc[p] - a.loc["all_large"]).mean())
            rows.append({"pair": name, "differs": what, "plan": p, "problems": len(tasks),
                         "agreement": (a.loc[p] == b.loc[p]).mean(), "acc_run1": a.loc[p].mean(), "acc_run2": b.loc[p].mean(),
                         "delta_acc_points": 100 * (b.loc[p].mean() - a.loc[p].mean()), "delta_diff_to_all_large_points": dd})
    out = pd.DataFrame(rows)
    (ROOT / "results/split_confirmation/exploratory").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "results/split_confirmation/exploratory/run_to_run.csv", index=False)
    for name, g in out.groupby("pair", sort=False):
        al = g[g.plan == "all_large"]
        dd = g.delta_diff_to_all_large_points.dropna()
        print(f"{name} | {g.differs.iloc[0]} | plans {len(g)}, problems {g.problems.iloc[0]} | agreement min/median/max "
              f"{g.agreement.min():.3f}/{g.agreement.median():.3f}/{g.agreement.max():.3f} | all_large agree "
              f"{al.agreement.iloc[0] if len(al) else float('nan'):.3f} delta {al.delta_acc_points.iloc[0] if len(al) else float('nan'):+.2f} | "
              f"plan delta mean {g.delta_acc_points.mean():+.2f} |mean| {g.delta_acc_points.abs().mean():.2f} | "
              + (f"diff-to-all-large shift mean {dd.mean():+.2f} sd {dd.std():.2f} max|.| {dd.abs().max():.2f}" if len(dd) else ""))


if __name__ == "__main__":
    main()

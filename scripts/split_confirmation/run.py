"""Step 3 full run (prereg-split-v1): both arms, 9 settings x 20 seeds x 4 budgets, plus the registered math_tiers all-14B
secondary; then scoring on new problems and the HS1-B / HS1g rows. Jobs ordered by seed (every setting at seed 0 first).
One job = (setting, seed); its rows go to results/split_confirmation/raw_parts/<setting>/s<seed>.csv and
..._bias.csv, written to .part and renamed when complete, so a restart skips finished jobs.

    nice -n 10 third_party/.venvs/main/bin/python scripts/split_confirmation/run.py
"""
import csv
import sys
import time
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import agentqo.split_confirm as SC  # noqa: E402

SETTINGS = ["math_q15_7", "math_phi", "math_granite", "math_tiers", "complex_q15_7", "math500_q15_7", "code_c15_7",
            "hotpot_q15_7", "hotpot_iso_q15_7"]
LEVELS, SEEDS = (0.01, 0.05, 0.10, 0.30), range(20)
OUT = ROOT / "results" / "split_confirmation" / "raw_parts"
COLS = ["setting", "seed", "budget", "arm", "ref", "na", "pick", "front", "S", "x", "m", "R", "rounds", "stop", "cells_A",
        "cells_B", "cells_total", "budget_cells", "eval_acc", "A_acc", "B_acc", "eval_cost", "new_acc", "new_cost",
        "failure", "extra_cost_share", "gap_to_ref", "ref_new_acc", "small_new_acc"]
BCOLS = ["setting", "seed", "budget", "arm", "ref", "plan", "n_sel", "d_sel", "d_B", "d_eval_all", "d_new"]


def job(s: str, seed: int, t):
    names = lambda rows: ";".join(t.plans[r] for r in rows)  # noqa: E731
    A, B = SC.split(t.Q, seed)
    sel = []                                                     # selection first, for every budget and reference
    for tier in ([1, 2] if s == "math_tiers" else [1]):
        for f in LEVELS:
            for res in (SC.aq_full(t, f, seed, tier), SC.aq_split(t, f, seed, tier)):
                sel.append((f, tier, res))
    import agentqo.split_confirm_score as SS                    # scoring only after every pick of this job is fixed
    new = SS.load_new(s, t.plans)
    rows, brows = [], []
    for f, tier, r in sel:
        ref, small = SC.ref_row(t, tier), t.all_small
        row = {"setting": s, "seed": seed, "budget": f, "arm": r["arm"], "ref": t.tiers[tier], "na": r["na"],
               "budget_cells": r["budget"]}
        if not r["na"]:
            p = r["pick"]
            row.update(pick=t.plans[p], front=names(r["front"]), S=names(r.get("S", [])), x=r["x"], m=r["m"],
                       R=r.get("R", ""), rounds=len(r.get("rounds", [])), stop=r.get("stop", ""), cells_A=r["cells_A"],
                       cells_B=r["cells_B"], cells_total=r["cells_A"] + r["cells_B"], eval_acc=t.acc[p],
                       A_acc=t.correct[p, A].mean(), B_acc=t.correct[p, B].mean(), eval_cost=t.usd[p],
                       **SS.score(new, p, ref, small), ref_new_acc=new["correct"][ref].mean(),
                       small_new_acc=new["correct"][small].mean())
            if f == 0.10:                                        # HS1-B (AQ-split shortlist) and HS1g (AQ-full front)
                split_arm = r["arm"] == "AQ-split"
                tt, seen = (SC.sub(t, A), r["seen_A"]) if split_arm else (t, r["seen"])
                for pl in (r["S"] if split_arm else r["front"]):
                    d = SS.deltas(tt.correct, seen, pl, ref, new["correct"])
                    brows.append({"setting": s, "seed": seed, "budget": f, "arm": r["arm"], "ref": t.tiers[tier],
                                  "plan": t.plans[pl], "n_sel": int(seen[pl].sum()), "d_sel": d["d_sel"],
                                  "d_B": (t.correct[pl, B] - t.correct[ref, B]).mean() if split_arm else "",
                                  "d_eval_all": t.acc[pl] - t.acc[ref], "d_new": d["d_new"]})
        rows.append(row)
    return rows, brows


def write(path: Path, cols, rows):
    tmp = path.with_suffix(".part")
    with tmp.open("w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows({k: (repr(float(v)) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()} for r in rows)
    tmp.rename(path)


def main():
    tables = {}
    for seed in SEEDS:
        for s in SETTINGS:
            out, bout = OUT / s / f"s{seed}.csv", OUT / s / f"s{seed}_bias.csv"
            if out.exists() and bout.exists():
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            try:
                t = tables.setdefault(s, SC.load_eval(s))
                rows, brows = job(s, seed, t)
                write(bout, BCOLS, brows)                         # the main file last: it marks the job finished
                write(out, COLS, rows)
                print(s, f"s{seed}", "ok", round(time.time() - t0, 1), flush=True)
            except Exception:
                print(s, f"s{seed}", "ERROR", round(time.time() - t0, 1), flush=True)
                traceback.print_exc()
                sys.stdout.flush()


if __name__ == "__main__":
    print("ARGV", time.strftime("%Y-%m-%dT%H:%M:%S"), " ".join(sys.argv), flush=True)
    main()

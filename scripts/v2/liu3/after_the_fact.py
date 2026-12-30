"""After L5's result (fairness log 230), not registered: SCOPE and LLMSelector with EVERY plan they returned, the ones they
never evaluated included, and every pair kept. An upper bound on what any placement rule could get from their plans.

    third_party/.venvs/main/bin/python -m scripts.v2.liu3.after_the_fact
"""
import pandas as pd

from scripts.v2.liu import e2
from scripts.v2.liu.common import md_table
from scripts.v2.liu3 import l5


def main():
    l5.require_tag()
    ns, _ = e2.ctx()
    sets, out = {s: l5.setting(s) for s in ns["SETTINGS"]}, []
    for name in ("SCOPE", "LLMSelector"):
        fam, m = ns["COMPARATORS"][name]
        for r in ns["rerun_rows"](fam, m).itertuples(index=False):
            t, a, full, front = sets[r.setting]
            pr = [(t.plans.index(p), k) for p in dict.fromkeys(ns["recommended"](fam, m, r)) for k in range(a["p95"].shape[1])]
            out.append({"method": f"SCOPE eps{float(r.eps):g}" if name == "SCOPE" else name, "setting": r.setting, "seed": int(r.seed), "budget": r.budget,
                        "plans": len(pr) // 2, "hv3_ratio": e2.hv3_of(t, a, pr) / full if pr else 0.0})
    al = l5.C.pd.read_csv(l5.OUT / "L5/runs.csv", comment="#").assign(budget=lambda d: d.budget.astype(str))
    runs = pd.concat([al[al.method == "AQ-L"][["method", "setting", "seed", "budget", "hv3_ratio"]], pd.DataFrame(out)], ignore_index=True)
    v = pd.DataFrame([l5.verdict(runs, b, m) for b in l5.BUDGETS for m in dict.fromkeys(x["method"] for x in out)])
    v["comparator_plans"] = [runs[(runs.budget == b) & (runs.method == m)].plans.mean() for b, m in zip(v.budget, v.comparator)]
    l5.here(l5.C.write, v, "L5", "after_the_fact_all_returned_plans.csv")
    print("\n".join(md_table(v[["budget", "comparator", "comparator_plans", "AQ-L", "B", "diff", "lo", "hi", "holds"]], "after_the_fact_all_returned_plans.csv", "{:.4f}")))


if __name__ == "__main__":
    main()

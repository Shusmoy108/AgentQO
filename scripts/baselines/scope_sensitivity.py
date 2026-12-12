"""SCOPE Mac-vs-node sensitivity (PI request 2026-12-12; read-only, descriptive; fairness log 99). For the 21 SCOPE-repo jobs
of results/v2/B/equivalence/sample.csv: per budget row, hv_ratio of the recommended set and the final recommendation
(analyze.py's SCOPE pick: rows[-1]) with its true cost, accuracy and feasibility at the job's eps, Mac vs node.
Mac files: raw_parts, or superseded/mac_<method>/ for the methods rerun on the node; node files: equivalence/node/."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines import metrics as M  # noqa: E402
from agentqo.baselines import tables as T  # noqa: E402

W, EQ = ROOT / "third_party/.work", ROOT / "results/v2/B/equivalence"


def mac_file(m, s, k):
    f = W / "raw_parts/scope" / m / s / f"{k}.csv"
    return f if f.exists() else W / f"superseded/mac_{m}/raw_parts/scope" / m / s / f"{k}.csv"


def describe(t, r):
    rows = [t.plans.index(p) for p in r["plans"].split(";")] if r["plans"] else []
    thr = (1 - float(r["eps"])) * t.acc[t.all_large]
    p = rows[-1] if rows else None
    return dict(hv=M.hv_ratio(t, rows) if rows else 0.0, n=len(rows), evals=r["evaluations"], usd_spent=float(r["usd_spent"]),
                pick=t.plans[p] if p is not None else "", cost=t.usd[p] if p is not None else float("nan"),
                acc=t.acc[p] if p is not None else float("nan"), feas=bool(p is not None and t.acc[p] >= thr - 1e-12),
                gap=t.usd[p] / t.usd[t.acc >= thr - 1e-12].min() if p is not None else float("nan"))


tabs, out = {}, []
for j in csv.DictReader((EQ / "sample.csv").open()):
    if j["family"] != "scope":
        continue
    m, s, k = j["method"], j["setting"], j["key"]
    t = tabs.setdefault(s, T.load(s))
    A = list(csv.DictReader(mac_file(m, s, k).open()))
    B = list(csv.DictReader((EQ / "node/raw_parts/scope" / m / s / f"{k}.csv").open()))
    for a, b in zip(A, B):
        x, y = describe(t, a), describe(t, b)
        assert a["method"] == b["method"] and a["budget"] == b["budget"]
        out.append([a["method"], s, k, a["budget"], x["n"], y["n"], f"{x['hv']:.6f}", f"{y['hv']:.6f}", f"{y['hv'] - x['hv']:+.6f}",
                    f"{x['usd_spent']:.4f}", f"{y['usd_spent']:.4f}", x["pick"] == y["pick"], x["pick"], y["pick"],
                    f"{x['cost']:.6g}", f"{y['cost']:.6g}", f"{x['acc']:.4f}", f"{y['acc']:.4f}", x["feas"], y["feas"],
                    f"{x['gap']:.4f}", f"{y['gap']:.4f}"])
H = ["method", "setting", "key", "budget", "n_recs_mac", "n_recs_node", "hv_mac", "hv_node", "hv_diff", "usd_spent_mac",
     "usd_spent_node", "same_pick", "pick_mac", "pick_node", "pick_cost_mac", "pick_cost_node", "pick_acc_mac",
     "pick_acc_node", "feasible_mac", "feasible_node", "cost_gap_mac", "cost_gap_node"]
with (EQ / "scope_mac_vs_node.csv").open("w", newline="") as fh:
    csv.writer(fh).writerows([H] + out)
for o in out:
    if o[8] != "+0.000000" or not o[11] or o[9] != o[10]:
        print(*[o[i] for i in (0, 1, 2, 3, 6, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19, 20, 21)])
print("rows", len(out), "hv or pick differ", sum(1 for o in out if o[8] != "+0.000000" or not o[11]),
      "usd_spent differs", sum(1 for o in out if o[9] != o[10]))

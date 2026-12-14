"""MALBO Mac vs node (fairness log 126, step 3; report only, changes nothing; reported like SCOPE's, entry 100).
For every MALBO job (17 settings x seeds 0-19), each budget row of the Mac file (superseded/mac_malbo/) against the node
rerun (raw_parts): identical row or not; evaluations, set size and HV ratio (analyze.py's metric) on both machines.
Writes results/v2/B/equivalence/malbo_mac_vs_node.csv (per row) and malbo_mac_vs_node.md (per setting)."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines import metrics as M  # noqa: E402
from agentqo.baselines import tables as T  # noqa: E402

W, EQ = ROOT / "third_party/.work", ROOT / "results/v2/B/equivalence"
MAC, NODE = W / "superseded/mac_malbo/raw_parts/malbo/botorch_qlogehvi", W / "raw_parts/malbo/botorch_qlogehvi"


def hv(t, r):
    rows = [t.plans.index(p) for p in r["plans"].split(";")] if r["plans"] else []
    return M.hv_ratio(t, rows) if rows else 0.0


out, per = [], defaultdict(lambda: defaultdict(float))
for f in sorted(MAC.glob("*/*.csv")):
    s, k = f.parent.name, f.stem
    g = NODE / s / f.name
    if not g.exists():
        sys.exit(f"node file missing: {g}")
    t = T.load(s)
    A, B = list(csv.DictReader(f.open())), list(csv.DictReader(g.open()))
    assert [a["budget"] for a in A] == [b["budget"] for b in B], f
    p = per[s]
    p["jobs"] += 1
    p["jobs_identical"] += all(a == b for a, b in zip(A, B))
    for a, b in zip(A, B):
        same = a == b
        x, y = hv(t, a), hv(t, b)
        out.append([s, k, a["budget"], same, a["evaluations"], b["evaluations"], len(a["plans"].split(";")),
                    len(b["plans"].split(";")), a["plans"] == b["plans"], f"{x:.6f}", f"{y:.6f}", f"{y - x:+.6f}"])
        p["rows"] += 1
        p["rows_identical"] += same
        p["sets_identical"] += a["plans"] == b["plans"]
        p["hv_mac"] += x
        p["hv_node"] += y
        p["abs_diff"] += abs(y - x)
        p["max_abs_diff"] = max(p["max_abs_diff"], abs(y - x))
H = ["setting", "job", "budget", "row_identical", "evaluations_mac", "evaluations_node", "n_plans_mac", "n_plans_node",
     "same_set", "hv_mac", "hv_node", "hv_diff_node_minus_mac"]
with (EQ / "malbo_mac_vs_node.csv").open("w", newline="") as fh:
    csv.writer(fh).writerows([H] + out)
L = ["# MALBO (botorch_qlogehvi): Mac vs node (fairness log 126; report only, changes nothing)\n",
     "Every budget row of every job (seeds 0-19), the superseded Mac file against the node rerun. HV ratio as in analyze.py.\n",
     "| setting | jobs identical | rows identical | same plan set | mean HV Mac | mean HV node | mean abs HV diff | max abs HV diff |",
     "|---|---|---|---|---|---|---|---|"]
tot = defaultdict(float)
for s, p in sorted(per.items()):
    n = p["rows"]
    L.append(f"| {s} | {int(p['jobs_identical'])}/{int(p['jobs'])} | {int(p['rows_identical'])}/{n:.0f} | "
             f"{int(p['sets_identical'])}/{n:.0f} | {p['hv_mac'] / n:.4f} | {p['hv_node'] / n:.4f} | {p['abs_diff'] / n:.4f} | "
             f"{p['max_abs_diff']:.4f} |")
    for key in ("jobs", "jobs_identical", "rows", "rows_identical"):
        tot[key] += p[key]
L.append(f"\nAll: {int(tot['jobs_identical'])}/{int(tot['jobs'])} jobs identical, {int(tot['rows_identical'])}/{int(tot['rows'])} rows identical.")
(EQ / "malbo_mac_vs_node.md").write_text("\n".join(L) + "\n")
print("\n".join(L))

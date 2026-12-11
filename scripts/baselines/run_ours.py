"""AgentQO (frozen, prereg/agentqo_frozen_config.yaml) and the fixed references on every replay table.

    third_party/.venvs/main/bin/python scripts/baselines/run_ours.py
Writes results/v2/B/raw/<method>/<setting>.csv (same columns as the adapters, plus est = observed accuracy per plan).
"""
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines import tables as T  # noqa: E402
from agentqo.baselines.agentqo_method import CONFIG, agentqo, natural_budget  # noqa: E402
from agentqo.baselines.refs import random_search, structural_rows  # noqa: E402

RAW = ROOT / "results" / "v2" / "B" / "raw"
COLS = ["method", "setting", "seed", "budget", "eps", "evaluations", "usd_spent", "plans", "stop", "est"]


def one(s):
    t = T.load(s)
    out = {"agentqo": [], "ref_random_search": [], "ref_structural": [], "ref_all_small": [], "ref_all_large": []}
    names = lambda rows: ";".join(t.plans[r] for r in rows)  # noqa: E731
    for seed in CONFIG["seeds"]:
        for f in CONFIG["budgets"]:
            E = int(f * t.P * t.Q)
            r = agentqo(t, E, seed)
            out["agentqo"].append(["agentqo", s, seed, f, "", r["evals"], repr(r["usd"]), names(r["rows"]), "budget",
                                   ";".join(repr(x) for x in r["est"])])
            r = random_search(t, E, seed)
            out["ref_random_search"].append(["ref:random_search", s, seed, f, "", r["evals"], repr(r["usd"]), names(r["rows"]),
                                             "budget", ";".join(repr(x) for x in r["est"])])
        E = natural_budget(t)
        r = agentqo(t, E, seed)
        out["agentqo"].append(["agentqo", s, seed, "natural", "", r["evals"], repr(r["usd"]), names(r["rows"]),
                               f"natural budget {E}", ";".join(repr(x) for x in r["est"])])
    out["ref_structural"].append(["ref:structural_rule", s, "", "any", "", 0, "0.0", names(structural_rows(t)), "no evaluations", ""])
    out["ref_all_small"].append(["ref:all_small", s, "", "any", "", 0, "0.0", t.plans[t.all_small], "no evaluations", ""])
    out["ref_all_large"].append(["ref:all_large", s, "", "any", "", 0, "0.0", t.plans[t.all_large], "no evaluations", ""])
    for m, rows in out.items():
        p = RAW / m / f"{s}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(COLS)
            w.writerows(rows)
    return s


if __name__ == "__main__":
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 1) as ex:
        for s in ex.map(one, T.SETTINGS):
            print(s, flush=True)

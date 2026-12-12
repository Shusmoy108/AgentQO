"""CPU time of every frozen-AgentQO job, under the CPU-time cap of fairness log 73 (1 hour per job, as for the baselines).

    third_party/.venvs/main/bin/python scripts/baselines/agentqo_cpu_check.py
A job = one (setting, seed), all budgets plus the natural budget, as in run_ours.py; the baseline adapters run all budgets
of a seed in one process too. Writes only results/v2/B/agentqo_cpu_seconds.csv; the raw results are not touched.
"""
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines import tables as T  # noqa: E402
from agentqo.baselines.agentqo_method import CONFIG, agentqo, natural_budget  # noqa: E402

CAP_S = 3600
out = ROOT / "results" / "v2" / "B" / "agentqo_cpu_seconds.csv"
with out.open("w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["setting", "seed", "cpu_seconds", "over_cap"])
    for s in T.SETTINGS:
        t = T.load(s)
        for seed in CONFIG["seeds"]:
            c0 = time.process_time()
            for f in CONFIG["budgets"]:
                agentqo(t, int(f * t.P * t.Q), seed)
            agentqo(t, natural_budget(t), seed)
            c = time.process_time() - c0
            w.writerow([s, seed, round(c, 2), c > CAP_S])
            fh.flush()
        print(s, flush=True)

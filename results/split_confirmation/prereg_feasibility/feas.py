# Pre-registration feasibility (throwaway): frozen AgentQO with the x-rule, on _eval tables only. No new-problem file is read.
import math, sys, time, json
import numpy as np, pandas as pd
sys.path.insert(0, "/Users/shusmoychowdhury/AgentQO")
import agentqo.baselines.agentqo_method as AM
from agentqo.baselines.tables import Table, graph, MULTI
EV = "/Users/shusmoychowdhury/AgentQO/results/split_confirmation/tables/{}_eval.parquet"

def load_eval(s):
    df = pd.read_parquet(EV.format(s)); assert set(df.split) == {"eval"}
    plans = list(df.drop_duplicates("plan").plan)
    g = np.array([[int(c) for c in df.drop_duplicates("plan").set_index("plan").genome[p]] for p in plans], dtype=np.int8)
    m = lambda c: df.pivot(index="plan", columns="task_id", values=c).loc[plans]
    c = m("correct")
    return Table(s, list(graph(s)), ["small", "large"] + (["xl"] if s in MULTI else []), plans, g, list(c.columns),
                 c.to_numpy(float), m("cost_usd").to_numpy(float), m("latency_s").to_numpy(float))

def sub(t, cols):
    return Table(t.name, t.agents, t.tiers, t.plans, t.genomes, [t.tasks[i] for i in cols], t.correct[:, cols], t.cost[:, cols], t.latency[:, cols])

def ref_row(t):
    return t.row([len(t.tiers) - 1] * t.n) if t.name == "math_tiers" else t.all_large

class Rec(AM.Evaluator):
    last = None
    def __init__(self, *a):
        super().__init__(*a); Rec.last = self

def with_ref(t, budget, seed):
    """Smallest x (multiple of 25) with m <= x; returns (x, m, rows) or None (not applicable)."""
    AM.Evaluator = Rec
    perm = np.random.default_rng(seed).permutation(t.Q); ref = ref_row(t)
    for x in range(0, int(budget) + 1, 25):
        r = AM.agentqo(t, budget - x, seed)
        if not r["rows"]:
            return None
        ev = Rec.last; m = int(ev.seen[r["rows"]].sum(1).max())
        if m <= x:
            need = int((~ev.seen[ref, perm[:m]]).sum())
            assert ev.spent + need <= budget
            return x, m, r["rows"]
        if x >= t.Q + 25:
            return None
    return None


def grid(out):
    import csv
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["setting", "level", "seed", "arm", "budget", "x", "m", "front", "na"])
        for s in ["math_q15_7", "math_phi", "math_granite", "math_tiers", "complex_q15_7", "math500_q15_7", "code_c15_7",
                  "hotpot_q15_7", "hotpot_iso_q15_7"]:
            t = load_eval(s)
            for f in (0.01, 0.05, 0.10, 0.30):
                Bc = int(f * t.P * t.Q)
                for seed in range(20):
                    A = np.random.default_rng([seed, 1]).permutation(t.Q)[: t.Q // 2]
                    for arm, tt, b in (("full", t, Bc), ("A", sub(t, np.sort(A)), int(0.6 * Bc))):
                        r = with_ref(tt, b, seed)
                        w.writerow([s, f, seed, arm, b, *(r[:2] if r else ("", "")), len(r[2]) if r else 0, int(r is None)])
                    fh.flush()
            print(s, "done", flush=True)


if __name__ == "__main__" and sys.argv[1] == "grid":
    grid(sys.argv[2])
elif __name__ == "__main__":
    s = sys.argv[1]; t = load_eval(s); t0 = time.time()
    print(with_ref(t, int(0.1 * t.P * t.Q), 0)[:2], round(time.time() - t0, 1), "s")

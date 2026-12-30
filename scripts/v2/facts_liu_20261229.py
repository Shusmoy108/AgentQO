"""Counts quoted in results/v2/review/FACTS_LIU_20261229.md (F1, F6, F7, F10, F11). Descriptive; reads existing files only.

    third_party/.venvs/main/bin/python -m scripts.v2.facts_liu_20261229 > results/v2/review/facts_liu_counts.txt      # node
"""
import concurrent.futures as cf
import csv
import glob
import gzip
import os

import numpy as np
import pandas as pd

from agentqo.search.ground_truth import hv2, load_setting, true_hv

S={"math_q15_7":"P2/math_q15_7","hotpot_q15_7":"P2/hotpot_q15_7","hotpot_iso_q15_7":"P2/hotpot_iso_q15_7","math_tiers":"P2b/math_tiers","complex_q15_7":"P2c/complex_q15_7","math_q3_14":"P3/math_q3_14","math_granite":"P4/math_granite","math_phi":"P4b/math_phi"}
R='results/v2/'
def op(p): return open(p) if os.path.exists(p) else gzip.open(p+'.gz','rt')
def one(s):
    tasks={};tok={}
    with op(R+S[s]+'/plans/h3_calls.csv') as f:
        for r in csv.DictReader(f):
            if r['task_id'] not in tasks:
                if len(tasks)>=64: continue
                tasks[r['task_id']]=1
            tok[(r['plan'],r['task_id'],r['node_id'])]=(float(r['prompt_tokens']),float(r['completion_tokens']),r['model'])
    out=[]
    for base in('X1','X1_vmB','X1b','X1b_vmB'):
        for f in sorted(glob.glob(f'{R}{base}/{s}/*/placement_calls.csv')+glob.glob(f'{R}{base}/{s}/*/placement_calls.csv.gz')):
            if 'superseded' in f: continue
            n=same=samep=mm=miss=0;T=set();dc=tc=0
            with op(f.removesuffix('.gz')) as g:
                for r in csv.DictReader(g):
                    T.add(r['task_id']);k=(r['plan'],r['task_id'],r['node_id'])
                    if k not in tok: miss+=1;continue
                    n+=1;p,c,m=tok[k];q=float(r['completion_tokens']);same+=c==q;samep+=p==float(r['prompt_tokens']);mm+=m!=r['model'];dc+=q-c;tc+=c
            pl={r['plan'] for r in csv.DictReader(open(os.path.dirname(f)+'/placement_summary.csv'))}
            out.append((base,s,f.split('/')[-2],len(pl),len(T),T==set(tasks),n,round(same/max(n,1),3),round(samep/max(n,1),3),round(100*dc/max(tc,1),2),mm,miss))
    return out


def f1():
    print("F1 base setting placement plans problems same64 calls same_completion same_prompt total_completion_diff% model_mismatch missing")
    with cf.ProcessPoolExecutor(4) as ex:
        for o in ex.map(one, S):
            for x in o:
                print(*x)
    m = {"separate": "math_q15_7", "shared": "math_q15_7", "cal_qwen_hotpot": "hotpot_q15_7", "cal_qwen3_14_math": "math_q3_14",
         "cal_granite_math": "math_granite", "cal_granite_hotpot": "hotpot_granite", "cal_phi_math": "math_phi"}
    p5, x1 = set(), set()
    for f in glob.glob(R + "P5/*/placement_summary.csv"):
        d = os.path.basename(os.path.dirname(f))
        s = next((m[q] for q in sorted(m, key=len, reverse=True) if d.startswith(q)), None)
        x = pd.read_csv(f)
        p5 |= {(s, a, b) for a, b, k in zip(x.plan, x.placement, x.k) if k == 16}
    for r in pd.read_csv("results/latsim/X1_coverage.csv").itertuples():
        x = pd.read_csv(R + r.summary)
        x1 |= {(r.setting, a, b) for a, b in zip(x.plan, x.placement)}
    o = x1 & p5
    print("X1 pairs", len(x1), "| also timed in P5 at K=16:", len(o), dict(sorted(pd.Series([s for s, *_ in o]).value_counts().items())),
          "| separate", sum(b == "separate" for *_, b in o), "shared", sum(b == "shared" for *_, b in o))


def f6():
    d = pd.read_csv(R + "deploy2/reruns/agentqo/agentqo/math_q15_7/all.evals.csv")
    x = d[d.run == "s0_b0.05"].reset_index(drop=True)
    print("F6 evaluations", len(x), "repeated cells", x.duplicated(["plan", "col"]).sum())
    print(x.groupby((x.plan != x.plan.shift()).cumsum()).agg(plan=("plan", "first"), n=("col", "size")).to_string(header=False))
    q = [y[(y.method == "agentqo") & (y.seed.astype(str) == "0") & (y.budget.astype(str) == "0.05")].iloc[0].astype(str)
         for y in (pd.read_csv(R + "B/raw/agentqo/math_q15_7.csv"), pd.read_csv(R + "deploy2/reruns/agentqo/agentqo/math_q15_7/all.csv"))]
    print("registered row equals rerun row:", q[0].tolist() == q[1].tolist(), "|", q[0].plans)


def f7():
    for s in ("math_q15_7", "hotpot_q15_7"):
        g = load_setting(s, with_latency=False)
        x = {r["plan"]: float(r["accuracy"]) for r in csv.DictReader(open(f"{R}X4/{s}/plans/h3_plans.csv"))}
        a = np.array([x[n] for n in g.names])
        h0, h1, d = true_hv(g), hv2(a, g.cost, g.cost.max()), 100 * (a - g.acc)
        print(f"F7 {s}: HV {h0:.5f} -> {h1:.5f} ({100 * (h1 / h0 - 1):+.3f}%); accuracy change per plan, points: mean abs "
              f"{abs(d).mean():.3f}, SD {d.std(ddof=1):.3f}, max abs {abs(d).max():.3f}; {len(d)} plans")


def f10():
    r = pd.read_csv("results/split_confirmation/raw/runs.csv")
    r = r[r.ref == "large"]
    x = r[r.na.astype(str) != "True"].copy()
    x["all_large"] = x.pick == "all_large"
    s = x[x.arm == "AQ-split"]
    print("F10 runs over budget:", (x.cells_total > x.budget_cells).sum())
    print(pd.crosstab([s.budget, s.stop], s.all_large).to_string())
    print(x.groupby(["budget", "arm"]).all_large.agg(["sum", "size"]).to_string())


def f11():
    d = pd.read_parquet(R + "B/tables/math_q15_7.parquet")
    p = d[d.split == "eval"].groupby("plan").agg(acc=("correct", "mean"), usd=("cost_usd", "mean"))
    p["front"] = [not ((p.acc >= q.acc) & (p.usd <= q.usd) & ((p.acc > q.acc) | (p.usd < q.usd))).any() for q in p.itertuples()]
    m = pd.read_parquet(R + "B/tables/math_q15_7_latency.parquet")
    m = m[(m.k == 16) & (m.flag == "measured")].pivot(index="plan", columns="placement", values="measured_p95")
    print("F11", len(p), "plans"); print(p[p.front | (p.index == "all_large")].join(m).sort_values("usd").round(6).to_string())
    for lim in (4, 5, 6, 7):
        for pl in ("separate", "shared"):
            q = m[pl][m[pl] <= lim].sort_values()
            print(f"<= {lim} s {pl}: {len(q)}:", ", ".join(f"{n} {v:.3f}" for n, v in q.items()))


if __name__ == "__main__":
    for f in (f1, f6, f7, f10, f11):
        f()

"""STEP 0: replay tables shared by every method (AgentQO included). Nothing here calls a model.

    python -m agentqo.baselines.tables        # builds results/v2/B/tables/*.parquet and cost_check.csv

<setting>.parquet           plan, genome, task_id, split (eval | new), correct, cost_usd, latency_s
<setting>_latency.parquet   plan, placement, k, measured_p95, n_repeats, latsim_frozen_p95, flag (measured | predicted)
isolated_profiles.parquet   setting, role, tier, model, k, mean_s, p95_s, p99_s, n_calls, source

cost_usd is scripts/v2/cost_report.py's price (agentqo.metrics.cost_model.api_usd, configs/v2_prices.yaml), per problem.
latency_s is the critical path over the workflow graph of the calls' recorded latency_s in h3_calls (batch quality runs,
not a placement test). Only numpy, pandas and pyarrow are needed to LOAD a table, so every baseline's own environment can.
"""
from __future__ import annotations

import io
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V2 = ROOT / "results" / "v2"
B = V2 / "B"
TABLES = B / "tables"
LATSIM_TAG = "latsim-frozen-20261117T133315Z"

# setting: (eval plans dir, P6 per-plan cost file, new-problem plans dir or None)
SETTINGS: Dict[str, tuple] = {
    "math_q15_7": ("P2/math_q15_7/plans", "P6/math_q15_7/cost/plan_costs.csv", "X2/math_q15_7/plans"),
    "hotpot_q15_7": ("P2/hotpot_q15_7/plans", "P6/hotpot_q15_7/cost/plan_costs.csv", "X2/hotpot_q15_7/plans"),
    "hotpot_iso_q15_7": ("P2/hotpot_iso_q15_7/plans", "P6/hotpot_iso_q15_7/cost/plan_costs.csv", "X2/hotpot_iso_q15_7/plans"),
    "math_tiers": ("P2b/math_tiers/plans", "P6/math_tiers/tiers/tier_pareto.csv", "X9_vmB/math_tiers/plans"),
    "complex_q15_7": ("P2c/complex_q15_7/plans", "P6/complex_q15_7/cost/plan_costs.csv", "X8/complex_q15_7/plans"),
    "math_q3_14": ("P3/math_q3_14/plans", "P6/math_q3_14/cost/plan_costs.csv", None),
    "math_granite": ("P4/math_granite/plans", "P6/math_granite/cost/plan_costs.csv", "X2_vmB/math_granite/plans"),
    "hotpot_granite": ("P4/hotpot_granite/plans", "P6/hotpot_granite/cost/plan_costs.csv", None),
    "hotpot_iso_granite": ("P4/hotpot_iso_granite/plans", "P6/hotpot_iso_granite/cost/plan_costs.csv", None),
    "math_phi": ("P4b/math_phi/plans", "P6/math_phi/cost/plan_costs.csv", "X2_vmB/math_phi/plans"),
    "hotpot_phi": ("P4b/hotpot_phi/plans", "P6/hotpot_phi/cost/plan_costs.csv", None),
    "math500_q15_7": ("X5/math500_q15_7/plans", "P6_X/X5_math500_q15_7/plan_costs.csv", "X11/math500_q15_7/plans"),
    "code_c15_7": ("X7_vmB/code_c15_7/plans", "P6_X/X7_code_c15_7/plan_costs.csv", "X11/code_c15_7/plans"),
    "math_q7_32": ("X6/math_q7_32/plans", "P6_X/X6_math_q7_32/plan_costs.csv", None),
    "math500_q7_32": ("X6/math500_q7_32/plans", "P6_X/X6_math500_q7_32/plan_costs.csv", None),
    "hotpot_q7_32": ("X6/hotpot_q7_32/plans", "P6_X/X6_hotpot_q7_32/plan_costs.csv", None),
    "x3_cross_family": ("X3_vmB/plans_2", "P6_X/X3_math_xfamily/plan_costs.csv", None),
}
NEW = [s for s, v in SETTINGS.items() if v[2]]          # settings with new-problem data
X11 = ["math500_q15_7", "code_c15_7"]                   # the "no home advantage" subset
MULTI = ["math_tiers", "x3_cross_family"]               # three model choices per agent

# Workflow graphs: node -> inputs. math / hotpot / complex are scripts.run_real_pipeline.WORKFLOWS (checked in
# tests/test_baselines_tables.py); code is create_code_workflow of branch v2-lease2-x (75da2c83c), absent from main.
GRAPHS: Dict[str, Dict[str, List[str]]] = {
    "math": {"planner": [], "step_1": ["planner"], "step_2": ["step_1"], "step_3": ["step_2"],
             "aggregator": ["step_3"], "verifier": ["aggregator"]},
    "hotpot": {"planner": [], "hop_1": ["planner"], "hop_2": ["hop_1"], "aggregator": ["hop_2"], "verifier": ["aggregator"]},
    "complex": {"planner": [], "researcher_1": ["planner"], "step_1_1": ["researcher_1"], "step_1_2": ["step_1_1"],
                "researcher_2": ["planner"], "step_2_1": ["researcher_2"], "step_2_2": ["step_2_1"],
                "aggregator": ["step_1_2", "step_2_2"], "verifier": ["aggregator"], "formatter": ["verifier"]},
    "code": {"planner": [], "coder": ["planner"], "tester": ["coder"], "fixer": ["coder", "tester"], "verifier": ["coder", "fixer"]},
}


def graph(setting: str) -> Dict[str, List[str]]:
    for k in ("hotpot", "complex", "code"):
        if setting.startswith(k):
            return GRAPHS[k]
    return GRAPHS["math"]                               # math*, math500*, x3_cross_family


def critical_path(g: Dict[str, List[str]], lat: Dict[str, np.ndarray]):
    """Longest path through the graph; lat: node -> seconds (scalar or array)."""
    end: Dict[str, np.ndarray] = {}
    for n, inputs in g.items():                         # GRAPHS are written in topological order
        start = np.max([end[i] for i in inputs], axis=0) if inputs else 0.0
        end[n] = start + lat[n]
    return np.max(list(end.values()), axis=0)


@dataclass
class Table:
    """One setting's replay table as arrays: rows are plans, columns are problems."""
    name: str
    agents: List[str]
    tiers: List[str]
    plans: List[str]
    genomes: np.ndarray                 # (P, n) tier index per agent
    tasks: List[str]
    correct: np.ndarray                 # (P, Q)
    cost: np.ndarray                    # (P, Q) USD
    latency: np.ndarray                 # (P, Q) s
    new_tasks: List[str] = field(default_factory=list)
    new_correct: Optional[np.ndarray] = None
    new_cost: Optional[np.ndarray] = None

    def __post_init__(self):
        self.index = {tuple(int(x) for x in g): i for i, g in enumerate(self.genomes)}
        self.acc, self.usd = self.correct.mean(1), self.cost.mean(1)
        if self.new_correct is not None:
            self.new_acc, self.new_usd = self.new_correct.mean(1), self.new_cost.mean(1)

    def row(self, genome) -> int:
        return self.index[tuple(int(x) for x in genome)]

    @property
    def P(self):
        return len(self.plans)

    @property
    def Q(self):
        return len(self.tasks)

    @property
    def n(self):
        return len(self.agents)

    @property
    def all_small(self):
        return self.row([0] * self.n)

    @property
    def all_large(self):
        """Every agent at the tier named 'large' (index 1), in the 3-tier settings too."""
        return self.row([1] * self.n)


def load(setting: str) -> Table:
    df = pd.read_parquet(TABLES / f"{setting}.parquet")
    meta = df.drop_duplicates("plan").set_index("plan")
    plans = [p for p in meta.index]
    g = np.array([[int(c) for c in meta.genome[p]] for p in plans], dtype=np.int8)

    def mat(split, col):
        d = df[df.split == split]
        if d.empty:
            return None, []
        m = d.pivot(index="plan", columns="task_id", values=col).loc[plans]
        return m.to_numpy(float), list(m.columns)
    c, tasks = mat("eval", "correct")
    nc, ntasks = mat("new", "correct")
    agents = list(graph(setting))
    return Table(setting, agents, ["small", "large"] + (["xl"] if setting in MULTI else []), plans, g, tasks,
                 c, mat("eval", "cost_usd")[0], mat("eval", "latency_s")[0], ntasks, nc, mat("new", "cost_usd")[0])


# --------------------------------------------------------------------------------------------- building
def _calls(d: Path) -> pd.DataFrame:
    f = d / "h3_calls.csv"
    return pd.read_csv(f if f.exists() else str(f) + ".gz",
                       usecols=["plan", "task_id", "node_id", "fidelity", "prompt_tokens", "completion_tokens", "latency_s"])


def _split(setting: str, d: Path, split: str, prices: dict) -> pd.DataFrame:
    g = graph(setting)
    pl = pd.read_csv(d / "h3_plans.csv").set_index("plan")
    tiers = ["small", "large", "xl"]
    genome = {p: "".join(str(tiers.index(pl.at[p, f"tier_{a}"])) for a in g) for p in pl.index}
    pp = pd.read_csv(d / "h3_per_problem.csv", dtype={"task_id": str})
    calls = _calls(d)
    calls["task_id"] = calls.task_id.astype(str)
    rate = prices["api_usd_per_million"]
    calls["usd"] = (calls.prompt_tokens * calls.fidelity.map(lambda t: rate[t]["input"])
                    + calls.completion_tokens * calls.fidelity.map(lambda t: rate[t]["output"])) / 1e6
    usd = calls.groupby(["plan", "task_id"]).usd.sum().rename("cost_usd")
    lat = calls.pivot_table(index=["plan", "task_id"], columns="node_id", values="latency_s", aggfunc="sum", fill_value=0.0)
    cp = pd.Series(critical_path(g, {n: lat[n].to_numpy() if n in lat else 0.0 for n in g}), index=lat.index, name="latency_s")
    out = pp.merge(usd, on=["plan", "task_id"], how="left", validate="1:1").merge(cp, on=["plan", "task_id"], how="left", validate="1:1")
    if out.isna().any().any():
        raise ValueError(f"{setting} {split}: missing calls\n{out[out.isna().any(axis=1)].head()}")
    out.insert(1, "genome", out.plan.map(genome))
    out.insert(3, "split", split)
    return out


def build_setting(setting: str, prices: dict) -> pd.DataFrame:
    ev, _, new = SETTINGS[setting]
    parts = [_split(setting, V2 / ev, "eval", prices)]
    if new:
        nw = _split(setting, V2 / new, "new", prices)
        if set(nw.plan) != set(parts[0].plan):          # "keeping only the plans present in those files"
            parts.append(nw[nw.plan.isin(parts[0].plan)])
        else:
            parts.append(nw)
    df = pd.concat(parts, ignore_index=True)
    return df.sort_values(["split", "plan", "task_id"], kind="stable").reset_index(drop=True)


def latency_rows() -> Dict[str, pd.DataFrame]:
    raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{LATSIM_TAG}:results/latsim/predictions.csv"],
                         check=True, capture_output=True, text=True).stdout
    pred = pd.read_csv(io.StringIO(raw))[["setting", "plan", "placement", "k", "pred_p95"]]
    meas = []
    for base in ("X1", "X1_vmB", "X1b", "X1b_vmB"):
        for f in sorted((V2 / base).glob("*/*/placement_summary.csv")):
            if "superseded" in str(f):
                continue
            d = pd.read_csv(f)
            d.insert(0, "setting", f.parent.parent.name)
            meas.append(d[["setting", "plan", "placement", "k", "p95_s"]])
    m = pd.concat(meas, ignore_index=True).groupby(["setting", "plan", "placement", "k"]).p95_s.agg(["mean", "size"]).reset_index()
    m = m.rename(columns={"mean": "measured_p95", "size": "n_repeats"})
    df = pred.merge(m, on=["setting", "plan", "placement", "k"], how="outer").rename(columns={"pred_p95": "latsim_frozen_p95"})
    df["n_repeats"] = df.n_repeats.fillna(0).astype(int)
    df["flag"] = np.where(df.measured_p95.notna(), "measured", "predicted")
    return {s: d.reset_index(drop=True) for s, d in df.groupby("setting")}


# Where each setting's isolated per-call latency comes from: (run directory, plans used or None = all, {role tier kept}).
# Separate-GPU runs at K=16, the load of the measured p95s they are scored on.
PROFILES = {
    "math_q15_7": [("P5/separate", None, "small large")],
    "hotpot_q15_7": [("P5/cal_qwen_hotpot_separate", None, "small large")],
    "hotpot_iso_q15_7": [("X1/hotpot_iso_q15_7/separate", ["all_small", "all_large"], "small large")],
    "math_q3_14": [("P5/cal_qwen3_14_math_separate", None, "small large")],
    "math_granite": [("P5/cal_granite_math_separate", None, "small large")],
    "math_phi": [("P5/cal_phi_math_separate", None, "small large")],
    "math_tiers": [("P5/separate", None, "small large"), ("P5/cal_qwen3_14_math_separate", None, "large>xl")],
    # No separate-GPU run has the complex workflow's roles: one pooled row per model (role __llm__), as in Atlas's lookup().
    "complex_q15_7": [("P5/separate", None, "small large pooled")],
}


def profile_rows() -> pd.DataFrame:
    out = []
    for setting, sources in PROFILES.items():
        for src, plans, keep in sources:
            d = pd.concat([pd.read_csv(f) for f in sorted((V2 / src).glob("calls_*.csv"))], ignore_index=True)
            if plans:
                d = d[d.plan.isin(plans)]
            ren = dict(x.split(">") for x in keep.split() if ">" in x)
            tiers = list(ren) if ren else [x for x in keep.split() if x != "pooled"]
            d = d[d.fidelity.isin(tiers)]
            groups = [(("__llm__", t, m), x) for (t, m), x in d.groupby(["fidelity", "model"])]
            if "pooled" not in keep:
                groups += [(k, x) for k, x in d.groupby(["node_id", "fidelity", "model"])]
            for (role, t, model), x in groups:
                v = x.latency_s
                out.append({"setting": setting, "role": role, "tier": ren.get(t, t), "model": model, "k": 16, "mean_s": v.mean(),
                            "p95_s": v.quantile(.95), "p99_s": v.quantile(.99), "n_calls": len(v), "source": src})
    return pd.DataFrame(out)


def cost_check(setting: str, df: pd.DataFrame) -> dict:
    p6 = pd.read_csv(V2 / SETTINGS[setting][1]).set_index("plan").api_usd
    mine = df[df.split == "eval"].groupby("plan").cost_usd.mean()
    assert set(p6.index) == set(mine.index), f"{setting}: P6 plan set differs"
    rel = (mine / p6.loc[mine.index] - 1).abs()
    return {"setting": setting, "plans": len(rel), "max_abs_rel_diff": rel.max(), "mean_abs_rel_diff": rel.mean(),
            "within_1pct": bool(rel.max() <= 0.01)}


def prices() -> dict:
    from agentqo.metrics.cost_model import load_prices
    return load_prices(ROOT / "configs" / "v2_prices.yaml")


def main() -> None:
    prices_ = prices()
    TABLES.mkdir(parents=True, exist_ok=True)
    checks = []
    for s in SETTINGS:
        df = build_setting(s, prices_)
        df.to_parquet(TABLES / f"{s}.parquet", index=False)
        checks.append(cost_check(s, df))
        print(checks[-1], len(df), flush=True)
    for s, d in latency_rows().items():
        d.to_parquet(TABLES / f"{s}_latency.parquet", index=False)
    profile_rows().to_parquet(TABLES / "isolated_profiles.parquet", index=False)
    pd.DataFrame(checks).to_csv(TABLES / "cost_check.csv", index=False)
    for s in SETTINGS:                     # the baselines' input format (not committed: rebuilt from the tables)
        export_matrices(load(s), ROOT / "third_party" / ".work" / "matrices" / s, prices_)


def arm_names(t: Table) -> List[str]:
    """'planner=small + hop_1=large + ...': agentopt's two-role naming, extended to n roles."""
    return [" + ".join(f"{a}={t.tiers[k]}" for a, k in zip(t.agents, g)) for g in t.genomes]


def agent_costs(t: Table, prices: dict) -> np.ndarray:
    """(P, Q, n) USD per plan, eval problem and agent, priced like _split; sums to t.cost."""
    calls = _calls(V2 / SETTINGS[t.name][0])
    calls["task_id"] = calls.task_id.astype(str)
    rate = prices["api_usd_per_million"]
    calls["usd"] = (calls.prompt_tokens * calls.fidelity.map(lambda k: rate[k]["input"])
                    + calls.completion_tokens * calls.fidelity.map(lambda k: rate[k]["output"])) / 1e6
    g = calls.groupby(["plan", "task_id", "node_id"]).usd.sum()
    full = pd.MultiIndex.from_product([t.plans, t.tasks, t.agents])
    out = g.reindex(full, fill_value=0.0).to_numpy().reshape(t.P, t.Q, t.n)
    assert np.allclose(out.sum(2), t.cost, rtol=1e-9, atol=1e-12), t.name
    return out


def export_matrices(t: Table, out: Path, prices: Optional[dict] = None) -> Path:
    """The table in the SCOPE / agentopt complete-matrix format: rows = plans, columns = question_<i> (i = eval problem
    index). Floats are written with Python's round-trip repr, so a reader gets the table's values exactly."""
    import json
    out.mkdir(parents=True, exist_ok=True)
    idx = pd.Index(arm_names(t), name="model_name")
    cols = [f"question_{i}" for i in range(t.Q)]
    for name, m in (("accuracy_matrix.csv", t.correct), ("cost_matrix_usd.csv", t.cost),
                    ("latency_matrix_seconds.csv", t.latency)):
        pd.DataFrame(m, index=idx, columns=cols).to_csv(out / name)
    if prices is not None:                              # per-agent USD, for optimizers that price agents separately
        np.save(out / "agent_cost_usd.npy", agent_costs(t, prices))
    (out / "metadata.json").write_text(json.dumps({
        "setting": t.name, "plans": dict(zip(idx, t.plans)), "tasks": t.tasks, "agents": t.agents, "tiers": t.tiers, "orientation": "rows=plans; columns=eval problems",
        "latency_definition": "critical path of recorded per-call latency (batch quality runs), seconds"}, indent=1))
    return out


if __name__ == "__main__":
    main()

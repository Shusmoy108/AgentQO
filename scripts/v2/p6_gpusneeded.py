#!/usr/bin/env python3
"""Fairness log 183: the P6 cost and pareto steps of the 10 settings with gpus="needed" (suffix _gpusneeded), after a
reserved-mode reproduction check (suffix _gpusreserved_check) that must reproduce the existing outputs; then A2, H3a, H4a
old vs new. Each step reruns with its saved run_config.v2.json; only the costs file (and --gpus) change.

    third_party/.venvs/main/bin/python scripts/v2/p6_gpusneeded.py
"""
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P6, OUT = ROOT / "results/v2/P6", ROOT / "results/v2/review"
STEPS = ("pareto", "pareto_estimated")
KEYS = ("a2_hv_strictly_higher", "a2_max_limit_gap", "h3a_best_differs", "h4a_any_budget_differs")
settings = sorted(d.name for d in P6.iterdir() if (d / "pareto/run_config.v2.json").exists())
assert len(settings) == 10, settings


WORK = ROOT / "third_party/.work/p6_inputs"


def materialize(path: str) -> str:
    """Fairness log 184: an input stored only as .gz is decompressed into WORK, checked against its phase MANIFEST."""
    if not path or (ROOT / path).exists() or not (ROOT / (path + ".gz")).exists():
        return path
    dst = WORK / path
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(ROOT / (path + ".gz"), "rb") as f, open(dst, "wb") as g:
            shutil.copyfileobj(f, g)
    phase = Path(*Path(path).parts[:3])                     # results/v2/<phase>
    rel = str(Path(path).relative_to(phase))
    want = [ln.split()[0] for ln in (ROOT / phase / "MANIFEST.txt").read_text().splitlines() if ln.split()[1:] == [rel]]
    got = hashlib.sha256(dst.read_bytes()).hexdigest()
    if want != [got]:
        sys.exit(f"STOP: {dst} sha256 {got} does not match the MANIFEST entry {want}")
    print(f"input {path}: decompressed from .gz, sha256 matches the MANIFEST", flush=True)
    return str(dst.relative_to(ROOT))


def run(script: str, cfg: dict, out: Path, extra=()) -> None:
    assert not out.exists(), f"STOP: {out} exists (never overwritten)"
    args = [sys.executable, f"scripts/v2/{script}"]
    for k, v in cfg.items():
        v = ",".join(materialize(x) for x in str(v).split(",")) if isinstance(v, str) else v
        args += [f"--{k.replace('_', '-')}", str(v)]
    r = subprocess.run(args + ["--output-dir", str(out.relative_to(ROOT)), *extra], cwd=ROOT, capture_output=True, text=True)
    if r.returncode or not out.exists():
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(f"STOP: {script} failed for {out}")


def outputs(d: Path) -> dict:
    return {f.name: f.read_bytes() for f in sorted(d.iterdir()) if f.is_file() and f.name not in ("run_config.v2.json", "DONE")}


def steps(suffix: str, gpus: str) -> None:
    for s in settings:
        cfg = json.loads((P6 / s / "cost/run_config.v2.json").read_text())
        run("cost_report.py", cfg, P6 / s / f"cost{suffix}", ("--gpus", gpus))
        for st in STEPS:
            cfg = json.loads((P6 / s / st / "run_config.v2.json").read_text())
            assert cfg["costs"] == f"results/v2/P6/{s}/cost/plan_costs.csv", (s, st, cfg["costs"])
            cfg["costs"] = f"results/v2/P6/{s}/cost{suffix}/plan_costs.csv"
            run("pareto.py", cfg, P6 / s / f"{st}{suffix}")
        print(f"{s}: {gpus} done", flush=True)


# 1. reproduction check: reserved mode must give the existing files byte for byte (DONE markers and configs aside)
if "--verify-existing" not in sys.argv:                 # fairness log 185: re-verify the finished reserved run
    steps("_gpusreserved_check", "reserved")
bad = []
for s in settings:
    for st in ("cost",) + STEPS:
        a, b = outputs(P6 / s / st), outputs(P6 / s / f"{st}_gpusreserved_check")
        bad += [f"{s}/{st}: {n}" for n in sorted(set(a) | set(b)) if a.get(n) != b.get(n)]
n_files = sum(len(outputs(P6 / s / st)) for s in settings for st in ("cost",) + STEPS)
print(f"reproduction check: {f'OK, all {n_files} output files identical' if not bad else 'DIFFERS: ' + '; '.join(bad)}", flush=True)
if bad:
    sys.exit("STOP: reserved mode does not reproduce the existing P6 outputs; needed mode not run")

# 2. needed mode
steps("_gpusneeded", "needed")
rows = []
for s in settings:
    for st in STEPS:
        old = json.loads((P6 / s / st / "pareto_summary.json").read_text())
        new = json.loads((P6 / s / f"{st}_gpusneeded" / "pareto_summary.json").read_text())
        bo = pd.read_csv(P6 / s / st / "budget_best.csv")
        bn = pd.read_csv(P6 / s / f"{st}_gpusneeded" / "budget_best.csv")
        co = pd.read_csv(P6 / s / st / "constrained_best.csv")
        cn = pd.read_csv(P6 / s / f"{st}_gpusneeded" / "constrained_best.csv")
        rows.append({"setting": s, "step": st, **{f"{k}_old": old[k] for k in KEYS}, **{f"{k}_new": new[k] for k in KEYS},
                     "h4a_gpu_plans_old": ";".join(bo.gpu_usd_plan), "h4a_gpu_plans_new": ";".join(bn.gpu_usd_plan),
                     "h4a_api_plans": ";".join(bn.api_usd_plan),
                     "h3a_plans_old": ";".join(co.plan.astype(str)), "h3a_plans_new": ";".join(cn.plan.astype(str))})
r = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
r.to_csv(OUT / "p6_gpusneeded.csv", index=False)
pd.set_option("display.width", 250)
for st in STEPS:
    g = r[r.step == st]
    print(f"\n== {st}")
    print(g[["setting"] + [f"{k}_{v}" for k in KEYS for v in ("old", "new")]].to_string(index=False,
          float_format=lambda v: f"{v:.3f}"))
    for k in ("a2_hv_strictly_higher", "h3a_best_differs", "h4a_any_budget_differs"):
        print(f"{st} {k}: old {int(g[f'{k}_old'].sum())} of {len(g)}, new {int(g[f'{k}_new'].sum())} of {len(g)}")
    print(f"{st} a2_max_limit_gap: old max {g.a2_max_limit_gap_old.max():.3f}, new max {g.a2_max_limit_gap_new.max():.3f}")

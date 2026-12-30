"""Shared helpers of the prereg-liu-v1 analyses. Every script calls require_tag() before it reads a real table."""
from __future__ import annotations

import ast
import os
import platform
import signal
import socket
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
TAG = "prereg-liu-v1"
OUT = ROOT / "results/v2/liu"
V2 = ROOT / "results/v2"
NB = 10_000
X1_GLOB = "results/v2/X1/*/*/placement_summary.csv,results/v2/X1_vm*/*/*/placement_summary.csv"
X1B_GLOB = "results/v2/X1b*/*/*/placement_summary.csv"
P5_SET = {"separate": "math_q15_7", "shared": "math_q15_7", "cal_qwen_hotpot": "hotpot_q15_7", "cal_qwen3_14_math": "math_q3_14",
          "cal_granite_math": "math_granite", "cal_granite_hotpot": "hotpot_granite", "cal_phi_math": "math_phi"}


def git(*a) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def require_tag(tag: str = TAG) -> str:
    c = git("rev-parse", "-q", "--verify", f"{tag}^{{commit}}").stdout.strip()
    if not c or git("merge-base", "--is-ancestor", c, "HEAD").returncode != 0:
        sys.exit(f"REFUSED: tag {tag} is missing or HEAD does not contain it")
    return c


def head() -> str:
    cpu = next((x.split(":", 1)[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")), "") \
        if Path("/proc/cpuinfo").exists() else platform.processor()
    return f"host={socket.gethostname()} cpu={cpu} commit={git('rev-parse', 'HEAD').stdout.strip()} tag={TAG}@{require_tag()}"


def write(df: pd.DataFrame, exp: str, name: str) -> Path:
    """CSV (.gz when the name says so) with the host/CPU/commit line first; read back with comment='#'."""
    p = OUT / exp / name
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name("tmp_" + p.name)
    df = df.copy()
    text = f"# {head()}\n" + df.to_csv(index=False)
    if name.endswith(".gz"):
        import gzip
        with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
            f.write(text.encode())
    else:
        tmp.write_text(text)
    tmp.rename(p)
    return p


def read(exp: str, name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / exp / name, comment="#", keep_default_na=True)


def md_table(df: pd.DataFrame, source: str, fmt: str = "{:.3f}") -> List[str]:
    f = lambda v: fmt.format(v) if isinstance(v, (float, np.floating)) and v == v else ("" if isinstance(v, float) else str(v))  # noqa: E731
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    out += ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return out + ["", f"Source: `{source}`", ""]


def summary(exp: str, title: str, lines: Sequence[str]) -> None:
    p = OUT / exp / "SUMMARY.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join([f"# {title}", "", head(), "", *lines]) + "\n")
    print("\n".join(lines))


# ------------------------------------------------------------------------------------------------ jobs
def _capped(a):
    fn, job, cap = a

    def stop(*_):
        raise TimeoutError(f"CPU cap {cap} s: {job}")
    signal.signal(signal.SIGPROF, stop)
    signal.setitimer(signal.ITIMER_PROF, cap)
    t0 = time.process_time()
    try:
        r = fn(*job)
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
    return r, time.process_time() - t0


def run_jobs(fn, jobs: Sequence[tuple], procs: int = 44, cap: int = 3600) -> List[tuple]:
    """[(result, CPU seconds)] in job order. One process per job, single-threaded, one CPU-hour cap; any failure stops."""
    assert os.environ.get("OMP_NUM_THREADS") == "1", "source scripts/baselines/node_env.sh first (thread variables = 1)"
    with ProcessPoolExecutor(min(procs, len(jobs))) as ex:
        return list(ex.map(_capped, [(fn, j, cap) for j in jobs]))


# ------------------------------------------------------------------------------------------------ frozen code by name
def frozen_defs(path: str, names: Sequence[str], env: Dict) -> Dict:
    """Execute only the named top-level functions and assignments of a script that cannot be imported (it runs its whole
    analysis on import), in the namespace `env`. The source is read from the file, not copied here."""
    src = (ROOT / path).read_text()
    left, body = set(names), []
    for n in ast.parse(src).body:
        got = {n.name} if isinstance(n, ast.FunctionDef) else \
            {x.id for t in n.targets for x in ast.walk(t) if isinstance(x, ast.Name)} if isinstance(n, ast.Assign) else set()
        if got & left:
            body.append(n)
            left -= got
    assert not left, f"{path}: not found {left}"
    exec(compile(ast.Module(body, []), path, "exec"), env)
    return env


# ------------------------------------------------------------------------------------------------ data
def p5_pairs() -> set:
    """(setting, plan, placement) timed in P5 at K = 16."""
    out = set()
    for f in sorted((V2 / "P5").glob("*/placement_summary.csv")):
        s = next((P5_SET[q] for q in sorted(P5_SET, key=len, reverse=True) if f.parent.name.startswith(q)), None)
        if s:
            x = pd.read_csv(f)
            out |= {(s, a, b) for a, b, k in zip(x.plan, x.placement, x.k) if k == 16}
    return out


def measured_pairs() -> pd.DataFrame:
    """The 938 X1 pairs (K = 16) and the 402 X1b pairs (K = 4, 8, 32), measured p95 = mean over repeats; `primary` = the K = 16
    pairs not timed in P5."""
    from agentqo.latsim.evaluate import load_measured
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        d = pd.DataFrame([{**r, "test": n} for n, g, ex in (("X1", X1_GLOB, ()), ("X1b", X1B_GLOB, (1,)))
                          for r in load_measured(g, ex)])
    finally:
        os.chdir(cwd)
    p5 = p5_pairs()
    d["primary"] = [(t == "X1") and (s, p, pl) not in p5 for t, s, p, pl in zip(d.test, d.setting, d.plan, d.placement)]
    assert (d.test == "X1").sum() == 938 and (d.test == "X1b").sum() == 402 and d.primary.sum() == 908, \
        (d.test.value_counts().to_dict(), d.primary.sum())
    return d


def boot_mean(x: np.ndarray, seed: int = 0, n: int = NB) -> np.ndarray:
    """n bootstrap means of x."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    return np.concatenate([x[rng.integers(0, len(x), (min(500, n - b), len(x)))].mean(1) for b in range(0, n, 500)])

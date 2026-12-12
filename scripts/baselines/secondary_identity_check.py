"""Identity test of the cc_gittins_3d SECONDARY trace wrapper (fairness log 85), before any real run.

    third_party/.venvs/main/bin/python scripts/baselines/secondary_identity_check.py
For 3 small settings x 2 seeds, cc_gittins_3d runs twice through the adapter, exactly as run_baselines.py starts a job
(same environment, working directory and arguments): A without the wrapper, B with it (AGENTQO_SECONDARY_TRACE set).
Pass = A and B are byte-identical (recommendations, numbers, evaluation counts) for every pair, A also equals the batch's
own result file where one exists, and every trace row equals the row of the same budget in A. Writes only
results/v2/B/secondary_identity_check.md and files in a temporary folder.
"""
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK, PARTS = ROOT / "third_party/.work", ROOT / "third_party/.work/raw_parts"
PY = ROOT / "third_party/.venvs/agentopt/bin/python"
SETTINGS, SEEDS = ["code_c15_7", "hotpot_q15_7", "math500_q15_7"], [0, 1]
env = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
           VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", PYTHONHASHSEED="0")
env.pop("AGENTQO_SECONDARY_TRACE", None)
tmp = Path(tempfile.mkdtemp(prefix="secondary_identity_"))
lines, ok = ["| setting | seed | A == B (bytes) | A == batch file | trace rows | trace rows == A rows |", "|---|---|---|---|---|---|"], True
for s in SETTINGS:
    for seed in SEEDS:
        a, b, t = tmp / f"{s}_{seed}_A.csv", tmp / f"{s}_{seed}_B.csv", tmp / f"{s}_{seed}_trace.csv"
        cmd = [str(PY), "-m", "agentqo.baselines.adapters.agentopt", str(WORK / "matrices" / s), "cc_gittins_3d", str(seed)]
        subprocess.run(cmd + ["--out", str(a)], cwd=WORK, env=env, check=True, capture_output=True)
        subprocess.run(cmd + ["--out", str(b)], cwd=WORK, env=dict(env, AGENTQO_SECONDARY_TRACE=str(t)), check=True,
                       capture_output=True)
        same = a.read_bytes() == b.read_bytes()
        batch = PARTS / "agentopt" / "cc_gittins_3d" / s / f"s{seed}.csv"
        vs_batch = (a.read_bytes() == batch.read_bytes()) if batch.exists() else None
        rows_a = {r["budget"]: r for r in csv.DictReader(a.open())}
        rows_t = list(csv.DictReader(t.open()))
        trace_ok = all(rows_a.get(r["budget"]) == r for r in rows_t)
        ok &= same and trace_ok and vs_batch is not False
        lines.append(f"| {s} | {seed} | {same} | {'no batch file' if vs_batch is None else vs_batch} | {len(rows_t)} "
                     f"({', '.join(r['budget'] for r in rows_t) or 'none'}) | {trace_ok} |")
        print(lines[-1], flush=True)
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
out = ROOT / "results/v2/B/secondary_identity_check.md"
out.write_text("# cc_gittins_3d SECONDARY trace wrapper: identity test (fairness log 85)\n\n"
               f"Code: HEAD {head} plus the working-tree adapter; outputs in {tmp}.\n\n" + "\n".join(lines) +
               f"\n\nRESULT: {'PASS' if ok else 'FAIL'}\n")
print("RESULT", "PASS" if ok else "FAIL")

"""Split each replay table into <setting>_eval.parquet (selection reads only this) and <setting>_new.parquet (scoring only).

    third_party/.venvs/main/bin/python scripts/split_confirmation/derive_tables.py

Checks: the two parts are exactly the source rows (same values, same order) and their row counts are P x Q_eval and
P x Q_new. Writes results/split_confirmation/tables/MANIFEST.csv: setting, file, rows, plans, problems, sha256 (source too).
"""
import csv
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from agentqo.baselines.tables import NEW, TABLES  # noqa: E402

OUT = ROOT / "results" / "split_confirmation" / "tables"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in NEW:
        src = TABLES / f"{s}.parquet"
        d = pd.read_parquet(src)
        parts = {k: d[d.split == k].reset_index(drop=True) for k in ("eval", "new")}
        assert len(parts["eval"]) + len(parts["new"]) == len(d), s
        assert pd.concat(parts.values(), ignore_index=True).equals(d.reset_index(drop=True)), s   # source is sorted by split
        rows.append([s, src.relative_to(ROOT), len(d), d.plan.nunique(), d.task_id.nunique(), sha(src)])
        for k, x in parts.items():
            P, Q = x.plan.nunique(), x.task_id.nunique()
            assert len(x) == P * Q and not set(x.task_id) & set(parts["new" if k == "eval" else "eval"].task_id), (s, k)
            f = OUT / f"{s}_{k}.parquet"
            x.to_parquet(f, index=False)
            assert pd.read_parquet(f).equals(x), (s, k)
            rows.append([s, f.relative_to(ROOT), len(x), P, Q, sha(f)])
    with (OUT / "MANIFEST.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["setting", "file", "rows", "plans", "problems", "sha256"])
        w.writerows(rows)
    for r in rows:
        print(*r[:5])


if __name__ == "__main__":
    main()

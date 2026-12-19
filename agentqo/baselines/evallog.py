"""Logging-only record of the (plan, problem) evaluations a method requests (DEP2, fairness log 200).

Active only when the environment variable AGENTQO_EVAL_LOG names a file; otherwise every function here does nothing and
no caller changes what it computes. Rows: run (seed and, where a method runs once per budget, the budget), seq (order
within the job), plan (plan name), col (problem = column of accuracy_matrix.csv), site (where the value was read: for
the agentopt tables the source file and line of the read, else the adapter's own oracle).
"""
from __future__ import annotations

import csv
import os
import sys

ENV = "AGENTQO_EVAL_LOG"
_rows: list | None = [] if os.environ.get(ENV) else None
LABEL = [""]                            # current run label, for callers that do not pass one (AgentQO's Evaluator)


def enabled() -> bool:
    return _rows is not None


def add(run, plan, col, site) -> None:
    if _rows is not None:
        _rows.append((run, len(_rows), plan, int(col), site))


def write() -> None:
    if _rows is not None:
        with open(os.environ[ENV], "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["run", "seq", "plan", "col", "site"])
            w.writerows(_rows)


class _Row(dict):
    """One model's {question: sample}; records every subscript read with the caller's file and line, returns the same value."""
    __slots__ = ("_run", "_plan", "_col")

    def __getitem__(self, q):
        v = dict.__getitem__(self, q)
        f = sys._getframe(1)
        add(self._run[0], self._plan, self._col[q], f"{os.path.basename(f.f_code.co_filename)}:{f.f_lineno}")
        return v


def recording_table(table, questions, plan_of, run):
    """The same lookup table ({model: {question: sample}}) as a dict whose rows record reads. run is a one-item list
    holding the current run label (the adapter updates it)."""
    col = {q: i for i, q in enumerate(questions)}
    out = {}
    for m in table:                     # the table's own keys and order
        r = _Row(table[m])
        r._run, r._plan, r._col = run, plan_of(m), col
        out[m] = r
    return out

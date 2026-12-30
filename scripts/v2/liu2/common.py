"""Round 2 (prereg-liu2-v1): round 1's helpers with this round's tag and output folder. `read1` reads round 1's outputs."""
from __future__ import annotations

import pandas as pd

import scripts.v2.liu.common as C
from agentqo.baselines.agentqo_latency import patched
from scripts.v2.liu.common import ROOT, V2, boot_mean, md_table, run_jobs  # noqa: F401
from scripts.v2.liu.common import read as read1  # noqa: F401

TAG, OUT = "prereg-liu2-v1", ROOT / "results/v2/liu2"
_check = C.require_tag


def require_tag() -> str:
    return _check(TAG)


def _here(fn, *a):
    with patched(C, TAG=TAG, OUT=OUT, require_tag=require_tag):
        return fn(*a)


def write(df: pd.DataFrame, exp: str, name: str):
    return _here(C.write, df, exp, name)


def read(exp: str, name: str) -> pd.DataFrame:
    return _here(C.read, exp, name)


def summary(exp: str, title: str, lines) -> None:
    _here(C.summary, exp, title, lines)

"""Step 2 dry run (prereg-split-v1): both arms on ONE setting and seed, selection only. New-problem scoring is off: this
script imports only agentqo.split_confirm, which never opens new-problem data.

    nice -n 10 third_party/.venvs/main/bin/python scripts/split_confirmation/dry_run.py math_q15_7 0 0.1
Writes results/split_confirmation/dry_run/<setting>_s<seed>_b<level>.{json,md}.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import agentqo.split_confirm as SC  # noqa: E402

s, seed, f = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
t = SC.load_eval(s)
assert "agentqo.split_confirm_score" not in sys.modules
full, sp = SC.aq_full(t, f, seed), SC.aq_split(t, f, seed)
P = lambda r: t.plans[r]  # noqa: E731
pt = lambda x: f"{100 * x:+.2f}"  # noqa: E731
E = int(f * t.P * t.Q)
L = [f"# Dry run: {s}, seed {seed}, budget {f:.0%} = {E} cells (selection only; new-problem scoring off)\n",
     f"Reference all-large: `{P(full['ref'])}`. tau = {100 * SC.TAU:.2f} points. Differences are paired, plan minus all-large, in points.\n",
     "## AQ-full (control)\n",
     f"x = {full['x']}, m = {full['m']}: frozen AgentQO at {E - full['x']} cells, all-large on the first {full['m']} problems; "
     f"cells used {full['cells_A']} of {E}.\n",
     "| front plan | n | measured acc | measured cost (USD) | diff vs all-large | passes |", "|---|---|---|---|---|---|"]
for r in SC.cheapest_first(t, full["seen"], full["front"]):
    a, c, n = SC.measured(t, full["seen"], r)
    L.append(f"| `{P(r)}` | {n} | {a:.3f} | {c:.6f} | {pt(SC.paired(t, full['seen'], r, full['ref']).mean())} | {r in full['passing']} |")
L += [f"\n**AQ-full pick:** `{P(full['pick'])}`\n", "## AQ-split (treatment)\n",
      f"Split: |A| = {sp['nA']}, |B| = {sp['nB']} (disjoint; seeded). Phase A: x = {sp['x']}, m = {sp['m']}, frozen AgentQO at "
      f"{int(SC.SHARE_A * E) - sp['x']} cells; cells used {sp['cells_A']} of {int(SC.SHARE_A * E)}.\n",
      "| phase-A front plan | n | measured acc | measured cost (USD) | diff vs all-large | in S |", "|---|---|---|---|---|---|"]
for r in sorted(sp["phase_A"], key=lambda x: (x["cost"], x["plan"])):
    L.append(f"| `{P(r['plan'])}` | {r['n']} | {r['acc']:.3f} | {r['cost']:.6f} | {pt(r['diff'])} | {r['in_S']} |")
L += [f"\nShortlist S ({len(sp['S'])}, cheapest first): " + ", ".join(f"`{P(r)}`" for r in sp["S"]),
      f"\nR = min(ceil({sp['nB']}/25), floor(0.4 x {E} / (25 x {len(sp['S']) + 1}))) = {sp['R']}, fixed before reading B.\n",
      "### Race on B\n"]
for rd in sp["rounds"]:
    L.append(f"Round {rd['round']} ({rd['problems']} B problems):\n\n| plan | mean diff | 95% low | 95% high | dropped |\n|---|---|---|---|---|")
    for x in rd["plans"]:
        L.append(f"| `{P(x['plan'])}` | {pt(x['mean'])} | {pt(x['lo'])} | {pt(x['hi'])} | {x['dropped']} |")
    L.append(f"\nalive: {', '.join(f'`{P(r)}`' for r in rd['alive'])}; early stop: {rd['early_stop']}\n")
L += [f"Stop: {sp['stop']}. Cells: phase A {sp['cells_A']} (cap {int(SC.SHARE_A * E)}), phase B {sp['cells_B']} "
      f"(cap {int(SC.SHARE_B * E)}), total {sp['cells_A'] + sp['cells_B']} of {E}.\n",
      f"**AQ-split pick:** `{P(sp['pick'])}`\n"]
out = ROOT / "results" / "split_confirmation" / "dry_run"
out.mkdir(parents=True, exist_ok=True)
stem = out / f"{s}_s{seed}_b{round(100 * f)}"
Path(f"{stem}.md").write_text("\n".join(L) + "\n")
clean = lambda d: {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in d.items() if k not in ("seen", "seen_A")}  # noqa: E731
Path(f"{stem}.json").write_text(json.dumps({"full": clean(full), "split": clean(sp), "plans": t.plans}, indent=1, default=int))
print("\n".join(L))

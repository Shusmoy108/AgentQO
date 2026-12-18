"""Provenance reruns (fairness log 155-156): every analysis behind the paper rerun on the node, in a git worktree at its
commit (unedited), with the same command; then the committed outputs in that worktree are compared with the rerun.

    python scripts/baselines/prov.py plan            # writes results/v2/B/provenance/commands.md (commit before running)
    python scripts/baselines/prov.py run GROUP ...    # node: worktree, upstream node outputs, commands, comparison
    python scripts/baselines/prov.py summary          # node: results/v2/B/provenance/compare.md from every group

Upstream: before a group runs, each file a listed upstream group's rerun produced or changed is copied into this group's
worktree when the two commits hold the same committed bytes for it, so every analysis reads node outputs only.
Comparison per tracked output the rerun changed: within 1e-9 (same text apart from numbers that differ by <= 1e-9) or
differs; an output the rerun left byte-identical does not appear in `git status` and counts as identical.
"""
import csv
import gzip
import json
import os
import re
import resource
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WT = ROOT / "third_party/.work/prov"
OUT = ROOT / "results/v2/B/provenance"
PY = str(ROOT / "third_party/.venvs/main/bin/python")
TOL = 1e-9
OWN = {"p6": ("results/v2/P6/",)}   # output trees whose DONE markers would make a step skip itself
EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"   # sha256 of an empty file
X1 = "results/v2/X1/*/*/placement_summary.csv,results/v2/X1_vm*/*/*/placement_summary.csv"
X1B = "results/v2/X1b*/*/*/placement_summary.csv"
K1 = "results/v2/X1b/math_q15_7/*_k1/run_*.csv"
H = "results/v2/P5/h4grid"

# group: (commit, upstream groups, commands run in the worktree root; {py} = the node's main venv python)
P6X = [("X2_hotpot_iso_q15_7", "results/v2/X2/hotpot_iso_q15_7/plans/h3_calls.csv"), ("X2_hotpot_q15_7", "results/v2/X2/hotpot_q15_7/plans/h3_calls.csv"), ("X2_math_granite", "results/v2/X2_vmB/math_granite/plans/h3_calls.csv"), ("X2_math_phi", "results/v2/X2_vmB/math_phi/plans/h3_calls.csv"), ("X2_math_q15_7", "results/v2/X2/math_q15_7/plans/h3_calls.csv"), ("X3_math_xfamily", "results/v2/X3_vmB/plans_2/h3_calls.csv"), ("X4_hotpot_q15_7", "results/v2/X4/hotpot_q15_7/plans/h3_calls.csv"), ("X4_math_q15_7", "results/v2/X4/math_q15_7/plans/h3_calls.csv"), ("X5_math500_q15_7", "results/v2/X5/math500_q15_7/plans/h3_calls.csv"), ("X6_hotpot_q7_32", "results/v2/X6/hotpot_q7_32/plans/h3_calls.csv"), ("X6_math500_q7_32", "results/v2/X6/math500_q7_32/plans/h3_calls.csv"), ("X6_math_q7_32", "results/v2/X6/math_q7_32/plans/h3_calls.csv"), ("X7_code_c15_7", "results/v2/X7_vmB/code_c15_7/plans/h3_calls.csv"), ("X8_complex_q15_7", "results/v2/X8/complex_q15_7/plans/h3_calls.csv")]   # P6_X run_config.v2.json
EXN = "results/search/exploratory/scalability_interaction_nextbest_SIMULATED.csv"
G = {
    "latsim_frozen": ("04c5bbde1", [], [
        "{py} -m agentqo.latsim.fit --results results/v2 --out results/latsim/params.json",
        "{py} -m agentqo.latsim.predict --params results/latsim/params.json --out results/latsim/predictions.csv"]),
    "latsim_rev1": ("2009dcd16", [], [
        "{py} -m agentqo.latsim.fit --results results/v2 --out results/latsim/rev1/params.json",
        "{py} -m agentqo.latsim.predict --params results/latsim/rev1/params.json --out results/latsim/rev1/predictions.csv "
        "--p5-out results/latsim/rev1/p5_insample.csv"]),   # REPORT.md's commands (fairness log 165)
    "latsim_rev2": ("b3d0bdd6", ["latsim_rev1"], [
        "{py} -m agentqo.latsim.rev2 --out results/latsim/rev2/params.json"]),   # its predictions: e109153c6 (latsim_report)
    "latsim_h3cfair": ("30f7cf66c", ["latsim_frozen"], [
        "{py} -m agentqo.latsim.h3cfair --out results/latsim/h3cfair/predictions.csv"]),
    "latsim_matched": ("e29300fe5", ["latsim_frozen", "latsim_rev1"], [
        f"{{py}} -m agentqo.latsim.matched --tag latsim-frozen-20261117T133315Z --params results/latsim/params.json "
        f"--label frozen_matched_k1 --runs '{K1}'",
        f"{{py}} -m agentqo.latsim.matched --tag latsim-rev1-20261117T134155Z --params results/latsim/rev1/params.json "
        f"--label rev1_matched_k1 --runs '{K1}'"] + [
        f"{{py}} -m agentqo.latsim.evaluate --name X1b_k1_{v}_matched --out results/latsim/matched "
        f"--measured 'results/v2/X1b/*/*_k1/placement_summary.csv' --predictions results/latsim/matched/{v}_matched_k1.csv"
        for v in ("frozen", "rev1")]),
    "latsim_report": ("e109153c6", ["latsim_frozen", "latsim_rev1", "latsim_rev2", "latsim_h3cfair", "latsim_matched"], [
        "{py} -m agentqo.latsim.predict --params results/latsim/rev2/params.json --out results/latsim/rev2/predictions.csv "
        "--p5-out results/latsim/rev2/p5_insample.csv",
        "{py} -m agentqo.latsim.report",
        f"{{py}} -m agentqo.latsim.compare --name X1 --measured '{X1}'",
        f"{{py}} -m agentqo.latsim.compare --name X1b --measured '{X1B}' --exclude-k 1"]),
    "h4grid_fits": ("5bfd9fe02", [], [
        f"{{py}} scripts/h4_fit.py fit --grid {H}/{p}/grid --out {H}/{p}/fit > {H}/{p}/fit/fit_stdout.txt && "
        f"{{py}} scripts/h4_fit.py fit-mps --grid {H}/{p}/grid --p2 {H}/{p}/p2 --out {H}/{p}/fit/mps_fit.json "
        f"> {H}/{p}/fit/fit_mps_stdout.txt" for p in ("q15_7", "q3_14", "g2_8")]),
    "x1c_phi_fit": ("c444e4f38", [], [
        "{py} scripts/h4_fit.py fit --grid results/v2/X1c/phi/grid --out results/v2/X1c/phi/fit > results/v2/X1c/phi/fit/fit_stdout.txt && "
        "{py} scripts/h4_fit.py fit-mps --grid results/v2/X1c/phi/grid --p2 results/v2/X1c/phi/p2 "
        "--out results/v2/X1c/phi/fit/mps_fit.json > results/v2/X1c/phi/fit/fit_mps_stdout.txt"]),
    "p6": ("bfb01b10e", [], [   # code identical to 252a12bfb (P6/run.log.txt); offline; fake backend: no servers, no refusal
        "V2_BACKEND=fake V2_PUSH=0 PYTHON={py} scripts/v2/run_phase.sh P6"]),
    "x11": ("8dfe3ee6e", [], [   # HOME: links standing in for the Mac mirror ~/AgentQO_results/v2 and ~/AgentQO_x
        "HOME=$PWD/.provhome {py} tools_lease/x11_h_analysis.py results/v2/X11"]),
    "placement": ("b5da45d94", [], [   # provenance row 6: Table P5, MPS results; every placement summary latsim/P6 read
        "{py} scripts/baselines/resummarize.py", "{py} scripts/v2/summarize_phase.py report results/v2/P5"]),
    "search_run": ("fcd294d8a", [], ["{py} scripts/search/run_search.py --seeds 30 --workers 8"]),
    "search_s5": ("b0d6015bd", ["search_run"], ["{py} scripts/search/s5_rescore.py"]),
    "search_exploratory": ("fb91773d5", ["search_run", "search_s5"], ["{py} scripts/search/exploratory.py --seeds 30 --workers 8"]),
    "search_s5b": ("4dafa882e", ["search_run", "search_s5", "search_exploratory"], ["{py} scripts/search/s5b.py"]),
    "search_s5c": ("1dd2659f5", ["search_run", "search_s5", "search_exploratory", "search_s5b"], [
        "{py} scripts/search/s5c.py", "{py} scripts/search/summarize.py"]),
    # fairness log 165: the search analyses found by prov_gaps.py; commands from the scripts' usage lines and preregs
    "search_scal": ("fcd294d8a", [], ["{py} -m agentqo.search.scalability --seeds 30 --workers 8"]),
    "search_sweep": ("5572a92e3", [], ["{py} -m agentqo.search.scalability --interaction-sweep --seeds 30 --workers 8"]),
    "search_nextbest": ("f2d3c3a6a", ["search_sweep"], [
        f"{{py}} -m agentqo.search.scalability --interaction-sweep --seeds 30 --workers 8 --out {EXN}",
        "{py} scripts/search/sweep_summary.py",
        f"{{py}} scripts/search/sweep_summary.py --csv {EXN} --md results/search/exploratory/FAIRNESS_NEXTBEST.md "
        "--fig sweep_fairness_nextbest_SIMULATED.png --comparators abacus,abacus_nextbest "
        "--title 'Fairness check: Abacus-style with next-best fill (SIMULATED; exploratory, not registered)'"]),
    "search_s6b": ("b6ecd6a61", [], [
        "{py} -m agentqo.search.scalability --interaction-sweep --sizes 20,30 --scales 1,2 --budgets 100,200 "
        "--seed-start 1000 --seeds 30 --workers 8 --out results/search/s6/s6b_sweep_SIMULATED.csv",
        "{py} scripts/search/s6.py sim"]),
    "search_s6a": ("86c15e636", ["search_s6b"], ["{py} scripts/search/s6.py x3"]),
    "search_new": ("fb91773d5", ["search_run", "search_s6b", "search_s6a"], [
        "{py} scripts/search/run_search.py --settings math500_q15_7,math_q7_32,math500_q7_32,hotpot_q7_32,code_c15_7,"
        "x3_cross_family --seeds 30 --workers 8 --out results/search/new_settings/results.csv",
        "{py} scripts/search/new_settings.py",
        "{py} scripts/search/run_search.py --settings x3_cross_family@size,math_q7_32@size,math500_q7_32@size,"
        "hotpot_q7_32@size,code_c15_7@size --seeds 30 --workers 8 --out results/search/exploratory/size_priced/results.csv",
        "{py} scripts/search/size_priced.py"]),
    "search_s5d": ("1dd2659f5", ["search_new"], ["{py} scripts/search/s5d.py"]),
    "search_gt": ("0c4c4c18e", [], [   # HOME: links standing in for the Mac mirror ~/AgentQO_results/v2 (VM-A, VM-B)
        f"mv results/v2/P6_X/{x} results/v2/P6_X/{x}.committed && "   # else cost_report.py writes <dir>_2 (no overwrite)
        f"{{py}} scripts/v2/cost_report.py --calls {c} --output-dir results/v2/P6_X/{x}" for x, c in P6X] + [   # P6_X/README.md
        "HOME=$PWD/.provhome {py} tools_lease/search_gt.py results/v2/P6/search_ground_truth.md"]),
}


def git(*a, cwd=ROOT, check=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check).stdout


def plan():
    L = ["# Provenance rerun commands (fairness log 156), fixed before any of them runs\n",
         "Each group: a detached git worktree third_party/.work/prov/<group> at the commit, unedited; `{py}` = the node's",
         "third_party/.venvs/main/bin/python; environment scripts/baselines/node_env.sh (offline, single-threaded),",
         "PYTHONPATH = the worktree, RLIMIT_CPU 3,600 s per command. Upstream groups' node outputs are copied in first.\n",
         "| group | commit | upstream | commands |", "|---|---|---|---|"]
    for g, (c, up, cmds) in G.items():
        L.append(f"| {g} | {c} | {', '.join(up) or '-'} | " + "<br>".join(f"`{x}`" for x in cmds).replace("|", "\\|") + " |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "commands.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def changed(w):
    """Tracked files the rerun modified, and untracked files it created."""
    mod, new = [], []
    for ln in git("status", "--porcelain", "--untracked-files=all", cwd=w).splitlines():
        (new if ln.startswith("??") else mod).append(ln[3:])
    return mod, new


def nums(s):
    return re.split(r"(-?\d+\.?\d*(?:[eE][-+]?\d+)?)", s)


def verdict(old: str, new: str):
    a, b = nums(old), nums(new)
    if len(a) != len(b):
        return "differs", "different structure"
    worst = 0.0
    for i, (x, y) in enumerate(zip(a, b)):
        if x == y:
            continue
        if i % 2 == 0:
            return "differs", f"text: {x.strip()[:40]!r} vs {y.strip()[:40]!r}"
        worst = max(worst, abs(float(x) - float(y)))
    return ("within 1e-9", f"max abs diff {worst:.3g}") if worst <= TOL else ("differs", f"max abs diff {worst:.3g}")


def cap():
    resource.setrlimit(resource.RLIMIT_CPU, (3600, 3660))


def run(g):
    c, up, cmds = G[g]
    w = WT / g
    if not w.exists():
        git("worktree", "add", "--detach", str(w), c)
    head = git("rev-parse", "HEAD", cwd=w).strip()
    assert head.startswith(c) and not changed(w)[0], f"{g}: worktree not clean at {c}"
    done = 0   # empty DONE markers the lease MANIFESTs list: ignored by .gitignore, so not in git (fairness log 159)
    for m in w.glob("results/v2/**/MANIFEST.txt"):
        for ln in m.read_text().splitlines():
            h, _, p = ln.partition("  ")
            f = m.parent / p
            own = any(str(f.relative_to(w)).startswith(o) for o in OWN.get(g, ()))   # its own outputs' markers: never
            if p.endswith("DONE") and h == EMPTY and f.parent.is_dir() and not f.exists() and not own:
                f.touch()
                done += 1
    unz = 0   # large record files are stored gzipped in git; the lease had them unpacked (fairness log 161)
    for z in git("ls-files", "results/*.csv.gz", cwd=w).splitlines():
        f = w / z[:-3]
        if not f.exists():
            f.write_bytes(gzip.decompress((w / z).read_bytes()))
            unz += 1
    if g == "search_gt":   # stand-ins for the Mac mirror (script unedited): VM-A = results/v2, VM-B = <phase>_vmB
        b = w / ".provhome/AgentQO_results/v2"
        (b / "vm-A/results").mkdir(parents=True, exist_ok=True)
        (b / "vm-B/results/v2").mkdir(parents=True, exist_ok=True)
        (b / "derived").mkdir(exist_ok=True)
        if not (b / "derived/X_cost").exists():   # the Mac mirror's derived/X_cost = git's results/v2/P6_X
            (b / "derived/X_cost").symlink_to(w / "results/v2/P6_X")
        if not (b / "vm-A/results/v2").exists():
            (b / "vm-A/results/v2").symlink_to(w / "results/v2")
        for d in (w / "results/v2").iterdir():   # <phase>_vmB, or <phase> where only VM-B ran it (P3: fairness log 166)
            n = d.name[:-4] if d.name.endswith("_vmB") else d.name
            if d.is_dir() and (d.name.endswith("_vmB") or n in ("P3", "P4", "P4b")) \
                    and not (b / "vm-B/results/v2" / n).exists():   # VM-B-only phases in search_gt.py's SET
                (b / "vm-B/results/v2" / n).symlink_to(d)
    if g == "x11":   # stand-ins for the Mac paths the script reads (script unedited)
        h = w / ".provhome"
        (h / "AgentQO_results/v2/vm-A/results").mkdir(parents=True, exist_ok=True)
        (h / "AgentQO_results/v2/vm-B/results/v2").mkdir(parents=True, exist_ok=True)
        xw = WT / "x11_agentqo_x"   # ~/AgentQO_x was the lease-2 code checkout: v2-lease2-x at 75da2c83c (fairness log 159)
        if not xw.exists():
            git("worktree", "add", "--detach", str(xw), "75da2c83c")
        for link, tgt in ((h / "AgentQO_results/v2/vm-A/results/v2", w / "results/v2"),
                          (h / "AgentQO_results/v2/vm-B/results/v2/X7", w / "results/v2/X7_vmB"), (h / "AgentQO_x", xw)):
            if not link.exists():
                link.symlink_to(tgt)
    log = OUT / g
    log.mkdir(parents=True, exist_ok=True)
    copied = []
    for u in up:   # upstream node outputs, where both commits hold the same committed file
        uw, uc = WT / u, G[u][0]
        mod, new = changed(uw)
        for p in mod + new:
            if (uw / p).is_file() and git("rev-parse", f"{uc}:{p}", check=False).strip() == \
                    git("rev-parse", f"{c}:{p}", check=False).strip() != "":
                (w / p).write_bytes((uw / p).read_bytes())
                copied.append(f"{u}:{p}")
    env = dict(os.environ, PYTHONPATH=str(w), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    with (log / "run.log").open("a") as fh:
        print(f"# GROUP {g} commit={head} host={os.uname().nodename} runner={git('rev-parse', 'HEAD').strip()} "
              f"upstream copied={len(copied)} DONE markers restored={done} unpacked={unz}", file=fh, flush=True)
        for x in copied:
            print(f"# copied {x}", file=fh)
        t0 = time.time()
        for cmd in cmds:
            cmd = cmd.format(py=PY)
            print(f"$ {cmd}", file=fh, flush=True)
            rc = subprocess.run(cmd, shell=True, cwd=w, env=env, stdout=fh, stderr=fh, preexec_fn=cap,
                                executable="/bin/bash").returncode
            print(f"# exit {rc}", file=fh, flush=True)
            if rc:
                return rc
    return compare(g, c, w, log, copied, t0)


def compare(g, c, w, log, copied, t0):
    mod, new = changed(w)
    rows = []
    for p in mod:
        f = w / p
        old = subprocess.run(["git", "show", f"{c}:{p}"], cwd=w, capture_output=True).stdout
        v, d = verdict_bytes(old, f.read_bytes()) if f.exists() else ("missing", "deleted by rerun")
        if any(x.split(":", 1)[1] == p for x in copied):   # an upstream group's node output, counted there
            v, d = "upstream", f"copied from the upstream rerun ({v}: {d})"
        rows.append([g, p, v, d])
    with (log / "compare.csv").open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["group", "file", "verdict", "detail"])
        wr.writerows(rows)
    (log / "untracked.txt").write_text("\n".join(new) + "\n")
    files = git("ls-files", cwd=w).splitlines()
    tracked = len(files)
    rewritten = sum(1 for p in files if (w / p).exists() and (w / p).stat().st_mtime >= t0)   # an unrun step shows here
    (log / "rewritten.txt").write_text(f"{rewritten} tracked files rewritten by the rerun (mtime after its start)\n")
    print(f"{g}: {len(mod)} tracked outputs changed ({sum(r[2] == 'within 1e-9' for r in rows)} within 1e-9, "
          f"{sum(r[2] == 'differs' for r in rows)} differ), {rewritten} tracked files rewritten, {len(new)} new untracked files; {tracked} tracked files")
    return 0


def compare_only(g):
    """Redo only the comparison of a finished group (fairness log 164): copied files from its run.log, start time from
    the creation of its run.log."""
    c, w, log = G[g][0], WT / g, OUT / g
    copied = [ln.split(" ", 2)[2].strip() for ln in (log / "run.log").read_text().splitlines() if ln.startswith("# copied ")]
    born = int(subprocess.run(["stat", "-c", "%W", str(log / "run.log")], capture_output=True, text=True).stdout or 0)
    assert born > 0, "run.log has no birth time"   # its creation: just before the group's first command
    return compare(g, c, w, log, copied, born)


def verdict_bytes(old: bytes, new: bytes):
    try:
        o, n = old.decode(), new.decode()
    except UnicodeDecodeError:
        return "differs", "binary file"
    if o != n and sorted(o.splitlines()) == sorted(n.splitlines()):
        return "same rows, other order", "identical lines in another order"
    return verdict(o, n)


def export():
    """Copy every changed node output (within 1e-9 or differs) to results/v2/B/provenance/<group>/node_outputs/<path>,
    so the sync brings the node's bytes to the Mac (the paper uses the node outputs; fairness log 157)."""
    n = 0
    for g in G:
        f = OUT / g / "compare.csv"
        if not f.exists():
            continue
        for r in csv.DictReader(f.open()):
            src = WT / g / r["file"]
            if r["verdict"] in ("within 1e-9", "differs") and src.exists():
                dst = OUT / g / "node_outputs" / r["file"]
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(src.read_bytes())
                n += 1
    print(f"exported {n} node outputs")


def summary():
    L = ["| group | commit | changed tracked files | within 1e-9 | differs |", "|---|---|---|---|---|"]
    for g, (c, *_rest) in G.items():
        f = OUT / g / "compare.csv"
        if not f.exists():
            L.append(f"| {g} | {c} | not run | | |")
            continue
        r = list(csv.DictReader(f.open()))
        L.append(f"| {g} | {c} | {len(r)} | {sum(x['verdict'] == 'within 1e-9' for x in r)} | {sum(x['verdict'] == 'differs' for x in r)} |")
    (OUT / "compare.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "plan":
        plan()
    elif a[0] == "summary":
        summary()
    elif a[0] == "export":
        export()
    elif a[0] == "compare":
        for g in a[1:]:
            compare_only(g)
    else:
        for g in a[1:]:   # in order; stop at the first failure
            if run(g):
                sys.exit(1)

"""run_baselines.py: CPU-time cap, background-QoS caps deferred to the run-alone queue, run-alone skip, governor marker.
Fake jobs in a temporary folder; the real raw/ and raw_parts/ are not touched."""
import csv
import importlib.util
import sys
from pathlib import Path

PY = sys.executable
OK = "import sys; open(sys.argv[-1], 'w').write('x')"
BUSY = "while True: pass"
DIE = "import sys; sys.exit(3)"


def load(tmp, monkeypatch, joblist, env=None, alone="", argv=("--jobs", "2")):
    spec = importlib.util.spec_from_file_location("rb", Path(__file__).parents[1] / "scripts/baselines/run_baselines.py")
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    monkeypatch.setattr(rb, "CAP_S", 2)
    monkeypatch.setattr(rb, "CAP_TAG", "cpu2")
    for k, v in dict(WORK=tmp, PARTS=tmp / "parts", RAW=tmp / "raw", MODE_F=tmp / "mode", HOLD_F=tmp / "hold",
                     ALONE_F=tmp / "raw" / "_big_machine_queue.txt", SEC=tmp / "sec",
                     SEC_LOG=tmp / "raw" / "_jobs_secondary.csv").items():
        monkeypatch.setattr(rb, k, v)
    (tmp / "raw").mkdir()
    (tmp / "raw" / "_big_machine_queue.txt").write_text(alone)
    monkeypatch.setattr(rb, "jobs", lambda *a: [("f", j[0], "set", j[2] if len(j) > 2 else "s0", [PY, "-c", j[1]])
                                                for j in joblist])
    monkeypatch.setattr(sys, "argv", ["rb", *argv])
    for k, v in (env or {}).items():
        monkeypatch.setenv(k, v)
    rb.main()
    return {r["method"] + (r["job"] if r["job"] != "s0" else ""): r for r in csv.DictReader((tmp / "raw" / "_jobs.csv").open())}


def test_cpu_cap_and_statuses(tmp_path, monkeypatch):
    monkeypatch.delenv("BATCH_QOS", raising=False)
    rows = load(tmp_path, monkeypatch, [("ok", OK), ("busy", BUSY), ("die", DIE), ("skipme", OK)], alone="f:skipme:set  # x\n")
    assert rows["ok"]["status"] == "ok" and (tmp_path / "parts/f/ok/set/s0.csv").exists()
    assert rows["busy"]["status"] == "time cap" and rows["busy"]["cap_seconds"] == "cpu2"
    assert rows["die"]["status"] == "exit 3"
    assert "skipme" not in rows                       # run-alone pairs are left out of the batch


def test_background_cap_not_final(tmp_path, monkeypatch):
    rows = load(tmp_path, monkeypatch, [("busy", BUSY)], env={"BATCH_QOS": "background"})
    assert rows["busy"]["status"] == "cpu cap under background QoS, confirm alone"
    assert (tmp_path / "raw/_big_machine_queue.txt").read_text().startswith("f:busy:set")


def test_governor_marker_is_status(tmp_path, monkeypatch):
    # the governor writes <key>.killed before it kills; a job that dies with the marker present takes its text as status
    kill = ("import os, sys, signal; p = sys.argv[-1][:-5]; open(p + '.killed', 'w').write('memory-killed, rerun alone');"
            " os.kill(os.getpid(), signal.SIGTERM)")
    rows = load(tmp_path, monkeypatch, [("big", kill)])
    assert rows["big"]["status"] == "memory-killed, rerun alone"


# --secondary (fairness log 82, 86): PRIMARY rows and _jobs.csv stay as registered; SECONDARY goes to its own tree and log
ROWS_THEN_BUSY = ("import sys; f = open(sys.argv[-1], 'w'); f.write('h\\nb0.01\\nb0.05\\n'); f.flush()\n"
                  "while True: pass")


def sec_log(tmp):
    return {r["method"] + r["job"]: r for r in csv.DictReader((tmp / "raw/_jobs_secondary.csv").open())}


def test_secondary_keeps_completed_budgets(tmp_path, monkeypatch):
    monkeypatch.delenv("BATCH_QOS", raising=False)
    rows = load(tmp_path, monkeypatch, [("m", ROWS_THEN_BUSY)], argv=("--jobs", "1", "--secondary"))
    assert rows["m"]["status"] == "time cap"                                   # PRIMARY as registered
    assert not (tmp_path / "parts/f/m/set/s0.csv").exists()
    assert (tmp_path / "sec/f/m/set/s0.csv").read_text().splitlines() == ["h", "b0.01", "b0.05"]
    assert sec_log(tmp_path)["ms0"]["rows"] == "2"


def test_secondary_runs_seeds_primary_skips(tmp_path, monkeypatch):
    monkeypatch.delenv("BATCH_QOS", raising=False)
    rows = load(tmp_path, monkeypatch, [("m", BUSY, "s0"), ("m", OK, "s1")], argv=("--jobs", "1", "--secondary"))
    assert rows["m"]["status"] == "time cap" and rows["ms1"]["status"] == "skipped after seed 0 hit the cap"
    assert not (tmp_path / "parts/f/m/set/s1.csv").exists()                   # never in the PRIMARY tree
    assert (tmp_path / "sec/f/m/set/s1.csv").read_text() == "x"
    assert sec_log(tmp_path)["ms1"]["status"] == "ok"


def test_without_secondary_nothing_changes(tmp_path, monkeypatch):
    monkeypatch.delenv("BATCH_QOS", raising=False)
    rows = load(tmp_path, monkeypatch, [("m", BUSY, "s0"), ("m", OK, "s1")], argv=("--jobs", "1"))
    assert rows["ms1"]["status"] == "skipped after seed 0 hit the cap"
    assert not (tmp_path / "sec").exists() and not (tmp_path / "raw/_jobs_secondary.csv").exists()


def test_secondary_cc_gittins_3d_uses_trace(tmp_path, monkeypatch):
    monkeypatch.delenv("BATCH_QOS", raising=False)
    code = ("import os, sys; open(sys.argv[-1], 'w').write('h\\n'); t = open(os.environ['AGENTQO_SECONDARY_TRACE'], 'w');"
            " t.write('h\\nt0.01\\n'); t.flush()\nwhile True: pass")
    rows = load(tmp_path, monkeypatch, [("cc_gittins_3d", code)], argv=("--jobs", "1", "--secondary"))
    assert rows["cc_gittins_3d"]["status"] == "time cap"
    assert (tmp_path / "sec/f/cc_gittins_3d/set/s0.csv").read_text().splitlines() == ["h", "t0.01"]
    assert (tmp_path / "sec/f/cc_gittins_3d/set/s0.trace.csv").exists()       # audit copy kept


def test_queue_only(tmp_path, monkeypatch):
    rows = load(tmp_path, monkeypatch, [("ok", OK), ("skipme", OK)], alone="f:skipme:set  # x\n",
                argv=("--jobs", "2", "--queue-only"))
    assert set(rows) == {"skipme"} and rows["skipme"]["status"] == "ok"


def test_later_seed_waits_for_seed0_cap(tmp_path, monkeypatch):
    # 2 slots, seed 0 busy until the cap: seed 1 must not start beside it, and is then skipped (PRIMARY)
    monkeypatch.delenv("BATCH_QOS", raising=False)
    rows = load(tmp_path, monkeypatch, [("busy", BUSY, "s0"), ("busy", OK, "s1")])
    assert rows["busy"]["status"] == "time cap"
    assert rows["busys1"]["status"] == "skipped after seed 0 hit the cap"
    assert not (tmp_path / "parts/f/busy/set/s1.csv").exists()


def test_sigxcpu_is_cap_even_below_cap_seconds(tmp_path, monkeypatch):
    # rusage can read 3599.9 s when the kernel sends SIGXCPU at 3600 s: the signal itself means the CPU cap
    monkeypatch.delenv("BATCH_QOS", raising=False)
    rows = load(tmp_path, monkeypatch, [("x", "import os, signal; os.kill(os.getpid(), signal.SIGXCPU)")])
    assert rows["x"]["status"] == "time cap"


def test_secondary_interrupted_seed_is_not_filed(tmp_path, monkeypatch):
    # a PRIMARY-skipped seed killed by the governor leaves no SECONDARY file, so a later pass reruns it
    monkeypatch.delenv("BATCH_QOS", raising=False)
    kill = ("import os, sys, signal; f = open(sys.argv[-1], 'w'); f.write('h\\nb0.01\\n'); f.flush(); p = sys.argv[-1][:-5];"
            " open(p + '.killed', 'w').write('memory-killed (pressure), rerun later'); os.kill(os.getpid(), signal.SIGTERM)")
    load(tmp_path, monkeypatch, [("m", BUSY, "s0"), ("m", kill, "s1")], argv=("--jobs", "1", "--secondary"))
    assert sec_log(tmp_path)["ms1"]["status"] == "memory-killed (pressure), rerun later"
    assert not (tmp_path / "sec/f/m/set/s1.csv").exists()

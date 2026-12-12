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


def load(tmp, monkeypatch, joblist, env=None, alone=""):
    spec = importlib.util.spec_from_file_location("rb", Path(__file__).parents[1] / "scripts/baselines/run_baselines.py")
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    monkeypatch.setattr(rb, "CAP_S", 2)
    monkeypatch.setattr(rb, "CAP_TAG", "cpu2")
    for k, v in dict(WORK=tmp, PARTS=tmp / "parts", RAW=tmp / "raw", MODE_F=tmp / "mode", HOLD_F=tmp / "hold",
                     ALONE_F=tmp / "raw" / "_big_machine_queue.txt").items():
        monkeypatch.setattr(rb, k, v)
    (tmp / "raw").mkdir()
    (tmp / "raw" / "_big_machine_queue.txt").write_text(alone)
    monkeypatch.setattr(rb, "jobs", lambda *a: [("f", m, "set", "s0", [PY, "-c", code]) for m, code in joblist])
    monkeypatch.setattr(sys, "argv", ["rb", "--jobs", "2"])
    for k, v in (env or {}).items():
        monkeypatch.setenv(k, v)
    rb.main()
    return {r["method"]: r for r in csv.DictReader((tmp / "raw" / "_jobs.csv").open())}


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

# Running now (relaunched 2026-12-12 00:50:24 after the 23:35 freeze; DAY mode)

Every process runs detached (`scripts/baselines/detach.sh`: setsid + nohup + `caffeinate -i`), under `taskpolicy -b`
(efficiency cores, throttled I/O) and `nice -n 15`, so the other Claude Code session on this Mac keeps priority. Each PID
below is a process-group leader; `scripts/baselines/mode.sh stop` kills the groups. Rules: .claude/CLAUDE.md (local).

| what | PID | log | done when |
|---|---|---|---|
| baseline batch, non-SCOPE (fairness log 61, 73-75), commit 7fd7fe9 | 99383 | third_party/.work/run_baselines.log (`ARGV 2026-12-12T00:50:38 ...`; job rows end with `cpu <seconds>`); rows in results/v2/B/raw/_jobs.csv | process gone |
| SCOPEOptimizer seed-42 reproduction rerun, from scratch (fairness log 61, 63, 74) | 99385 | third_party/.repro/scope_SCOPEOptimizer.42.rerun.txt | a `RESULT {...}` line and third_party/.repro/SCOPEOptimizer_text-to-sql_42.recommendations.json |
| memory governor (fairness log 75) | 99381 | third_party/.work/governor.log (one line a minute; `KILLED` lines) | runs until `mode.sh stop` |
| watcher | 99389 | third_party/.work/watch.log (one line every 10 min) | runs until `mode.sh stop` |
| 8-hour verified backup loop (only when /Volumes/Shusmoy is mounted) | 99387 | third_party/.work/backup_loop.log (`VERIFIED <dir> <n> files`) | one last backup after the batch ends |

The batch command (the job set of entry 61, skip-existing; the pool of 6 is gated by the mode, so day = 2 jobs):
`detach.sh third_party/.work/run_baselines.log taskpolicy -b nice -n 15 env BATCH_QOS=background third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --families llmselector agentopt malbo --jobs 6`

## Modes (switch any time; the batch applies a change within 15 s)

```bash
scripts/baselines/mode.sh day     # batch at most 2 jobs (DEFAULT)
scripts/baselines/mode.sh night   # batch at most 6 jobs
scripts/baselines/mode.sh pause   # start nothing new; running jobs finish
scripts/baselines/mode.sh stop    # kill batch, SCOPE rerun, governor, watcher cleanly (TERM, then KILL); never kill -STOP
scripts/baselines/mode.sh status  # mode, governor hold, PIDs alive, last watcher line
```

Memory governor (scripts/baselines/governor.sh, every 60 s): free < 30% or pressure warn -> hold new starts until free > 40%;
free < 15% or critical -> kill the newest batch job (status "memory-killed (pressure), rerun later"); any job > 16 GiB ->
killed, "memory-killed, rerun alone", its (method, setting) appended to results/v2/B/raw/_run_alone.txt; the SCOPE rerun is
killed only if critical with no batch job left. Every kill is appended to the fairness log.

## Check status (short; never tail -f)

```bash
cd /Users/shusmoychowdhury/AgentQO
scripts/baselines/mode.sh status
tail -3 third_party/.work/governor.log; grep KILLED third_party/.work/governor.log | tail -3
grep -c ',ok,' results/v2/B/raw/_jobs.csv; grep -o 'Iter [0-9]*' third_party/.repro/scope_SCOPEOptimizer.42.rerun.txt | tail -1
```

## Resume after an interruption

1. Back up: `taskpolicy -b nice -n 15 scripts/baselines/backup.sh` (needs /Volumes/Shusmoy; verifies with shasum -c; slow at
   background I/O, about 1 h for about 7,000 files on the exFAT drive).
2. Quarantine every `*.part` (move, never delete) to third_party/.work/quarantine/interrupted_<date>/ with a README, and add
   a fairness-log entry (see interrupted_20261212/README.md).
3. Relaunch with the commands above (`echo day > third_party/.work/mode` first; governor before the batch); write the new
   PIDs to third_party/.work/pids ("name pid" lines, read by mode.sh) and to this table. The SCOPE rerun restarts from
   scratch (move its old log aside):

```bash
R=$PWD/third_party/.repro V=$PWD/third_party/.venvs D=$PWD/scripts/baselines/detach.sh W=third_party/.work
G=$($D $W/governor.log taskpolicy -b nice -n 15 scripts/baselines/governor.sh)
B=$($D $W/run_baselines.log taskpolicy -b nice -n 15 env BATCH_QOS=background "$V/main/bin/python" scripts/baselines/run_baselines.py --families llmselector agentopt malbo --jobs 6)
S=$(cd third_party/SCOPE_osf/x && PYTHONPATH=../../SCOPE OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  $D "$R/scope_SCOPEOptimizer.42.rerun.txt" taskpolicy -b nice -n 15 "$V/scope/bin/python" ../../../scripts/baselines/scope_repro.py SCOPEOptimizer 42)
K=$($D $W/backup_loop.log taskpolicy -b nice -n 15 scripts/baselines/backup_loop.sh $B)
Wt=$($D $W/watch.log taskpolicy -b nice -n 15 scripts/baselines/watcher.sh)
printf 'governor %s\nbatch %s\nscope %s\nbackup %s\nwatcher %s\n' $G $B $S $K $Wt > $W/pids
```

## Run-alone queue (after the batch; waits for the PI's decision in STATUS.md)

Pairs in results/v2/B/raw/_run_alone.txt, one job at a time, night mode, nothing else running, default QoS (the CPU cap is
final there): `detach.sh LOG nice -n 15 env -u BATCH_QOS third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --alone --only family:method --settings SETTING --jobs 1`

## When the seed-42 rerun ends

`python3 scripts/baselines/scope_compare.py 42`, then the rule of fairness log 63: if it matches position by position, PASS
(provisional) in reproduction_checks.md, then seeds 44 and 46 (detached, the same way) and the SCOPE batch jobs labeled
provisional; if not, PARTIAL, with the evidence, before any SCOPE batch job.

## Pending (not started): baselines' winner's curse (fairness log 72), then S4b steps 0-1 (draft only)
Start only after the batch has finished and `scope_compare.py 42` is resolved.
Launch: `scripts/baselines/detach.sh results/split_confirmation/exploratory/baseline_record.log taskpolicy -b nice -n 15 third_party/.venvs/main/bin/python scripts/split_confirmation/baseline_record_all.py --jobs 2`
(skips finished files, so the same command resumes). Then: `third_party/.venvs/main/bin/python scripts/split_confirmation/baseline_curse.py`.

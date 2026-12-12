# Running now (since 2026-12-12 01:04; DAY mode; LIGHT jobs only, fairness log 79)

All detached (`scripts/baselines/detach.sh`: setsid + nohup + `caffeinate -i`), under `taskpolicy -b` and `nice -n 15`.
Each PID is a process-group leader; third_party/.work/pids lists them for `scripts/baselines/mode.sh`. Rules: .claude/CLAUDE.md.

| what | PID | log | done when |
|---|---|---|---|
| baseline batch, LIGHT jobs only (3,240; the 12 pairs of results/v2/B/raw/_big_machine_queue.txt are skipped and go to Chameleon, CHAMELEON_QUEUE.md), commit aa43a80 | 16127 | third_party/.work/run_baselines.log (`ARGV 2026-12-12T01:04:29 ...`; rows end with `cpu <s>`); results/v2/B/raw/_jobs.csv | process gone |
| SCOPEOptimizer seed-42 reproduction rerun, from scratch since 00:50 (fairness log 61, 63, 74) | 99385 | third_party/.repro/scope_SCOPEOptimizer.42.rerun.txt | a `RESULT {...}` line and third_party/.repro/SCOPEOptimizer_text-to-sql_42.recommendations.json; about 8-20 h |
| memory governor (GOV_HOLD=40, GOV_KILL=20, GOV_LIMIT_MB=6144) | 16125 | third_party/.work/governor.log (`ACTION` lines; also the end of STATUS.md) | runs until stopped |
| 8-hour verified backup loop (only when /Volumes/Shusmoy is mounted) | 16129 | third_party/.work/backup_loop.log | one last backup after the batch ends |
| watcher | 16131 | third_party/.work/watch.log (one line every 10 min) | runs until stopped |

Batch command: `detach.sh third_party/.work/run_baselines.log taskpolicy -b nice -n 15 env BATCH_QOS=background third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --families llmselector agentopt malbo --jobs 6`
Governor command: `detach.sh third_party/.work/governor.log taskpolicy -b nice -n 15 env GOV_HOLD=40 GOV_KILL=20 GOV_LIMIT_MB=6144 scripts/baselines/governor.sh`

## Check status (short; never tail -f)

```bash
cd /Users/shusmoychowdhury/AgentQO
scripts/baselines/mode.sh status
tail -1 third_party/.work/governor.log; grep ACTION third_party/.work/governor.log | tail -3
grep -c ',ok,' results/v2/B/raw/_jobs.csv; grep -o 'Iter [0-9]*' third_party/.repro/scope_SCOPEOptimizer.42.rerun.txt | tail -1
```

## Modes (switch any time; the batch applies a change within 15 s)

```bash
scripts/baselines/mode.sh day     # batch at most 2 jobs (DEFAULT)
scripts/baselines/mode.sh night   # batch at most 4 jobs
scripts/baselines/mode.sh pause   # start nothing new; running jobs finish
scripts/baselines/mode.sh stop    # kill batch, SCOPE rerun, governor, watcher cleanly (TERM, then KILL); never kill -STOP
scripts/baselines/mode.sh status  # mode, governor hold, PIDs alive, last watcher line
```

Memory governor (scripts/baselines/governor.sh, every 60 s; thresholds by env, fairness log 76): GOV_HOLD (default 40) =
free % below which nothing new starts; GOV_KILL (default 20) = free % below which it kills the newest batch job; GOV_LIMIT_MB
(default 6144) = per-job limit ("memory-killed, needs big machine", pair -> _big_machine_queue.txt). For a batch on this Mac
use GOV_HOLD=30 GOV_KILL=15 (.claude/CLAUDE.md). Whenever it acts it also stops the SCOPE rerun; every action goes to the
fairness log and to the end of STATUS.md.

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

## Big-machine queue: Chameleon (PI decision 2026-12-12, fairness log 79)

The 12 pairs of results/v2/B/raw/_big_machine_queue.txt (240 jobs, CHAMELEON_QUEUE.md) never run on this Mac. On the
Chameleon node, at default priority (the CPU cap is final there):
`third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --families agentopt --alone --only agentopt:METHOD --settings SETTING --jobs N`

## When the seed-42 rerun ends

`python3 scripts/baselines/scope_compare.py 42`, then the rule of fairness log 63: if it matches position by position, PASS
(provisional) in reproduction_checks.md, then seeds 44 and 46 (detached, the same way) and the SCOPE batch jobs labeled
provisional; if not, PARTIAL, with the evidence, before any SCOPE batch job.

## Pending (not started): baselines' winner's curse (fairness log 72), then S4b steps 0-1 (draft only)
Start only after the batch has finished and `scope_compare.py 42` is resolved.
Launch: `scripts/baselines/detach.sh results/split_confirmation/exploratory/baseline_record.log taskpolicy -b nice -n 15 third_party/.venvs/main/bin/python scripts/split_confirmation/baseline_record_all.py --jobs 2`
(skips finished files, so the same command resumes). Then: `third_party/.venvs/main/bin/python scripts/split_confirmation/baseline_curse.py`.

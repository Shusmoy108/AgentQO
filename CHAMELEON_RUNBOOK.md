# Chameleon runbook (prepared 2026-12-12; nothing launched until the PI's "go" for Prompt B)

Node: CHI@TACC compute_cascadelake_r (PI: node c06-19; the OS hostname is `agentqo-test`), lease ends 2026-12-19 00:43 CT.
2 x Intel Xeon Gold 6240R @ 2.40GHz (48 cores, 96 threads), 187 GiB RAM, no swap, 398 GB free disk, Ubuntu 22.04.5,
kernel 5.15.0-204. Access: `ssh -4 -i ~/.ssh/agentqo-user.pem cc@129.114.109.226`. Code: public HTTPS clone of
baselines-icml at the commit in STATUS.md; no credentials on the node; only the Mac commits and pushes.
Rules: .claude/CLAUDE.md, fairness log 87-89. Inventory, transfer, envs, smoke tests, equivalence: STATUS.md.

## Every shell on the node

```bash
cd ~/AgentQO && source scripts/baselines/node_env.sh   # API keys unset, proxies to a closed port, threads = 1, no BATCH_QOS
echo full > third_party/.work/mode                    # batch slots = --jobs
```

Model-API hosts also resolve to 127.0.0.1 (/etc/hosts, setup_logs/hosts_block.log), so an API call fails loudly.

## Sessions (tmux, one per task; logs to files only; never stream them)

Parallelism: at most nproc - 4 = 92 jobs on the node in total, across all sessions. Every job: 1 CPU-hour RLIMIT_CPU,
single-threaded, default priority (a cap is final), `--secondary` (fairness log 82, 86; the cc_gittins_3d trace of 85
only because its identity test passed on the node too, STATUS.md).

```bash
tmux new -d -s gov   'scripts/baselines/node_governor.sh'          # hold < 20% free; kill a job > 85% RAM; newest < 10%
R="third_party/.venvs/main/bin/python scripts/baselines/run_baselines.py --secondary"
# 1. the light remaining batch (pairs of _big_machine_queue.txt excluded automatically)
tmux new -d -s batch "$R --families llmselector agentopt malbo --jobs 88 >> third_party/.work/run_baselines.log 2>&1"
# 2. qnehvi / qnehvi_3d / cost_aware_qnehvi on the 729-plan tables: 30-55 GB each, at most floor(0.7 x 187 / 55) = 2 at once
tmux new -d -s qn729 "$R --queue-only --families agentopt --only agentopt:qnehvi agentopt:qnehvi_3d agentopt:cost_aware_qnehvi \
  --settings math_tiers x3_cross_family --jobs 2 >> third_party/.work/run_baselines_qn729.log 2>&1"
# 3. HEAVY cc_gittins_3d (7-14 GB) and the 7 pairs capped at background QoS on the Mac (fairness log 87): queued pairs only
tmux new -d -s heavy "$R --queue-only --families agentopt --only agentopt:cc_gittins_3d agentopt:ape_k agentopt:ape_k_3d \
  agentopt:ege_sh_3d agentopt:ege_sr_3d --jobs 2 >> third_party/.work/run_baselines_heavy.log 2>&1"
# 4. LAST, ALONE (nothing else on the node, fairness log 80, 84): qnehvi and qnehvi_3d on complex_q15_7 (90-150 GB est.),
#    then cost_aware_qnehvi on complex_q15_7. Over the node's RAM -> "did not run: memory" with its estimated need.
tmux new -d -s qn1024 "$R --queue-only --families agentopt --only agentopt:qnehvi agentopt:qnehvi_3d agentopt:cost_aware_qnehvi \
  --settings complex_q15_7 --jobs 1 >> third_party/.work/run_baselines_qn1024.log 2>&1"
```

--queue-only (runner) runs only the pairs of _big_machine_queue.txt and session 1 skips exactly those, so no job is
started by two sessions. Slots: 88 + 2 + 2 = 92. Session 4 runs only when sessions 1-3 have ended. A method that failed the equivalence check (STATUS.md) has its Mac
files moved (never deleted) to third_party/.work/superseded/mac_<method>/ on the node and on the Mac BEFORE session 1.

## Results back to the Mac (every 6 hours and at every milestone)

On the Mac: `scripts/baselines/sync_from_node.sh` (finished CSVs only, skip-existing, a differing file is a CONFLICT and
is never overwritten; _jobs*.csv only if the Mac's copy is a prefix; sha256 verified; then backup.sh with shasum -c).
Then commit summaries, logs and the fairness log, and push (Mac only).

## Stop cleanly

`tmux send-keys -t <session> C-c` (runner: running jobs get SIGTERM), or `kill -TERM -- -<pgid>`, then SIGKILL after 15 s.
Never SIGSTOP. Then quarantine every .part (move, never delete) and log it.

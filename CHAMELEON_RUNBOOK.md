# Chameleon runbook (prepared 2026-12-12; Prompt B launched after the PI's "go", fairness log 93-96)

Node (since 2026-12-29): lease AgentQO-Paper, CHI@TACC compute_cascadelake_r, node c06-14 (OS hostname `agentqo`), lease ends
2027-01-05 22:27 UTC (Jan 5 16:27 CT). <!-- old node: c06-19, hostname agentqo-test, lease ended 2026-12-21 17:43 CT -->
2 x Intel Xeon Gold 6240R @ 2.40GHz (48 cores, 96 threads), 187 GiB RAM, no swap, 398 GB free disk, Ubuntu 22.04.5,
kernel 5.15.0-204. Access: `ssh -4 -i ~/.ssh/agentqo-user.pem cc@129.114.109.73`. <!-- old node: cc@129.114.109.226 (lease ended Dec 21) --> Code: public HTTPS clone of
baselines-icml at the commit in STATUS.md; no credentials on the node; only the Mac commits and pushes.
Rules: .claude/CLAUDE.md, fairness log 87-89. Inventory, transfer, envs, smoke tests, equivalence: STATUS.md.

## Every shell on the node

```bash
cd ~/AgentQO && source scripts/baselines/node_env.sh   # API keys unset, proxies to a closed port, threads = 1, no BATCH_QOS
echo full > third_party/.work/mode                    # batch slots = --jobs
```

Model-API hosts also resolve to 127.0.0.1 (/etc/hosts, setup_logs/hosts_block.log), so an API call fails loudly.

## Sessions (tmux, one per task; logs to files only; never stream them) — Prompt B layout (fairness log 93-96)

At most 46 jobs at once on the node (48 physical cores, one job per core; fairness log 96a). Every batch job: 1 CPU-hour
RLIMIT_CPU, single-threaded, default priority (a cap is final, counted from the node only, entry 94), `--secondary`
(entries 82, 85, 86).

```bash
# 0. before any batch job: the 5 rerun-all methods' Mac files to superseded (entry 96c), on the node AND the Mac
for m in agentopt/qnehvi agentopt/qnehvi_3d agentopt/cost_aware_qnehvi scope/ConfigOptimizer scope/SCOPEOptimizer; do
  d=third_party/.work/superseded/mac_${m#*/}/raw_parts/${m%/*}; mkdir -p $d && mv third_party/.work/raw_parts/$m $d/; done
tmux new -d -s gov 'scripts/baselines/node_governor.sh'          # hold < 20% free; kill a job > 85% RAM; newest < 10%
P=third_party/.venvs/main/bin/python; R="$P scripts/baselines/run_baselines.py --secondary"
# A. SCOPE reproduction (3 slots, entry 93)
for s in 42 44 46; do D=third_party/.repro_node/scope/s$s; mkdir -p $D third_party/.repro_node/scope/.repro; cp -a third_party/SCOPE_osf/x $D/x
  tmux new -d -s repro$s "cd $D/x && PYTHONPATH=$HOME/AgentQO/third_party/SCOPE $HOME/AgentQO/third_party/.venvs/scope/bin/python \
    $HOME/AgentQO/scripts/baselines/scope_repro.py SCOPEOptimizer $s > ../../scope_SCOPEOptimizer.$s.txt 2>&1"; done
# C. determinism (15 slots, ~10 min), then the light batch takes its 30 slots
tmux new -d -s det "$P scripts/baselines/determinism_check.py run rep1 --jobs 15 > third_party/.work/determinism_rep1.log 2>&1; \
  $P scripts/baselines/determinism_check.py run rep2 --jobs 15 > third_party/.work/determinism_rep2.log 2>&1; \
  $R --families llmselector agentopt malbo --jobs 30 >> third_party/.work/run_baselines.log 2>&1"
# qNEHVI on the 729-plan tables: 30-55 GB each, at most floor(0.7 x 187 / 55) = 2 at once
tmux new -d -s qn729 "$R --queue-only --families agentopt --only agentopt:qnehvi agentopt:qnehvi_3d agentopt:cost_aware_qnehvi \
  --settings math_tiers x3_cross_family --jobs 2 >> third_party/.work/run_baselines_qn729.log 2>&1"
# HEAVY cc_gittins_3d (7-14 GB): queued pairs only, 3 at once
tmux new -d -s heavy "$R --queue-only --families agentopt --only agentopt:cc_gittins_3d --jobs 3 >> third_party/.work/run_baselines_heavy.log 2>&1"
# cap confirmations (entries 87, 89, 94): the pairs capped on the Mac under background QoS, 8 at once
tmux new -d -s capq "$R --queue-only --families agentopt --only agentopt:ape_k agentopt:ape_k_3d agentopt:ege_sh_3d agentopt:ege_sr_3d \
  --jobs 8 >> third_party/.work/run_baselines_capq.log 2>&1"
# AFTER the node SCOPE verdict (entry 93; PASS only, else wait for the PI): the SCOPE batch, in the slots then free
#   $R --families scope --jobs <46 minus running> >> third_party/.work/run_baselines_scope.log 2>&1
# RULE 107 PHASE (after qn729, heavy, capq end; their pending technical reruns first): at most 8 jobs on the node.
#   third_party/.venvs/main/bin/python scripts/baselines/load_cap_table.py   -> seeds flagged "RERUN (<= 8 jobs)"
#   each flagged seed: original file + log + job rows noted, file moved to quarantine/rule107/, rerun once; result replaces it.
# LAST, ALONE (nothing else on the node): qnehvi, qnehvi_3d, then cost_aware_qnehvi on complex_q15_7, one at a time.
#   Over the node's RAM -> "did not run: memory" with its estimated need (entries 80, 84).
#   $R --queue-only --families agentopt --only agentopt:qnehvi agentopt:qnehvi_3d agentopt:cost_aware_qnehvi \
#      --settings complex_q15_7 --jobs 1 >> third_party/.work/run_baselines_qn1024.log 2>&1
```

--queue-only runs only the pairs of _big_machine_queue.txt and the batch skips exactly those, so no job is started by
two sessions. A later seed waits for its pair's seed 0 (entry 96b).

## Results back to the Mac (every 6 hours and at every milestone)

On the Mac: `scripts/baselines/sync_from_node.sh` (finished CSVs only, skip-existing, a differing file is a CONFLICT and
is never overwritten; _jobs*.csv only if the Mac's copy is a prefix; sha256 verified; then backup.sh with shasum -c).
Then commit summaries, logs and the fairness log, and push (Mac only).

## Stop cleanly

`tmux send-keys -t <session> C-c` (runner: running jobs get SIGTERM), or `kill -TERM -- -<pgid>`, then SIGKILL after 15 s.
Never SIGSTOP. Then quarantine every .part (move, never delete) and log it.

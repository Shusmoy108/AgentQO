# Confound check (EXPLORATORY, not registered; read-only)

Sources: the loaders at the commits that ran (agentqo/tasks/*.py), each run's run_config.v2.json and h3_summary.json,
summary.json provenance, results/v2/STATUS.md, and the as-is lease archive on the SSK drive
(AgentQO_Result_lease_AS_IS/vm-{A,B}: logs/v2/queue_*.log, server_80*.log, mnt_data/{lq,x,x8,x9x10,x11,env_lease}.sh, P0 env).
Per-plan agreement: scripts/split_confirmation/run_to_run.py -> exploratory/run_to_run.csv.

## (a) How the eval and new problems were chosen

Every split is a seeded random draw; none is first-N/rest in the dataset's natural order. Eval and new are disjoint by
task_id in every setting (derive_tables.py asserts it).

| setting | eval (selection) | new (scoring) | mechanism |
|---|---|---|---|
| math_q15_7, math_granite, math_phi | GSM8K `eval_ext` 400 | GSM8K `eval_x2` 719 | see GSM8K below |
| complex_q15_7 | `eval_ext[:200]` | `eval_x2[:200]` (X8) | see GSM8K below |
| math_tiers | `eval_ext[:200]` | `eval_x2[200:400]` (X9) | see GSM8K below |
| hotpot_q15_7, hotpot_iso_q15_7 | HotpotQA `eval` 400 | HotpotQA `extra` 600 | dev rows sorted by id, `default_rng(0).permutation`; label = order[:200], eval = order[200:600], extra = the next 600 in that order outside both |
| math500_q15_7 | MATH-500 `eval` 300 | MATH-500 `label` 200 | `default_rng(0).permutation(500)`; label = first 200, eval = the other 300 |
| code_c15_7 | MBPP+ `eval` 178 | MBPP+ `label` 200 | rows sorted by task_id, `default_rng(0).permutation(378)`; label = first 200, eval = the rest |

GSM8K (agentqo/tasks/datasets.py at 18b3d7a0):
```python
working = load_gsm8k(n=300, seed=0)   # idx = np.sort(np.random.default_rng(seed).choice(len(rows), size=n, replace=False))
dev_eval_split(working, n_dev=100, seed=0)   # order = np.random.default_rng(seed).permutation(len(problems)); dev 100, eval 200
session1_extra(): the 1,019 test rows outside the 300, in np.random.default_rng(1).permutation order
extended_eval(n)  = (_dev_eval()["eval"] + session1_extra()[500:800])[:n]          # eval_ext
extended_eval_x2  = [p for p in session1_extra() if p not in extended_label(200) + extended_eval(400)]
                  = extra[100:500] + extra[700:]                                  # eval_x2, 719
```
So the GSM8K eval set is Session 1's EVAL 200 (from the seed-0 working set) followed by extra[500:700]; the new set is
extra[100:500] + extra[700:1019]. complex_q15_7 and math_tiers evaluate on the first 200 only (Session 1's EVAL 200, all
from the 300 working set). Fact to note, not a defect: per the session1_extra docstring, Session 1 used extra[0:400] for
LABEL (after the 100 dev) and extra[400:500] for VALID, so 400 of the 719 GSM8K new problems (all 200 of complex's and of
math_tiers's) were Session 1 label/validation problems. Session 1 caches no longer exist and no lease call reused them.
MATH-500 and MBPP+ new problems are the X5 / X7 label problems (per-agent label runs only, never plan evaluation).

## (b) Serving setup, eval run vs new run

Same in all 18 runs: NVIDIA H100 95,830 MiB, driver 560.35.05, CUDA 12.6 (both VMs); vLLM 0.32.0+cu129 (same wheel) and
torch 2.13.0+cu129, Python 3.12.16; dtype auto -> bfloat16 (server logs); greedy decoding; per-request seed
crc32(task_id|node|sample) with no salt (AGENTQO_SEED_SALT set only in X4/X10); AGENTQO_VERIFIER=cautious; workers (K) 32
(h3_summary.json config); max_tokens per setting identical (run_config); no MPS during any of these runs (queue logs); the
prompt builders are the same for GSM8K/HotpotQA (lease check: prompt hash 1021bceca3949efc identical at 252a12bf and
c1bb8338; c1bb8338 -> 18b3d7a0 and aececaa1 -> 18b3d7a0 only add MBPP+ branches and CLI choices). Model revision: not
pinned (`revision=main` in every server log, no snapshot hash recorded); weights downloaded once per VM at lease start
(Coder on VM-B for X7 and separately on VM-A for X11). Servers: `vllm serve <model> --gpu-memory-utilization m
--max-model-len L` (lq.sh srv_launch); no other flag.

| setting | eval run | new run | differences |
|---|---|---|---|
| math_q15_7 | P2, VM-A, 11-16 13:25Z, 252a12bf; 7B 0.55 / 1.5B 0.25, len 8192 | X2, VM-A, 11-18 00:06Z, c1bb8338; 7B 0.55 / 1.5B 0.25, len 4096 | **max-model-len 8192 -> 4096**; commit; date |
| hotpot_q15_7 | P2, VM-A, 11-16; len 8192 | X2, VM-A, 11-18 00:34Z; len 8192 | commit; date |
| hotpot_iso_q15_7 | P2, VM-A, 11-16; len 8192 | X2, VM-A, 11-18 00:42Z; len 8192 | commit; date |
| math_tiers | P2b, VM-A, 11-16 13:51Z, 252a12bf; 14B 0.45 / 7B 0.30 / 1.5B 0.15, len 4096 | X9, VM-B, 11-18 14:00Z, 18b3d7a0; same mem/len | **VM-A -> VM-B** (other GPU, separately downloaded weights); commit; date |
| complex_q15_7 | P2c, VM-A, 11-16 15:37Z, 252a12bf; 0.55 / 0.25, len 4096 | X8, VM-A, 11-18 03:38Z (paused 04:14Z for X6, resumed 07:11Z from the cache), c1bb8338; same | commit; date; pause/resume |
| math_granite | P4, VM-B, 11-16 14:00Z, 252a12bf; 8B 0.55 / 2B 0.25, len 8192 | X2, VM-B, 11-18 00:07Z, c1bb8338; len 4096 | **max-model-len 8192 -> 4096**; commit; date |
| math_phi | P4b, VM-B, 11-16 15:07Z, 252a12bf; phi-4 0.55 / Phi-3.5-mini 0.25, len 8192 | X2, VM-B, 11-18 00:48Z, c1bb8338; len 4096 | **max-model-len 8192 -> 4096**; commit; date |
| math500_q15_7 | X5, VM-A, 11-18 ~01:22Z, c1bb8338; 7B 0.60 / 1.5B 0.20, len 8192 | X11a, VM-A, 11-18 14:35Z, 18b3d7a0; same | commit (MATH-500 path unchanged); calls identical to X5 label-run calls were cache hits |
| code_c15_7 | X7, VM-B, 11-18 04:25Z, aececaa1; Coder-7B 0.45 / Coder-1.5B 0.15, len 8192 | X11b, VM-A, 11-18 14:55Z, 18b3d7a0; same | **VM-B -> VM-A** (separate Coder downloads); **during X7 a third server (Qwen 7B, 0.30) on the same GPU served X6's plans (VM-A, 04:25-04:55Z)**; commit (CLI only) |

## (c) Same problems run twice

No problem is in both the eval and the new run of any setting. The lease did re-run the same plans on the same eval
problems in four replicates (greedy, fresh cache, same flags unless stated); agreement = share of problems with the same
outcome, per plan; shift = change of (plan - all-large) between the two runs, over the non-reference plans.

| pair | what differs | plans x problems | agreement per plan, min / median / max | all-large: agreement, accuracy change | plan - all-large shift: mean, sd, max abs (points) |
|---|---|---|---|---|---|
| math_q15_7 P2 vs X4 | nothing (VM-A, 8192) | 64 x 400 | 0.845 / 0.897 / 0.938 | 0.935, -1.50 | +1.27, 1.54, 5.25 |
| hotpot_q15_7 P2 vs X4 | nothing (VM-A, 8192) | 32 x 400 | 0.915 / 0.943 / 0.965 | 0.943, +2.25 | -2.58, 1.02, 5.50 |
| math_granite P4 vs X10r | nothing (VM-B, 8192) | 64 x 400 | 0.795 / 0.845 / 0.887 | 0.868, -2.25 | +2.19, 1.88, 6.25 |
| math_phi P4b vs X10r | nothing (VM-B, 8192) | 64 x 400 | 0.868 / 0.951 / 1.000 | 0.993, -0.25 | +0.11, 1.07, 3.50 |
| math_granite X10r vs X10 | len 8192 -> 4096 | 64 x 400 | 0.807 / 0.859 / 0.900 | 0.865, +1.00 | -1.10, 2.13, 6.50 |
| math_phi X10r vs X10 | **len 8192 -> 4096** | 64 x 400 | 0.757 / 0.900 / 0.995 | 0.990, +0.00 | **+4.12, 4.39, 12.50** |
| math_q15_7 all_small, eval: P2 vs X12 | len 8192 -> 4096 | 1 x 400 | 0.812 | - | all_small +1.75 |
| math_q15_7 all_small, new: X2 vs X12 | nothing (VM-A, 4096) | 1 x 719 | 0.836 | - | all_small +1.11 |
| math_granite all_small, eval: P4 vs X12 | VM-B 8192 -> VM-A 4096 | 1 x 400 | 0.860 | - | all_small -1.00 |
| math_granite all_small, new: X2 vs X12 | VM-B -> VM-A (4096) | 1 x 719 | 0.858 | - | all_small +0.83 |

Reading: with nothing changed, 5-20% of (plan, problem) outcomes flip between two greedy runs, all-large's accuracy moves
by up to 2.25 points, and every plan's difference to all-large moves together by 1-2.6 points on average (one shared
shift per run, since all plans are compared with the same all-large column). That is the size of tau (1.34). The
eval-vs-new comparison carries one such shift per setting on top of the problem change, and all 20 seeds of a setting
share it. Context length matters for Phi: 4096 raises the Phi plans by 4.05 points on average (47 of 64 up) while
all-large does not move, so X2 math_phi (4096) favours the cheap plans relative to P4b (8192) by about 4 points beyond
run-to-run noise. Granite shows no such shift beyond its run-to-run noise; Qwen has no 4096-vs-8192 plan-level replicate
(all_small only: +1.75 with the length change vs +1.11 without). The VM change (granite all_small) adds no disagreement
beyond run-to-run.

## Threats to validity (new-problem scoring)

1. **Unpinned model revisions.** Every server loaded `revision=main`; no snapshot hash was recorded. Within a VM the
   weights were downloaded once, so eval and new runs on the same VM used the same files. Across VMs (math_tiers: VM-A
   -> VM-B; code_c15_7: VM-B -> VM-A) the files were downloaded separately and identity cannot be verified. The granite
   all_small replicate across VMs shows no disagreement beyond run-to-run, but that covers one model pair only.
2. **max-model-len differs between eval (8192) and new (4096) runs** for math_q15_7, math_granite and math_phi. For Phi
   the change alone raises the plans by about 4 points relative to all-large (X10 vs X10r), which makes cheap picks look
   better on the new run; for Granite no shift beyond run-to-run; for Qwen only an all_small check exists.
3. **Co-located server during the code eval run.** X7 (code_c15_7 eval) ran on VM-B while a third server (Qwen 7B, 0.30)
   on the same GPU served X6's plans (04:25-04:55Z). Outputs are greedy, so this acts through batching and kernel
   nondeterminism, like threat 4, not through the requests.
4. **Run-to-run noise under greedy decoding.** Two runs with nothing changed flip 5-20% of (plan, problem) outcomes and
   move every plan's difference to all-large together by 1-2.6 points on average (up to 6.25 for one plan), the size
   of tau. Each setting's new run carries one such shift, shared by all 20 seeds, so seed-level intervals within a
   setting understate the uncertainty of any new-problem quantity, and the effective number of independent run shifts
   is the number of settings (9). Within-run quantities (bias_A, E6) are not affected.

# Before the tag prereg-liu-v1

Written 2026-12-29 (Chicago). No outcome on a real setting has been computed. Read so far from real data: token files (shape, and the prompt-rule check below), no predicted or measured latency of any new method.

## 1. Prompt-token rule for E1 (the registration's bracket)

Parents' outputs are inserted into the prompt **verbatim**, so the registration's adjusted-prompt rule applies.

- `agentqo/tasks/prompts.py:193` `build_prompt`, `:189` `_results_block`, `:168` `_text`, `:139` `_hotpot_prompt_base`; `agentqo/backends/vllm_http.py:344` and `:455` `_output_as_text`.
- "Parents" are every agent whose output text the prompt contains, found by calling `build_prompt` with marked outputs (`agentqo/latsim/budget.py`, `text_sources`). This is not always the workflow graph: a GSM8K step gets the planner and all earlier steps; the aggregator gets step 3 only; the isolated-HotpotQA verifier gets both hops and the aggregator.

Check on the probe plans' own token counts (node; tokens only): the rule's prompt length against the recorded one, for later agents whose inputs changed.

| setting | prompts | median error, tokens | 95th percentile | max | mean relative error |
|---|---|---|---|---|---|
| math_q15_7 | 4,449 | 0 | 1 | 4 | 0.1% |
| hotpot_q15_7 | 3,086 | 0 | 2 | 6 | 0.0% |
| hotpot_iso_q15_7 | 3,682 | 1 | 3 | 8 | 0.3% |
| math_tiers | 4,581 | 0 | 1 | 4 | 0.1% |
| complex_q15_7 | 5,129 | 0 | 1 | 4 | 0.1% |
| math_q3_14 | 4,209 | 0 | 1 | 3 | 0.1% |
| math_granite | 4,931 | 0 | 1 | 2 | 0.1% |
| **math_phi** | 4,992 | **11** | **37** | **122** | **3.5%** |

math_phi is worse, probably because its two models use different tokenizers, so an output's length changes when the other model reads it. The rule is used there as registered, without a correction.

## 2. Unit tests (toy cases; `tests/test_liu.py`)

Node, final code: **41 of 41 pass**.

| required test | result |
|---|---|
| (i) AQ-L with equal p95 and token cost returns frozen AgentQO's plans | pass (10 cases, 1 and 2 placements) |
| (ii) the cautious accuracy rule tends to the mean | pass |
| (iii) AQ-L's budget accounting equals frozen AgentQO's to the evaluation | pass (10 cases) |
| (iv) AgentQO-Enum orders like NSGA-II when it visits every plan | pass (2 and 3 tiers) |
| (v) latsim-B equals frozen latsim on the probe plans | pass, **on toys where an agent's output length depends only on its own tier; see 3** |

Repository suite on the node: every other test passes except `tests/test_cache.py::test_thread_pool_speedup` (12x speed-up against a required 15x, also when run alone; it times the labeler, which this work does not use). Six tests of `tests/test_v2_driver.py` failed at first because `python` was not on the node's PATH; all pass with it there.

## 3. One point to read: test (v) and the registered text

The registered text gives a small-tier agent the tokens of **all-small**, always. On real data an upgraded agent changes what later agents write. So for a single-upgrade plan, which is itself a probe, latsim-B takes the later agents' output lengths from all-small and not from that probe's own run. On real data latsim-B therefore equals frozen latsim exactly on all-small only. The text is implemented as written. This can only withhold information from latsim-B. E1 also reports the primary pairs without the probe plans.

## 4. Choices the text leaves open

Listed with whom each favors in fairness log 218.

## 5. Estimated node time

Synthetic tables of the same sizes, one thread; 44 jobs at a time on 48 cores.

| experiment | CPU hours | node hours |
|---|---|---|
| E1 | under 0.5 | under 0.1 |
| E2 | under 0.5 | under 0.1 |
| E3 | about 1 | under 0.1 |
| E4 | under 0.2 | under 0.1 |
| E5 | about 1 | under 0.1 |
| E6, D1, D3, D4, D5 | under 0.1 | under 0.1 |
| E7 | about 8 | about 0.3 |
| D2 | about 0.5 | under 0.1 |
| total | about 12 | about 1 |

# First 10 held-out questions

Rerun on 2026-12-16 from `heldout-round-inputs` (code under `retriever/` at 4663372), after a new Jina key was saved for `s.jina.ai` and `r.jina.ai`, with this command:
`uv run python evals/dump_round_inputs.py --questions evals/heldout_questions.jsonl --out evals/round_inputs/heldout --ids gen-001 gen-004 gen-005 gen-006 gen-007 gen-008 gen-009 gen-013 gen-014 gen-020`.
The keys were placeholder variables; the proxy added the real ones. No model was called: each dump's `model_called` is 1, the one round 1 request that the script's in-process stand-in transport recorded and refused (HTTP 418), so the request never left the process.

- **The first run (commit b268291) stopped**: Jina search returned `402 Payment Required` (`InsufficientBalanceError`) on 20 of 20 calls, in 10 of 10 questions. Those dumps have been replaced.
- **Jina search, rerun:** no errors. It returned 26 results and was in 10 of 10 questions.
- **Wikipedia search: 7 of 20 calls failed** (5 of 10 questions: gen-001, gen-004, gen-007, gen-008, gen-020) with `429 Too Many Requests`. Of the calls that did succeed, 8 took 24 to 30 s instead of under 1 s. Wikipedia gave results for 7 of 10 questions (12 results).
- **Exa and Tavily:** no errors (45 and 37 results, 10 of 10 questions each).
- **Pages:** 87 in all: 66 read, 10 not needed, 8 blocked by the site (`HTTP 403`), 2 duplicates, 1 too short (0 characters).
- **One crash:** the first rerun of all 10 ended with exit code 139 (a segfault) after gen-001, 004, 005 and 006 were written. Rerunning the other 6 (with `-X faulthandler`) went through with exit 0, so the crash did not happen again.

## The script's summary (copied from `evals/round_inputs/heldout/summary.md`)


| id | category | input tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2491 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 8.1 |
| gen-004 | near_miss | 2581 | 4 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 8.0 |
| gen-005 | false_premise | 2355 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 35.6 |
| gen-006 | explain | 2274 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 28.0 |
| gen-007 | unanswerable | 2537 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 12.4 |
| gen-008 | document | 2385 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 6.9 |
| gen-009 | comparison | 2622 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.4 |
| gen-013 | table | 3130 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 33.8 |
| gen-014 | recent | 2582 | 7 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 0 | 6.1 |
| gen-020 | multi_hop | 2892 | 8 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 1 | 5.4 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 5.
Input tokens: min 2274, median 2559, max 3130 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Search calls a question: min 8, median 8, max 8.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 2622 | 2622 | 2622 |
| document | 1 | 2385 | 2385 | 2385 |
| explain | 1 | 2274 | 2274 | 2274 |
| false_premise | 1 | 2355 | 2355 | 2355 |
| long_tail | 1 | 2491 | 2491 | 2491 |
| multi_hop | 1 | 2892 | 2892 | 2892 |
| near_miss | 1 | 2581 | 2581 | 2581 |
| recent | 1 | 2582 | 2582 | 2582 |
| table | 1 | 3130 | 3130 | 3130 |
| unanswerable | 1 | 2537 | 2537 | 2537 |

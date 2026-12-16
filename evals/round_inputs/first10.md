# First 10 held-out questions: stopped here

Run on 2026-12-16 from `heldout-round-inputs` at 4663372 (code under `retriever/` the same as `discovery-fixes` f3547d7), with this command:
`uv run python evals/dump_round_inputs.py --questions evals/heldout_questions.jsonl --out evals/round_inputs/heldout --ids gen-001 gen-004 gen-005 gen-006 gen-007 gen-008 gen-009 gen-013 gen-014 gen-020`.
The keys were placeholder variables; the proxy added the real ones. No model was called: each dump's `model_called` is 1, the one round 1 request that the script's in-process stand-in transport recorded and refused (HTTP 418), so the request never left the process.

**Why the run stopped before steps 5 and 6:** one provider, Jina, failed on every question.

- **Jina search: 20 of 20 calls failed** (2 a question, 10 of 10 questions) with `402 Payment Required`.
  One request to `https://s.jina.ai/?q=test` returned this body: `InsufficientBalanceError: Account balance not enough to run this query, please recharge.` (status 40203).
  So the proxy applied the key, because Jina named the account, but the account has no balance. This is a billing problem, not a missing key.
- **Wikipedia search: 15 of 20 calls failed** (8 of 10 questions) with `429 Too Many Requests` on `en.wikipedia.org/w/api.php`. Wikipedia returned results for only 3 of 10 questions (10 results in all).
- Exa and Tavily worked on every question: Exa returned 60 results (10 of 10 questions) and Tavily 50 (10 of 10).
- Page reading looks normal: of 89 pages, 69 were read, 10 were not needed, 9 were blocked by the site (8 `HTTP 403`, 1 `HTTP 401`) and 1 was a duplicate. No blocked hosts or proxy refusals.

Before you run the rest: top up the Jina account, or drop `jina` from the search providers for these runs. The Wikipedia 429s need a slower rate or a retry, or the round inputs will be missing Wikipedia for most questions.
These 10 dumps were made with Jina failing; rerun them without `--skip-existing` once that is fixed.

## The script's summary (copied from `evals/round_inputs/heldout/summary.md`)


| id | category | input tokens | pages read | pages tried | passages | search calls | by provider | errors | seconds |
|---|---|---|---|---|---|---|---|---|---|
| gen-001 | long_tail | 2251 | 5 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 16.3 |
| gen-004 | near_miss | 2361 | 5 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 2 | 15.6 |
| gen-005 | false_premise | 2533 | 6 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 4.2 |
| gen-006 | explain | 2290 | 6 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 3.2 |
| gen-007 | unanswerable | 2518 | 9 | 9 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 6.2 |
| gen-008 | document | 2465 | 7 | 7 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 6.1 |
| gen-009 | comparison | 2674 | 8 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 7.3 |
| gen-013 | table | 2812 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 7.8 |
| gen-014 | recent | 2497 | 8 | 8 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 3 | 4.7 |
| gen-020 | multi_hop | 2918 | 7 | 10 | 8 | 8 | exa 2, jina 2, tavily 2, wikipedia 2 | 4 | 4.8 |

Questions: 10; with a round 1 prompt: 10; with errors or warnings: 10.
Input tokens: min 2251, median 2507.5, max 2918 (tokenizer of openai/gpt-oss-120b (system and user texts, no chat template)).
Search calls a question: min 8, median 8, max 8.

| category | questions | min | median | max |
|---|---|---|---|---|
| comparison | 1 | 2674 | 2674 | 2674 |
| document | 1 | 2465 | 2465 | 2465 |
| explain | 1 | 2290 | 2290 | 2290 |
| false_premise | 1 | 2533 | 2533 | 2533 |
| long_tail | 1 | 2251 | 2251 | 2251 |
| multi_hop | 1 | 2918 | 2918 | 2918 |
| near_miss | 1 | 2361 | 2361 | 2361 |
| recent | 1 | 2497 | 2497 | 2497 |
| table | 1 | 2812 | 2812 | 2812 |
| unanswerable | 1 | 2518 | 2518 | 2518 |

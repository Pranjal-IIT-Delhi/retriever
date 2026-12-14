# Baseline runs, 2026-12-13

The saved results and model-call logs of the baseline (ROADMAP, Phase 1): Qwen3-4B Q4_K_M on 4 CPU
cores (llama.cpp), web search through SearXNG with DuckDuckGo only, quick depth, plan mode, HHEM
answer check.

| File | What |
|---|---|
| `web30.json` | the 30 standard questions (`evals/questions.jsonl`): one row per question, with the answer's Markdown |
| `unanswerable.json` | the 10 questions with no true answer |
| `simpleqa.json` | 17 of the 20 SimpleQA questions |
| `*.llm.jsonl.gz` | every model call of those runs: prompt (passages included) and reply |
| `*.review.jsonl` | the answers the short-answer grader (2026-12-14) could not decide: a person fills in `correct` and appends them to `evals/answer_reviews.jsonl` |
| `trace.md` | where each wrong SimpleQA answer was lost (`evals/trace_losses.py`), with the cause of each |

Phases 6 and 7 are validated offline on these files: where each answer was lost (search, pages,
passages, extraction, check), and how the citation matcher does on the saved drafts, with no new
run of the main model.

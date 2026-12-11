# retriever

**A research agent where every sentence links to the exact quote that backs it, and the quote is checked before you see it.** It runs on a small local model.

Ask a question. retriever searches the web, reads the pages, and writes a short, structured answer. Every statement carries a citation that opens the source **scrolled to the supporting sentence and highlighted**. A claim whose quote cannot be found on the page is dropped, so nothing reaches the answer unverified.

```
retriever "How does a Bloom filter work, and why can it give false positives?"
```

---

## Why

Most research agents cite a page and hope the page says what the model wrote. retriever enforces it in code:

1. **The model must quote.** For every fact it extracts, the model copies the exact words from the source.
2. **The quote is checked.** Code finds that quote in the downloaded page (fuzzy match ≥ 90/100). No match, no claim.
3. **Optionally, support is checked.** With the `verify` extra, [MiniCheck](https://github.com/Liyan06/MiniCheck) checks that the quote actually *supports* the claim, not just that it exists.
4. **Citations point at the quote.** Links use [text fragments](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Fragment/Text_fragments) (`#:~:text=`) so the browser highlights the sentence. PDF citations open the right page.

It also answers in a format built for understanding:

- **The answer comes first**, in at most 25 words.
- **The model picks the format that fits the question**: a comparison table, numbered steps, pros and cons, key figures with units and dates, a worked example.
- **Single-source points are marked** `(1 source)`, so you can see how solid each one is.
- **Extra depth, definitions and the evidence list are collapsed**, so the answer stays short.

## How it works

```
question
  │
  ├─ Scout      one web search on the raw question (no model call)
  ├─ Plan       the model decides how to split the research: often one sub-question,
  │             one per item when comparing, with dependencies when one needs another.
  │             It asks you a clarifying question only if the request is ambiguous.
  ├─ Research   independent sub-questions run in parallel:
  │               search (all providers at once) → fetch pages (parallel)
  │               → split into passages → BM25 → optional reranker → top 8 passages
  │               → the model extracts claims + exact quotes → code verifies the quotes
  ├─ Review     the model reads the verified facts and decides: done, or which follow-ups to run
  ├─ Write      the model arranges verified facts into answer blocks (citing fact ids)
  └─ Render     code drops anything uncited and renders Markdown with highlight links
```

There are no keyword rules deciding whether a question is "simple" or "deep". A plan with one sub-question *is* the fast path. Budgets (`MAX_LLM_CALLS`, `MAX_SUBQUESTIONS`, ...) only stop runaway runs.

Pages are read in full **by code**, not by the model: only the best ~1,000 words of passages per sub-question are sent to the model, which keeps token use low enough for a 7B model.

## Quick start

Requires Python 3.12+ and [uv](https://github.com/astral-sh/uv).

```bash
git clone https://github.com/Pranjal-IIT-Delhi/retriever
cd retriever
uv sync
cp .env.example .env   # then point it at your model
```

With [Ollama](https://ollama.com) (the default settings):

```bash
ollama pull qwen2.5:7b-instruct
uv run retriever "Compare LFP and NMC battery chemistries on cycle life and energy density"
```

Any OpenAI-compatible server works (vLLM, llama.cpp, LM Studio, OpenRouter, OpenAI): set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` in `.env`.

```bash
uv run retriever                     # interactive mode
uv run retriever "question" -o answer.md
uv run retriever "question" --json   # full report: plan, findings, verified claims, stats
```

Optional extras:

```bash
uv sync --extra rerank   # cross-encoder reranking of passages
uv sync --extra verify   # MiniCheck support checking
```

### From Python

```python
import asyncio
from retriever import research

report = asyncio.run(research("Why is the sky blue?"))
print(report.markdown)
for claim in report.claims:
    print(claim.id, claim.claim, "|", claim.quote, "|", claim.url)
```

## Configuration

All settings are environment variables (or `.env`); see [`.env.example`](.env.example) and [`retriever/config.py`](retriever/config.py).

| Setting | Default | What it does |
|---|---|---|
| `LLM_CONCURRENCY` | 4 | Model calls in flight at once (raise for vLLM) |
| `EXA_API_KEY`, `TAVILY_API_KEY`, `JINA_API_KEY`, `SEARXNG_URL` | empty | Extra search providers, queried in parallel with DuckDuckGo |
| `PAGES_PER_SUBQUESTION` | 5 | Pages read per sub-question |
| `PASSAGES_PER_SUBQUESTION` | 8 | Passages shown to the model per sub-question |
| `QUOTE_MATCH_THRESHOLD` | 90 | How closely a quote must match the page (0-100) |
| `SUPPORT_CHECK` | auto | `minicheck`, `llm`, `off`, or `auto` (MiniCheck if installed) |
| `READER_FALLBACK` | jina | Retry pages that fail locally via Jina Reader, or `none` |
| `MAX_LLM_CALLS` | 60 | Hard budget per question (2 calls are always kept for writing the answer) |

## Measuring quality

`evals/` holds 30 questions (facts, comparisons, explanations, how-tos, open questions) and a script that reports:

- **verified ratio**: the share of extracted claims whose quotes were found in the source
- **correct**: whether the direct answer contains the expected fact
- **understood**: whether a reader model, given *only* the rendered answer, can state the fact
- answer length, readability, tokens, model calls and time

```bash
uv run --extra evals python evals/run_evals.py
```

## Project layout

```
retriever/
  config.py     settings and budgets
  context.py    per-run state: budget, caches, verified claims
  llm.py        async OpenAI-compatible client with validated JSON output and repair
  search.py     parallel multi-provider search
  fetch.py      page download; HTML via trafilatura, PDF via pypdfium2
  evidence.py   passage splitting, BM25, optional reranking, diversity
  verify.py     quote matching and optional support checking
  planner.py    scout search + model-made research plan
  executor.py   runs sub-questions in parallel; extract → verify
  reviewer.py   decides whether to stop or research follow-ups
  writer.py     answer blocks; code drops anything not backed by a verified fact
  render.py     Markdown with highlight links
  pipeline.py   the run, end to end
  cli.py        command line
evals/          question set and evaluation script
tests/          offline tests (no network, no model needed)
```

## Development

```bash
uv run pytest
```

The tests use a fake model and fake web, so they run offline in about a second.

## Credits

retriever adapts ideas from [open_deep_research](https://github.com/langchain-ai/open_deep_research) (MIT), [GPT Researcher](https://github.com/assafelovic/gpt-researcher) (Apache-2.0) and [STORM](https://github.com/stanford-oval/storm) (MIT); see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). It builds on [trafilatura](https://github.com/adbar/trafilatura), [pypdfium2](https://github.com/pypdfium2-team/pypdfium2), [bm25s](https://github.com/xhluca/bm25s), [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) and [ddgs](https://github.com/deedy5/ddgs).

## License

MIT. See [LICENSE](LICENSE).

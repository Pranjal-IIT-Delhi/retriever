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
4. **The answer is checked against its quotes, without a model call.** A small local model, [HHEM-2.1-Open](https://huggingface.co/vectara/hallucination_evaluation_model), judges each sentence of the written answer against the question and the quotes it cites; one that adds a number, date or conclusion the quotes do not state is removed, and the answer says how many were removed. Sentences copied from a quote skip the check, and calculated numbers are checked by code. On RAGTruth it matched the language-model check it replaced (see docs/history.md). If it cannot run, the answer says "not checked".
5. **Citations point at the quote.** Links use [text fragments](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Fragment/Text_fragments) (`#:~:text=`) so the browser highlights the sentence. PDF citations open the right page.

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
  │               search (all providers at once) → a small reranker picks the pages
  │               → fetch pages (parallel) → split into passages (table rows keep their header)
  │               → BM25 + meaning (fused) → the reranker again → top 8
  │               → the model extracts claims + exact quotes → code verifies the quotes
  ├─ Review     the model reads the verified facts and decides: done, or which follow-ups to run
  ├─ Write      the model arranges verified facts into answer blocks (citing fact ids);
  │             a number it must derive (a year gap, a unit conversion) it writes as a
  │             calculation, which code works out and shows ("calculated: 2011 − 1969 = 42")
  ├─ Check      the model judges whether each statement follows from the quotes it cites
  └─ Render     code drops anything uncited and renders Markdown with highlight links
```

That is plan mode (`RETRIEVER_MODE=plan`). The default is rounds mode: no planner, extraction or review call. Code searches the question as written and its keyword query, reads the pages and picks passages; one model call a round cites the sentences it relies on (each passage's sentences are numbered; `round_citations=quote` makes it copy the words instead), writes or extends the answer and asks follow-up questions, which code researches for the next round. When a site blocked us, the model also sees a short numbered list of those sites (no list when none did) and can point the reader to one for what the answer lacks; the answer then lists it under "Read more", with a note that the site blocked us. Quotes are checked and the answer is checked the same way in both modes.

There are no keyword rules deciding whether a question is "simple" or "deep". A plan with one sub-question *is* the fast path. Budgets (set by `--budget`) only stop runaway runs; search always reads the same amount.

Pages are read in full **by code**, not by the model: only the best ~1,000 words of passages per sub-question are sent to the model, which keeps token use low enough for a 7B model.

## Install

You need two things: a language model and retriever itself.

**1. A model.** The simplest is [Ollama](https://ollama.com), which is free and runs on your computer:

```bash
ollama pull qwen2.5:7b-instruct
```

(The model is a separate ~4.7 GB download. Prefer a hosted model? Skip this step and run `retriever setup` after installing.)

**2. retriever** (about 150 MB, needs [uv](https://docs.astral.sh/uv/)):

```bash
uv tool install git+https://github.com/Pranjal-IIT-Delhi/retriever
```

No uv yet? Install it first with `curl -LsSf https://astral.sh/uv/install.sh | sh` (macOS, Linux) or `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"` (Windows). uv brings its own Python, so you do not need one installed.

That is all the setup. retriever finds Ollama, LM Studio, llama.cpp or vLLM running on your computer and uses the first chat model it offers. It searches the web for free without any key.

## Use

```bash
retriever "Compare LFP and NMC battery chemistries"   # answer in the terminal
retriever web                                          # the same in your browser
retriever                                              # the console: Enter opens the settings menu
```

| Command / flag | What it does |
|---|---|
| `-d quick` / `-d thorough` | Research less or more (default `standard`) |
| `-o answer.md` | Also save the answer as Markdown |
| `--json` | Print the full report: plan, findings, verified quotes, stats |
| `retriever add ~/notes` | Search this folder before the web (see below) |
| `--folder PATH` | Also search a folder for this question only |
| `--sources local` / `--sources web` | Only your folders / only the web (default: folders first, then the web) |
| `retriever` (no question) | The console: ask questions one after another. Press Enter on an empty line for a menu of your settings and question sets, moved through with the arrow keys; Enter opens a setting's choices below it and a pick is saved at once; the model row lists your server's models with their limits. The same changes can be typed, all plain words: `scraping on\|off\|auto`, `paid off`, `mock_llm on`, `budget large`, `set NAME VALUE`, `save`. `test` runs a question set from `evals/` with the live page grid and one report |
| `retriever config set NAME VALUE` | Change a setting in the config file (`retriever config` lists them, `get` and `unset` too) |
| `retriever setup` | Pick a hosted model, add a search key, set a default model budget |
| `retriever doctor` | Check the model, search and page reading, and say how to fix what fails |

## Fallback model (optional)

For what no source answers, retriever can ask a model of your choice once, with the question alone, and show its reply in a block of its own: "From an external model, not checked against a source". It is never cited and never counted as verified. Put it in `.env` (see `.env.example`):

```bash
RETRIEVER_FALLBACK_LLM_BASE_URL=https://api.openai.com/v1
RETRIEVER_FALLBACK_LLM_MODEL=gpt-4o-mini
RETRIEVER_FALLBACK_LLM_API_KEY=...
```

Turn it on or off with the menu's "model fallback" row (or `RETRIEVER_MODEL_FALLBACK=false`) without removing those lines.

## Follow-up questions

In the console (`retriever`) and the web page (`retriever web`), ask a follow-up the way you would
in a chat: "when was it built?", "shorter please", "and the other one?". One small model call
rewrites it to stand alone and decides whether it needs a new search; a shorter or reworded answer
comes from the facts already verified, with no search. Every statement is still cited from a source.
The model's input stays the same size however long the conversation runs. Type `new` (or press
"New conversation") to start over; `RETRIEVER_FOLLOW_UPS=false` makes every question stand alone.

## Your own files

```bash
retriever add                        # a picker: walk this computer's drives and folders, tick files or folders
retriever add ~/notes ~/papers       # or name them: folders, or single files
retriever folders                    # what is indexed
retriever remove ~/papers
retriever --sources local "What did we decide about the budget?"   # never search the web
```

- **Nothing is uploaded:** an added file or folder stays where it is; its text goes into a local index. In the console, type `add` for the picker (Up and Down move, Enter opens a folder, Space ticks, Left goes up; on Windows the drives are listed above each drive), `add PATH` (a file dropped onto the terminal gives its path), or use the menu's "your files" row, which also removes them.
- **Formats:** PDF, Word (.docx), Markdown, text, CSV and HTML. With `uv sync --extra formats` also PowerPoint, Excel (.xlsx, .xls) and EPUB (MarkItDown); with `uv sync --extra ocr` also scanned PDF pages and pictures (RapidOCR, on this computer).
- **Cross-check:** with `cross_check` on (the menu's row under `sources`), when your files answer, the question as you typed it is also searched on the web, and where a file and a web page disagree both quotes are shown side by side. Nothing from your files is sent. Hidden folders and build folders (such as `node_modules`) are skipped.
- **Files first:** each part of the question is looked up in your files; the web is searched only for what they do not answer. If the files answer only part of it, the web search covers just the missing part.
- **Found by meaning, not only by words:** a file that says "span" is found for a question about "wingspan". Search combines keywords (for exact names and codes) with a small local model (Model2Vec, about 30 MB, downloaded once from Hugging Face; it runs on your computer). Offline, or with `RETRIEVER_EMBEDDING_MODEL=""`, search uses keywords only.
- **Same checks:** quotes from files are checked against the file, and citations name the file and its page (PDF) or line (text and Markdown).
- **Kept up to date:** the index (one SQLite file next to the config file) re-reads only files that changed.
- **Privacy:** with a model on your computer and `--sources local`, nothing leaves your machine. With a hosted model, excerpts of your files are sent to it, and retriever says so. In the default mode, web searches are written by the model after it has read parts of your files, so they can contain names or numbers from them; that is what lets a fact from your files be looked up on the web ("which country is the city we were founded in?", where only your files name the city). With `RETRIEVER_FILE_PRIVACY=strict`, every web search is stripped of words the model saw in your files (unless you typed them yourself), so file details never reach a search engine; a search with too little left is not made, and such questions get no web answer for that part.

## Settings

Most people need none. The three that matter, via `retriever setup`; the address and key can also be environment variables, while the model is picked only in the console's menu (or `retriever config set llm_model NAME`) and `RETRIEVER_LLM_MODEL` in `.env` or the environment is ignored:

| Setting | Default | Example |
|---|---|---|
| `RETRIEVER_LLM_BASE_URL` | the local server it finds | `https://openrouter.ai/api/v1` |
| model (picked in the console's menu) | the first chat model offered | `qwen/qwen-2.5-72b-instruct` |
| `RETRIEVER_LLM_API_KEY` | none | your provider's key |

`RETRIEVER_BUDGET` (`small`, `standard`, `large`) sets every model budget at once; search reads the same amount at any budget. `RETRIEVER_WEB_SCRAPING` (`auto`, `on`, `off`) decides whether search may scrape search engines' result pages: `off` uses only search APIs with a key and Wikipedia; `on` scrapes first and keeps the APIs as the fallback. `RETRIEVER_PAID_SEARCH=false` never asks the search APIs that charge (exa, tavily, jina, brave). `RETRIEVER_MOCK_LLM=true` runs search only (the default while no model key is set and no model is picked; picking a model in the console's menu turns it off): pages are searched and read, passages chosen, and the model is never called. Any setting can also be changed in the console (Enter opens the menu, where a pick is saved at once; typed changes are kept with `save`) or with `retriever config set`. Every other setting is listed in [docs/configuration.md](docs/configuration.md).

## Optional upgrades

| Upgrade | Why | How |
|---|---|---|
| Brave Search key | Free search can be rate-limited when used heavily; an API key avoids that | Get a key at [brave.com/search/api](https://brave.com/search/api/) (check its current free allowance), then `retriever setup` |
| Your own SearXNG | Unlimited metasearch over Google, Bing and others, if you already run it | Enable the `json` format in its `settings.yml`, then set `RETRIEVER_SEARXNG_URL` |
| `verify` extra | MiniCheck checks that each quote *supports* its claim, not just that it exists | `uv tool install "retriever[verify] @ git+https://github.com/Pranjal-IIT-Delhi/retriever"` |
| `rerank` extra | The same reranker through sentence-transformers and PyTorch (the built-in ONNX one needs neither) | same, with `[rerank]`, and `RETRIEVER_RERANK=auto` |
| `browser` extra | Reads pages that only show text after running JavaScript | same, with `[browser]`, then `retriever setup` to fetch the headless browser |
| Framework mode (experimental) | `RETRIEVER_MODE=framework`: the model only classifies the question and writes; a small local reader (248 MB, downloaded on first use) fills the facts. Used 60% fewer tokens on the test folder's file questions but answered one of five worse; see docs/history.md | set `RETRIEVER_MODE=framework` |

The base install includes onnxruntime (about 74 MB, no PyTorch) for the answer check. Its model, HHEM-2.1-Open as ONNX (220 MB, from [pranjal278/hhem-2.1-open-onnx](https://huggingface.co/pranjal278/hhem-2.1-open-onnx)), is downloaded from Hugging Face on the first check; if it cannot be downloaded, answers are shown as not checked. The reranker that picks pages and passages, MS MARCO MiniLM-L6 as int8 ONNX (23 MB, from [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)), runs on the same onnxruntime; if it cannot be downloaded, pages and passages keep the search and keyword order. The `verify` and `rerank` extras pull in PyTorch (from several hundred MB to a few GB, depending on your platform); the `browser` extra adds about 450 MB.

### From Python

```python
import asyncio
from retriever import research

report = asyncio.run(research("Why is the sky blue?"))
print(report.markdown)
for claim in report.claims:
    print(claim.id, claim.claim, "|", claim.quote, "|", claim.url)
```

## Measuring quality

`evals/` holds 30 questions (facts, comparisons, explanations, how-tos, open questions) and a script that reports:

- **verified ratio**: the share of extracted claims whose quotes were found in the source
- **correct**: whether the direct answer contains the expected fact
- **understood**: whether a reader model, given *only* the rendered answer, can state the fact
- answer length, readability, tokens, model calls and time

```bash
uv run --extra evals python evals/run_evals.py --budget standard
```

Results are saved after every question; `--resume <results file>` continues an interrupted run. On a provider with a small rate limit (such as a free tier with 8,000 tokens per minute), start small and run one model call at a time:

```bash
uv run --extra evals python evals/run_evals.py --limit 5 --budget small --llm-concurrency 1
```

For your-files search, `evals/folder` holds the notes of a made-up company and `evals/folder_questions.jsonl` asks 10 questions about them: 4 answered by the files, 2 by the web only, and 4 that need both. Besides correctness, it reports **sources ok**: whether the facts came from where each question needs.

```bash
uv run --extra evals python evals/run_evals.py --questions evals/folder_questions.jsonl --folder evals/folder --budget small --llm-concurrency 1
```

Every run ends in the same report: each question gets one outcome (correct, incorrect, needs review, no answer, not graded, failed) and the counts come in that order, with the time, tokens and model calls per question; every other measure is in the results file. `--search-only` runs a set with no model call and reports whether a passage states the expected value (found, not found, no passages). The console runs the same sets: type `test` in `retriever`, pick a set, how many of its questions and whether they are random; a run that stops early is listed under resume in the same menu, and goes on without repeating a question. `older48` is the older 48 questions with expected answers (the web set and the SimpleQA sample), and `verified` the 141 questions whose answers were checked against their sources (`heldout` is the same 141 without answers). Every set runs with the console's settings: model, mode, budget, search APIs and sources.

## Project layout

```
retriever/
  config.py     settings, model budget presets, user config file
  endpoint.py   finds the model server and model
  context.py    per-run state: budget, caches, verified claims
  llm.py        async OpenAI-compatible client with validated JSON output and repair
  search.py     parallel multi-provider search (free search with backoff, Brave, SearXNG, ...)
  fetch.py      page download; HTML via trafilatura, PDF via pypdfium2, optional headless browser
  dates.py      when a page says it was published, shown to the model beside its passages
  evidence.py   passage splitting, BM25 + meaning ranking, reranking, diversity
  cross_encoder.py  the ONNX reranker for pages and passages (onnxruntime, no PyTorch)
  verify.py     quote matching and optional support checking
  local.py      your folders: file reading, the SQLite index, hybrid search
  semantic.py   search by meaning: passage vectors from a small static model (Model2Vec)
  privacy.py    keeps words seen in your files out of web searches
  planner.py    scout search + model-made research plan
  executor.py   runs sub-questions in parallel; extract → verify
  reviewer.py   decides whether to stop or research follow-ups
  writer.py     answer blocks; code drops anything not backed by a verified fact
  grounding.py  checks each answer sentence against the quotes it cites
  render.py     Markdown and HTML with highlight links
  pipeline.py   the run, end to end
  cli.py        command line
  repl.py       the console (`retriever` with no question): plain-word commands for settings
  menu.py       the console's arrow-key menu of settings and question sets
  settings_edit.py  settings by name: parse, check, save to the config file, tell where a value comes from
  suites.py     the question sets in evals/ run from the console (`test`), and the one report every run ends in
  web.py        local web page (`retriever web`), standard library only
  wizard.py     `retriever setup`
  doctor.py     `retriever doctor`
evals/          question set and evaluation script
tests/          offline tests (no network, no model needed)
```

## Development

```bash
git clone https://github.com/Pranjal-IIT-Delhi/retriever
cd retriever
uv sync
uv run pytest          # offline: fake model, search and web; about 15 seconds
uv run pytest --all    # also a 20,000-file folder and the evals with your real model
```

[tests/README.md](tests/README.md) explains the levels and how the measured claims in
[ROADMAP.md](ROADMAP.md) and [docs/history.md](docs/history.md) are checked as tests against eval results.

## Credits

retriever adapts ideas from [open_deep_research](https://github.com/langchain-ai/open_deep_research) (MIT), [GPT Researcher](https://github.com/assafelovic/gpt-researcher) (Apache-2.0) and [STORM](https://github.com/stanford-oval/storm) (MIT); see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). It builds on [trafilatura](https://github.com/adbar/trafilatura), [pypdfium2](https://github.com/pypdfium2-team/pypdfium2), [bm25s](https://github.com/xhluca/bm25s), [Model2Vec](https://github.com/MinishLab/model2vec), [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) and [ddgs](https://github.com/deedy5/ddgs).

## License

MIT. See [LICENSE](LICENSE).

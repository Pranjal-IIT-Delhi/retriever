# Roadmap

The plan and the rules behind it, kept so they survive between work sessions. Update it when a
phase finishes or a rule changes. Measurements and the reasons behind past decisions are in
[docs/history.md](docs/history.md).

## Goal

An ordinary research agent with one change: **live internet instead of RAG**, plus the step that
change needs. Language models keep growing (now trillions of parameters), and what a model
remembers can be wrong or out of date. So the agent reads current sources instead of answering
from memory. Reading live sources brings one new risk: the model may still answer from memory. So
**every statement is checked against the quote it cites**, in code, at the end.

That is all it does. It does not try to compete with general agents. The pipeline therefore has
two parts that must be made perfect, not just usable:

1. **Discovery:** find the page, and the passage in it, that answers the question.
2. **Citation:** tie each statement of the answer to the exact quotes that support it, and remove
   what no quote supports.

The agent researches unless the question plainly needs no source. When it cannot answer what was
asked, it says clearly what it answered instead, and why.

## Rules

1. **The main language model is not run until the pipeline is complete (Phase 8).** A real eval
   run takes 1.5 to 8.5 hours, and known gaps remain. Every phase until then is built and
   validated with fakes and unit tests: fake model, fake search, saved pages and saved runs.
   Small models inside the package may be run (HHEM, embedding, reranker, reader, classifiers).
   The main model (such as the 4B model) may not.
2. **Every fix, feature and measured claim has its test in `tests/`**, in the same change.
3. **No regex or word-overlap rule judges meaning.** Code checks only what code can check exactly
   (a quote is on the page, a number is in a quote, a calculation). Meaning is judged by a model
   trained for it (HHEM).
4. **Models propose; code and lookups decide.** Wherever a decision can be made by a lookup, a
   count or a trained checker, the main model's judgement alone is not trusted.
5. **Only checked quotes are citations.** A citation means code found the quote in the source.
6. **Prove before claiming.** No README claim without the numbers behind it. Never tune to look
   good; say plainly when something gets worse.
7. **No hard-coded routing.** The model decides how to split and how deep to research. Code
   enforces budgets and acts on results ("no verified fact was found"), never on guesses about
   the kind of question.
8. **Light install.** The package stays small; anything heavy is an optional extra.

## Phases

A phase is either done or not.

### 1. Measurement tools and baseline (done)

Token use per stage and a token budget in the run stats; the call-log summary
(`evals/summarize_llm_log.py`); run comparison (`evals/compare_runs.py`); question sets: 30
standard, 20 SimpleQA, 10 FRAMES, 10 with no true answer, 10 on a test folder.

Baseline, 2026-12-13 (Qwen3-4B on 4 CPU cores, SearXNG with DuckDuckGo, quick depth):

| Set | Correct | Tokens / question | Seconds |
|---|---|---|---|
| 30 standard | 28/28 (2 open questions) | 6,069 | 292 |
| No true answer (10) | 8/10 | 4,232 | 147 |
| SimpleQA (17 of 20) | 10/17 | 5,159 | 221 |

FRAMES, the folder questions and human-labelled citation precision are measured in Phase 8.

Graded again on 2026-12-14 with the short-answer grader (`evals/run_evals.py`: only the short
answer counts; dates and numbers are compared as values; "not attempted" is kept apart from
"incorrect"; what code cannot decide goes to a person once, in `evals/answer_reviews.jsonl`):
SimpleQA 10 correct, 4 incorrect, 3 not attempted; the 28 standard questions with an expected value
26 correct and 2 incorrect. All 6 incorrect answers wait for a person's decision
(`evals/baseline/2026-12-13/*.review.jsonl`).

### 2. Token savings (done)

Small repair calls for broken JSON, no hidden reasoning on mechanical steps, query cache,
passages already read for a similar question skipped, repeated facts merged. Its goal (30% fewer
tokens than commit 8389a80 with no loss in correctness) is measured in Phase 8.

### 3. Answer check against quotes (done)

Every statement of the answer is checked against the quotes it cites by HHEM-2.1-Open (local,
ONNX, no model call), with the question and the previous statement as context. Calculations are
done and checked by code (`calc`). What fails is removed. On RAGTruth it matched the
language-model check it replaced (78% balanced accuracy).

In the baseline it removed 42 of 158 statements:
- about 15 rightly (facts from memory);
- about 10 remarks about the sources ("The facts do not specify ...");
- about 13 that are true but cite the wrong quote. 9 of those pass against another quote of the
  same run.

The last two groups are citation problems, handled in Phase 7.

Since 2026-12-15 HHEM marks and no longer removes: the quote check is the gate (Phase 6 note,
"HHEM becomes a flag").

### 4. Live plan checklist (done)

The plan is shown as a checklist that is ticked off live, in the web page and the CLI, and saved
in the report.

### 5. Say what was answered instead (done)

When the answer is not about what was asked, a fixed sentence written by code says so. Each
check is validated with offline tests (`tests/unit/test_trust.py`).
- **Subject:** a subject not in Wikidata gets "No verified information about “zorbium” was
  found. Assumption: you may have meant zirconium." At a terminal it asks "Did you mean
  zirconium?" first.
- **Assumption:** what the question takes for granted is researched first and needs two
  independent sites supporting it (judged by HHEM); otherwise the question is not answered, and
  the sentence says why. Changed 2026-12-15: the question is researched either way, and the
  assumption is judged again against every verified quote before that decision (simpleqa-2904
  was never researched because the assumption's own search found nothing).
- **Single source:** a direct answer from one site starts "Only one source says this".
- **Unreliable sources:** satire, fiction and fan sites are never read.

Known limit: a made-up subject that shares a real name ("Westlandia") passes the subject check.

### 6. Discovery: find the page and the passage that answer (not done)

SimpleQA at 10/17 shows this is where answers are lost. Nobody knows yet at which step: search,
fetch, passage selection or extraction.

1. **Find where each answer was lost, from saved runs.** A script reads the saved results and
   call logs of the baseline runs (no new model run). For each wrong or empty answer, it finds
   the last step where the expected value was still present:
   - the search results;
   - the pages read;
   - the passages sent to the extractor;
   - the extracted facts;
   - the verified facts;
   - the answer.

   Done 2026-12-14 (`evals/trace_losses.py`, causes in `evals/baseline/2026-12-13/trace.md`). The
   log holds the quick search results but not the results of the planner's queries or the pages
   read, so those two stages wait for step 2. Of the 7 wrong SimpleQA answers: 4 were lost at
   search (2 of them had the answer in the quick search for the question as written, whose pages
   were never read; 2 got no search results at all), 1 at passage selection (2904: the numbered
   list was cut at row 7), 1 by the writer (411: the answer was among the verified facts), and 1
   was right but graded wrong (1721).
2. **Discovery fixtures.** For every eval question, the search results and page texts are saved
   once (network only, no model) with the answer sentence marked. An offline test then measures
   **passage recall**: whether a passage holding the answer reaches the extractor, for the
   queries recorded in the logs and for code-made queries. Every change to search, fetch or
   passage ranking is judged on this number, and none may lower it on any set.

   Tools done 2026-12-14 (`evals/discovery_fixtures.py`): `capture` saves the fixtures, `recall`
   measures passage recall offline for the logged queries, the question as written, and both.
   The fixtures themselves are not saved yet: capturing them needs one networked run of search
   and page reading (no model).

   Timing added 2026-12-14: a first capture took 1.5 to 4.5 minutes a question with no model
   call, and nothing recorded which step. Every run and capture now records each search per
   provider (with what it returned), each page's slot wait, download, text extraction, browser
   and reader fallback, passage choice and each model call (with its rate-limit wait), in
   `RunStats.timings`. `evals/timing_report.py` sums them: busy time per step against the wall
   clock, the slow providers, the slowest pages. Speed fixes are judged on these numbers, and
   none may lower passage recall.
3. **Fixes, chosen by what steps 1 and 2 show.** Candidates:
   - always also search the question as written (done 2026-12-14: the planned sub-questions also
     read the results of the question as written, which the scout search already fetched, so no
     new request; 841 and 2324 in the trace);
   - more search providers (done 2026-12-14: Wikipedia's own search is a provider, and a search
     whose configured providers find nothing or fail asks the free ones, Wikipedia and ddgs;
     2596 and 1715 in the trace got no search results at all);
   - free search (ddgs) only as a fallback beside enough web providers (done 2026-12-14: in a
     30-question run, questions spent 987 of 1,740 seconds waiting only on ddgs after the other
     providers had answered; replaying 48 saved questions without its results lost no page or
     passage with exa, tavily, jina and Wikipedia, while with exa alone it still added a page. So
     ddgs runs first only while fewer than 2 keyed web providers are working, and the fallback
     now also runs when every web search came back empty or failed, since Wikipedia alone nearly
     always returns something. `recall --providers` replays any subset of saved results);
   - read further when the first pages lack the answer;
   - pages and passages picked by a small cross-encoder run as ONNX, no PyTorch (built and made the
     default 2026-12-14; still to be measured on the saved fixtures, below). `evals/why_lost.py` on the timed SimpleQA fixtures (standard
     depth, both query sets) found 3 of 20 answers that missed the extractor: 1715's PDF was the
     8th merged search result, past the 5 pages read; 2876's passage ranked 17 of 45 candidates;
     2904's table row ranked 14 of 41, because a passage cut from the middle of a table has no
     header row. Now `page_rerank` (`onnx` or `fuse`) scores title, address and snippet of the
     first `page_rerank_candidates` merged results before the cut; `rerank=onnx` scores the
     passage candidates with the same model on onnxruntime (the `rerank` extra pulls PyTorch,
     several GB); `table_headers` (on) gives a passage that starts inside a table or list its
     heading and header row, for ranking and in the extractor's label, never as quotable text.
     `evals/rerank_bench.py` compares models on the fixtures (recall at each depth, seconds per
     question, file size); the default model is chosen and pinned from its numbers. Candidates,
     Apache-2.0 unless noted (size of the ONNX file; BEIR NDCG@10 over 17 sets as published on
     Jina's model card, so a vendor's numbers):

     | Model | Parameters | ONNX file | BEIR |
     |---|---|---|---|
     | ms-marco-MiniLM-L6-v2 | 22.7M | 91 MB, 23 MB int8 | 48.6 |
     | ms-marco-MiniLM-L12-v2 | 33.4M | 134 MB, 34 MB int8 | |
     | ms-marco-TinyBERT-L2-v2 | 4.4M | 18 MB, 4.5 MB int8 | |
     | jina-reranker-v1-tiny-en | 33.0M | 132 MB, 33 MB int8 | 48.5 |
     | jina-reranker-v1-turbo-en | 37.8M | 151 MB, 38 MB int8 | 49.6 |
     | mxbai-rerank-xsmall-v1 | 70.8M | 284 MB, 87 MB int8 | 48.8 |
     | mxbai-rerank-base-v1 | 184M | 738 MB, 244 MB int8 | 49.2 |
     | gte-reranker-modernbert-base | 150M | 599 MB, 151 MB int8 | |
     | bge-reranker-base (MIT) | 278M | 1.1 GB only | 47.9 |

     bge-reranker-v2-m3 (568M) has no ONNX export in its repository. gte-reranker-modernbert-base
     publishes BEIR 56.7 over 15 sets, on its own first stage, so not comparable with the column above.

     Speed, measured 2026-12-14 on 4 CPU cores (Xeon 2.3 GHz) with onnxruntime: each model's shape
     (layers, width, vocabulary) built with random weights, so the file sizes match the real exports
     and the timing is real but says nothing of accuracy. 60 passages of 224 tokens, the most one
     sub-question reranks:

     | Shape | fp32 | int8 |
     |---|---|---|
     | MiniLM-L6 | 0.89 s | 0.80 s |
     | jina-tiny | 0.83 s | 0.74 s |
     | jina-turbo | 1.15 s | 1.32 s |
     | mxbai-xsmall | 2.03 s | 1.83 s |
     | MiniLM-L12 | 2.21 s | 1.97 s |
     | gte-modernbert | 8.65 s | 6.24 s |

     First chosen (2026-12-14, without accuracy data): MiniLM-L6 as int8 (23 MB), for pages (the
     first 20 merged results, by title, address and snippet) and passages, as the fastest.

     Measured 2026-12-15 on the saved fixtures, on a 2-core PC (simpleqa-timed, 20 questions; query
     set "both"; answers reaching the extractor, today 17 of 20 at standard depth and 16 at quick):

     | Setup | standard | quick | lost at standard |
     |---|---|---|---|
     | today (no reranker) | 17 | 16 | 1715 (pages), 2876, 2904 |
     | table headers alone | 17 | | the same |
     | MiniLM-L6 int8, pages + passages | 17 | 16 | 1715, 2904, 464 (464 and 168 newly lost) |
     | jina-turbo int8, pages + passages | 19 | 18 | 1715 |

     web30 kept 28 of 28 with either. MiniLM fixed 2876 but lost 464 (and 168 at quick), so it gained
     nothing; jina-turbo fixed 2876 and 2904 and lost none. Chosen: jina-turbo-v1 int8 (38 MB). The
     cost on that PC was about 12 s per fixture question in the benchmark, which runs three query
     sets: about 3 s each time one sub-question chooses its pages and passages, nearly all of it the
     passage scoring (up to 60 candidates of about 250 tokens; the 20 page snippets take about 0.4 s).
     Batches are now sorted by length, so a short passage is not padded to a long one: the same
     scores in about 70% of the time. `rerank_candidates` scores only the best N of the BM25 and
     meaning candidates (30: about half the time, 20: about a third); its effect on answers is
     not measured yet. To measure, on the fixtures:
     `uv run python evals/rerank_bench.py evals/fixtures/simpleqa-timed --depths standard quick`.
     It reports today, headers alone, and jina-turbo for pages and passages with every candidate,
     the best 30 and the best 20, with the seconds a choice adds; the smallest count that keeps
     19 and 18 becomes the default;
   - pages that need JavaScript;
   - bot walls, copies of one page and slots that are not refilled (built 2026-12-15, not yet
     measured). Measured on the saved fixtures first: 8 SimpleQA and 14 web30 pages were bot walls
     of 233 to 670 characters ("Just a moment...", "Access Denied", "Performing security
     verification") that passed the 200-character rule and took a slot; on simpleqa-1715, 4 of the
     5 pages picked were walls. 4 of 20 SimpleQA and 4 of 28 web30 questions spent 2 to 3 of their
     5 slots on one page under several addresses (percent-encoding, http and https, doi.org and the
     publisher, `/seasons` and `/seasons/en/`). What changed (`retriever/pages.py`, `fetch.py`):
     - a page is a wall by facts, not by judging its meaning: a refusing HTTP status, Cloudflare's
       `cf-mitigated: challenge` header, or a short page whose text is a known interstitial;
     - one key per page: percent-decoded address without scheme, `www.`/`m.`, index page, trailing
       slash or tracking parameters; also the page's canonical address, the address it redirected
       to, and a fingerprint of its text;
     - a sub-question tries up to `page_candidates` results at once (15 at standard depth), and a
       wall, copy, short or failed page gives its slot to the next result. It stops when 5 good
       pages are in and every better-ranked result has finished, or after `page_budget_seconds`
       (10) with at least one good page. Every good page that arrived goes to passage selection;
     - a page that refused is read from another route, for the 5 best-ranked results only: the
       search provider's copy (Exa text, Tavily raw content), an open-access copy through OpenAlex,
       headless Chromium, the Jina Reader (both checked for walls too), or the Internet Archive.
       A site that blocked 2 pages is not asked again in that run. No CAPTCHA solving, rotating
       proxies or disguised browsers;
     - Wikipedia's search gets the question's keywords: a whole question ("What day, month, and
       year did ...") returned unrelated popular pages (Thunderbolts*, The Eras Tour) on 2026-12-15;
     - live page cards (5 a row, web page and terminal; `page_grid`), so the 10-30 s of reading
       shows what is happening;
     - fixtures now save each page's verdict (read, blocked, short, failed; why; which route),
       status, kept headers and final address, and the raw HTML beside them; `recall` replays the
       refill on them. `audit` counts verdicts, walls older fixtures kept as pages, slots spent on
       copies, and pages whose visible HTML holds the answer while the cleaned text does not
       (answers lost in cleaning).

     Found by the new unit tests: when a page and its copy finished together, the copy could keep
     the slot and the better-ranked original was called the duplicate; the better-ranked address
     now keeps it. Still to measure, on a PC with search keys (this cloud server gets no ddgs
     results and HTTP 429 from Wikipedia within minutes, so its numbers would not be
     representative): `capture` new fixtures, then `recall` against today's 19/20 and 28/28, and
     `audit` for the walls, copies and cleaning losses left.

     Measured 2026-12-15 on the saved fixtures (2-core PC, query set "both"): `audit` found 14 bot
     walls and 22 slots spent on copies in 13 of 20 SimpleQA questions, and 14 walls and 15 copy
     slots in 12 of 28 web30 questions. With the refill, search order alone ("today") read the
     answer's page on 20 of 20 SimpleQA questions at standard depth (19 before). web30 kept 28 of
     28. Worse: with jina-turbo, answers reaching the extractor fell from 19 to 18 at standard
     depth (2904 lost) and from 18 to 18 with 1715 now lost at pages at quick depth. Cause: the cut
     passed to `pick_pages` became `page_candidates` (15, 10 at quick), and it skipped the
     reranker whenever a search had that many results or fewer: 15 of 20 SimpleQA and 17 of 28
     web30 questions at standard depth, so pages were read in search order (1715's PDF was 8th of
     9). Fixed: the reranker orders the results whenever there are two or more. Not yet
     re-measured. `rerank_candidates` 20 kept the same answers as all candidates at both depths in
     2.2 s a choice instead of 4.5 s, so it is now the default, to be confirmed in the same rerun
     (back to 0 if 20 loses an answer that all candidates keep). Not changed: on 2904,
     `max_passages_per_source` (3) passed over the answer at passage rank 8 because Wikipedia
     already held ranks 4, 6 and 7; raising it is a trade against other sites and waits for its
     own measurement.

     The page cards, on the first runs on a PC (2026-12-15), showed four things the counters hid.
     Fixed, with unit tests: an `HTTP 202` challenge (degruyterbrill.com, 3 pages) and AWS WAF's
     challenge header now count as walls, and a site's blocked count is kept as each page is
     refused, so its pages already queued are not downloaded (they still try the other routes);
     a short page that only asks for JavaScript (scribd.com, 286 characters, kept as read) is not a
     page, and goes to the browser and the other routes; MediaWiki's other views of one article
     (`?action=raw`, `/w/index.php?title=`, printable) have the article's key (2904 read the raw
     wikitext beside the article); cards show a page under 1,000 characters in characters, not as
     "0k", and the route a rescued page came by. Not changed, waiting for numbers: how many pages
     one site may fill (4 Wikipedia and 6 na.gov.pk results on 2904), and how long a slow site
     ranked high may hold the others (na.gov.pk used the 10 s budget).

     simpleqa-2904 traced on a PC (2026-12-15): the answer is row 13 of a numbered table on a
     3,480-character Wikipedia page. It was lost twice: (1) the assumption check found no source
     for "a 13th Deputy Speaker existed" and the question was never researched; (2) when it was,
     the table was cut after row 9, the passage with rows 10-16 ranked 8th, behind three
     passages of the same page, and the per-site cap of 3 dropped it; the header given to it as
     context was the table's one-cell title row, not "| Order | Deputy Speaker | ... |". Done:
     - the question is researched whatever the assumption check found, and the assumption is
       judged again against every verified quote (Phase 5);
     - a table is a passage of its own, never merged with prose: whole up to
       `table_passage_words` (400), else windows of whole rows with one row shared, each with
       the real header row (the first with two or more cells filled) and the title row;
     - a page of `whole_page_words` (400) or fewer is one passage;
     - `rerank_query`: the cross-encoder can score against the sub-question alone (default still
       the sub-question with its queries, until measured).
     `rerank_bench` now runs each against today's defaults, with the words sent to the extractor
     per choice (the token cost), so a gain in answers is weighed against what it costs.
     `evals/answer_passage_bench.py` measures whether a small model can tell the passages that
     answer from the rest (the cross-encoder's own score, and the SQuAD 2.0 reader), labelled from
     the expected answers, with hand labels for "helps without answering" (ok). A model is used
     to accept or drop passages only if it keeps 95% of the answering passages with a balanced
     accuracy of 90% or more (plain accuracy is meaningless at 1 answer in 40 passages), on all
     passages and on tables; until then, at most as a signal to read further. Not measured yet:
     both need the fixtures, on a PC.

     2904 and 1715 still lost after that (2026-12-15, traced on a PC). Done, each with a unit test:
     - the short line above a table (its heading) starts the table's passage; alone it was a
       passage of its own, outranked the table and took a top slot. No heading is a passage alone;
     - BM25 reads an ordinal's number too, the same in queries and passages ("13th" also 13,
       "first" to "twentieth" as 1 to 20), and a lone digit is a word: "13th" did not match "| 13 |";
     - `diversify` gives slots left empty after the per-page cap and the copy filter to the next
       best passages (never a near copy): 1715 had filled 4 of 8;
     - a quote from table rows is checked as a sentence of its cells named by the header row, with
       the table's heading ("Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; ..."), by HHEM in
       the answer check and the assumption check (`row_sentence`; the reader still sees the row);
       quote matching ignores the `|` between cells. A run on 2904 had extracted the row and then
       verified "0 of 1" claims; with the default `support_check` (off without MiniCheck) only the
       quote match can drop a claim there, so the pipes are the likely cause (not re-run: no model);
     - the subject check takes a subject that is not in Wikidata, but has a run of 2 or more of its
       words at its start or end that is, as a description of that entity ("13th Deputy Speaker of
       the National Assembly of Pakistan": "National Assembly of Pakistan"), and adds no "No verified
       information" sentence; whether it exists is the assumption check's job. A one-word run is
       not enough ("Zorbium Corporation" is still not found although "corporation" is an item).
       Not tried live: Wikidata refused this cloud server.

     Measured on fixtures captured in the cloud on 2026-12-15 (`capture` with exa, tavily, jina,
     Wikipedia and ddgs, 20 SimpleQA questions; Wikipedia's search answered HTTP 429 to 49 of the 81
     queries and ddgs failed 6 times, so these fixtures hold fewer Wikipedia results than the PC's).
     `audit`: 287 pages read, 3 blocked, no wall kept as a page, 12 slots spent on copies in 9
     questions, the answer lost in cleaning on 4 pages (168, 2343, 72, 980). Answers reaching the
     extractor (query set "both", jina-turbo, best 20; words of the passages sent per choice), the
     code before (25c3f61) and after, on the same fixtures:

     | Code | Tables whole up to | standard | words | quick | words |
     |---|---|---|---|---|---|
     | before | 400 (default) | 18 (lost 1715, 2904) | 1,062 | 17 (1715, 2876, 2904) | 702 |
     | before | 150 | 19 (1715) | 1,047 | 18 (1715, 2876) | 686 |
     | after | 400 (default) | 19 (1715) | 1,146 | 18 (1715, 2876) | 778 |
     | after | 150 | 19 (1715) | 1,126 | 17 (1715, 2876, 2904) | 765 |

     The "before, 400" row matches the PC (18 of 20, 1715 and 2904 lost). The planner's logged
     queries alone kept 15 of 17 throughout (16 after, at quick depth). One change undone at a time
     (after, tables 400): without the heading joining its table 2904 is lost at both depths; without
     ordinal numbers it is lost at quick depth; without the slot fill no answer changes, and the
     words fall to 1,112 and 751. Worse, plainly: words sent rose 8% at standard depth and 11% at
     quick, about a third of it the slot fill, which gained no answer on these fixtures; the rest is
     2904's whole table (418 words) now chosen. Tables cut at 150 words lost 2904 at quick depth: the
     window with row 13 ranked 5th, behind three passages of the same page, and the cap of 3 per
     page kept it out with all 6 slots full. 1715 is still lost: its answer (a figure caption at the
     end of a 131-word PDF passage) ranks 27th of 37 hybrid candidates, outside `rerank_candidates`
     (20), and all 8 slots fill with better-ranked passages. Neither target is met yet: 1715 is not
     recovered, and the words sent are higher than before. `rerank_bench` now has rows for tables
     whole up to 150 and 400 words, to be run on the PC's fixtures.

     HHEM (the real model) on 2904's captured pages, the row naming the 13th Deputy Speaker, bare
     against as a sentence: for the assumption "There is a distinct 13th Deputy Speaker." Wikipedia
     0.24 to 0.74, na.gov.pk's print list 0.40 to 0.70, its content page 0.69 to 0.70, its list with
     a picture cell 0.56 to 0.47 (now below 0.5), another copy 0.40 to 0.40; so wikipedia.org and
     na.gov.pk both support it as sentences (2 sites, as `assumption_sources` asks), against
     na.gov.pk alone before. For the answer "Mohammad Nawaz Khokhar was the 13th Deputy Speaker of
     the National Assembly of Pakistan." every page scored 0.5 or more either way (Wikipedia 0.89
     and 0.88), so the answer check was not what dropped it. Leaving the picture cell out of the
     sentence made that page worse (the answer sentence against the row alone: 0.48 to 0.30), so it
     stays in; the sentence format was not tuned to these scores.

     Caption units, for 1715 (2026-12-15; the one idea kept from the list below). Built, with unit
     tests: a line starting `Figure`/`Fig.`/`Table`, a number and `:` or `.` (a layout marker, as a
     table's `|` is) is a passage of its own, ranked like any other (BM25, meaning, reranker,
     `diversify`); a chosen one reaches the extractor with up to `caption_context_words` (N) words
     of the text before it, never across a table row nor into a passage already chosen from the
     page, as the page's own text at its real offset. A page without a caption splits as before.
     The rule, fixed before any number was seen: N = 0 is the baseline and qualifies; among the N
     that lose no answer the baseline keeps (standard 19, quick 18) and send no more words (1,146
     and 778), the smallest that recovers 1715, else the smallest qualifying, which is 0 (off).
     Sweep on simpleqa-cloud (passages reaching the extractor per query set; words per choice):

     | Depth | N | logged | question | both | words | lost (both) |
     |---|---|---|---|---|---|---|
     | standard | 0 | 15 of 17 | 19 of 20 | 19 of 20 | 1,145.7 | 1715 |
     | standard | 30 | 15 of 17 | 19 of 20 | 19 of 20 | 1,145.2 | 1715 |
     | standard | 60 | 15 of 17 | 19 of 20 | 19 of 20 | 1,145.2 | 1715 |
     | standard | 100 | 15 of 17 | 19 of 20 | 19 of 20 | 1,145.2 | 1715 |
     | standard | 150 | 15 of 17 | 19 of 20 | 19 of 20 | 1,145.2 | 1715 |
     | quick | 0 | 16 of 17 | 18 of 20 | 18 of 20 | 777.9 | 1715, 2876 |
     | quick | 30 | 16 of 17 | 18 of 20 | 18 of 20 | 779.4 | 1715, 2876 |
     | quick | 60 | 16 of 17 | 18 of 20 | 18 of 20 | 779.4 | 1715, 2876 |
     | quick | 100 | 16 of 17 | 18 of 20 | 18 of 20 | 779.4 | 1715, 2876 |
     | quick | 150 | 16 of 17 | 18 of 20 | 18 of 20 | 779.4 | 1715, 2876 |

     No N recovered 1715, and every N above 0 sent 1.5 more words a choice at quick depth, so by
     the rule caption units stay off (`caption_context_words` 0). Why: of 52 caption units on the
     pages read at standard depth (40 at quick), none was chosen on any question, so N never
     mattered; the word changes come from captions cutting the prose around them differently.
     1715's caption, as a unit of its own, ranked 29th of 40 hybrid candidates for the query set
     "both" (26th for the question alone), still outside `rerank_candidates` (20): BM25 and meaning
     see "Figure 5" and little else of the question in it. 1715 is one question in 20, so even a
     recovery would have been weak evidence; none came.
     Validation on web30, questions N was not chosen on (fixtures captured in the cloud the same
     day; Jina's search refused all 130 of its queries with HTTP 402, the account's balance spent,
     and Wikipedia 66 with HTTP 429, so they hold exa, tavily and ddgs results): N = 0 keeps 28 of
     28 at both depths (1,118.0 words a choice at standard, 847.9 at quick), and so does N = 30
     with the same words: no caption was chosen there either. `rerank_bench` has rows for N = 0 and
     30, to check the choice on the PC's fixtures.
   - Diagnostics for the discovery-gaps report (2026-12-15; nothing in `retriever/` changed;
     [report](https://github.com/Pranjal-IIT-Delhi/retriever/blob/research/discovery-gaps/docs/research/discovery-gaps.md)),
     on simpleqa-cloud, query set "both":
     - Q1.1 holds: `fuse` adds `1/(60 + rank)`, rank from 0, over two lists 30 deep, so a passage
       in both scores at least 2/89 = 0.0225 and one in a single list at most 1/60 = 0.0167. All
       passages both rankers list come first; the cut to `rerank_candidates` (20) takes only them
       when there are 20 or more. That is 9 of 20 questions at both depths (`why_lost.py
       --both-sizes`); on 9 at standard and 7 at quick the cut leaves out every passage only one
       ranker listed.
     - 1715 (`why_lost.py --trace`, which now replays `measure`: pages through `read_pages`, the
       cross-encoder's query, `caption_context_words`). Ranks are 1 = best; "-": not in that top 30.

       | Depth | Caption units | Answer passage | BM25 | meaning | fused | cross-encoder, of the candidates | of all passages | tokens (query + passage) |
       |---|---|---|---|---|---|---|---|---|
       | standard | off | 131 words, caption at the end | 15 | - | 28 of 37 | 26 of 37 | 27 of 109 | 290 |
       | standard | 30 | the caption, 15 words | 22 | - | 30 of 40 | 33 of 40 | 48 of 125 | 125 |
       | quick | off | 131 words | 13 | - | 27 of 37 | 24 of 37 | 25 of 107 | 290 |
       | quick | 30 | the caption | 20 | - | 29 of 40 | 33 of 40 | 46 of 123 | 125 |

       No pair is near the cross-encoder's 512 tokens, so nothing is cut off the passage (report
       H1.c does not hold). The cross-encoder itself ranks the caption low, not only the cut.
     - `rerank_bench` row "caption units, 30 words before, all candidates" (every candidate
       scored), against the same run's rows at best 20:

       | Depth | Row | logged | both | words a choice | s a choice | lost (both) |
       |---|---|---|---|---|---|---|
       | standard | caption units off | 15 of 17 | 19 of 20 | 1,146 | 1.13 | 1715 |
       | standard | caption units, 30 | 15 of 17 | 19 of 20 | 1,145 | 1.06 | 1715 |
       | standard | caption units, 30, all candidates | 16 of 17 | 19 of 20 | 1,119 | 1.43 | 1715 |
       | quick | caption units off | 16 of 17 | 18 of 20 | 778 | 1.03 | 1715, 2876 |
       | quick | caption units, 30 | 16 of 17 | 18 of 20 | 779 | 1.03 | 1715, 2876 |
       | quick | caption units, 30, all candidates | 16 of 17 | 18 of 20 | 775 | 1.30 | 1715, 2876 |

       1715 does not reach the extractor even when every candidate is scored. The one question it
       gains is 2904 for the planner's queries alone ("logged", standard), a passage the cut had
       left out. Scoring all costs about 0.3 s a choice (27 % at standard).
     - The 4 answers lost in cleaning (`evals/cleaning_loss.py`). None changes an answer: all 4
       questions keep it through other pages at standard depth.

       | Question | Page | Where the answer is in the HTML | Cause |
       |---|---|---|---|
       | 168 | brainhealth.com | a plain `<p>` in the third of the article's sibling `rich-text-content` blocks (and in a hidden print copy) | other: trafilatura's main extractor takes the first element its body XPath matches (8 match; it kept the first block, 3,796 of the article body's 10,822 characters) |
       | 2343 | biographies.net | `<dd>` in `<aside class="bio-infobox">` | H2.d by tag: `aside` is deleted with its text |
       | 72 | decider.com | "Episode 7" in links to another show's recap (sidebar, footer) | H2.g: an audit artefact, the grader's "7" is not this question's answer |
       | 980 | a.osmarks.net (Wikipedia copy) | a link in a collapsed `navbox` table | H2.d: the navbox class matches trafilatura's discard XPath |

       Re-extracted with today's options, `include_images`, `favor_recall`, both, and `fast`: the
       answer is lost on all 4 pages in all 5, so no trafilatura option fixes any of them.
     - Next, by the rule set before these numbers (P1.2 if the cross-encoder ranks 1715's caption
       in its top 8 when it sees it, P1.4 if it ranks it low too): P1.4, the page title in front of
       each passage for ranking only, since the caption ranks 33rd of 40. Not built yet. Accept rule
       for P1.2 or P1.4, fixed before any of their numbers: on simpleqa-cloud (query set "both") no
       answer is lost that the baseline keeps (19 of 20 standard, 18 of 20 quick), web30-cloud stays
       28 of 28 at both depths, and words a choice are no more than the baseline's (1,146 standard,
       778 quick); recovering 1715 is preferred, not required. Seconds a choice are reported, not
       judged. No cleaning fix: the causes are a body choice inside trafilatura (168), an infobox and
       a navbox deleted as page furniture (2343, 980) and a false match in the audit (72). None
       costs an answer today.
   - P1.4, the page title in front of each passage for ranking only (setting `rank_with_title`,
     built off). BM25, meaning and the cross-encoder read `title`, then the table or list context,
     then the passage; the extractor gets the passage as before. Plan, written before any number:
     two setups, each judged by the accept rule above, on simpleqa-cloud and web30-cloud at
     standard and quick depth: (A) `rank_with_title` on, caption units off; (B) `rank_with_title`
     on, caption units at 30 words (the report's case for 1715: the caption unit gains the paper's
     title). If both pass, the one that recovers 1715; if that does not decide, A (one change
     fewer). If neither passes, the setting stays off. No other setup is tried, and nothing is
     tuned after the numbers.

     Result (`rerank_bench`, best 20, same run; query set "both"):

     | Fixtures | Depth | Setup | both | words a choice | s a choice | lost (both) |
     |---|---|---|---|---|---|---|
     | simpleqa-cloud | standard | baseline | 19 of 20 | 1,146 | 1.07 | 1715 |
     | simpleqa-cloud | standard | A: title | 19 of 20 | 1,132 | 1.11 | 1715 |
     | simpleqa-cloud | standard | B: title, caption units 30 | 19 of 20 | 1,129 | 1.09 | 1715 |
     | simpleqa-cloud | quick | baseline | 18 of 20 | 778 | 1.00 | 1715, 2876 |
     | simpleqa-cloud | quick | A: title | **17 of 20** | 773 | 1.02 | 1715, 2876, **2904** |
     | simpleqa-cloud | quick | B: title, caption units 30 | **17 of 20** | 773 | 1.01 | 1715, 2876, **2904** |
     | web30-cloud | standard | baseline | 28 of 28 | 1,118 | 0.97 | - |
     | web30-cloud | standard | A: title | 28 of 28 | 1,123 | 1.04 | - |
     | web30-cloud | standard | B: title, caption units 30 | 28 of 28 | 1,122 | 1.00 | - |
     | web30-cloud | quick | baseline | 28 of 28 | 848 | 0.90 | - |
     | web30-cloud | quick | A: title | 28 of 28 | 858 | 0.89 | - |
     | web30-cloud | quick | B: title, caption units 30 | 28 of 28 | 858 | 0.90 | - |

     Both setups fail the rule: each loses 2904 at quick depth, a question the baseline keeps,
     and neither recovers 1715. So `rank_with_title` stays off (default false); the setting and
     its two `rerank_bench` rows stay, to check on other fixtures. Why (`why_lost.py --trace`):
     - 1715: the title makes the caption rank worse at every step (caption units at 30,
       standard: BM25 22 to 26, fused 30 to 32, cross-encoder 33rd to 37th of 40 candidates).
       The passages it competes with are mostly the same paper's, and they gain the same words.
       The 131-word passage (caption units off) moves up in BM25 (15 to 13) and fusion (28 to
       24 of 39) but still misses the cut, and the cross-encoder ranks it 33rd of 39.
     - 2904 at quick depth: with the title, the answer passage drops out of the meaning top 30
       (28th to outside), so it leaves the block both rankers list and falls from 14th to 22nd
       after fusion, past the cut of 20, although the cross-encoder ranks it 4th of 39. The cut
       of Q1.1 again, not the cross-encoder.
   - An extractive reader as a ranker (diagnostic, nothing in `retriever/` changes). The rankers
     score how like the question a passage is; 1715's caption answers the question without being
     like it. A SQuAD 2.0 reader asks where in the passage the answer is. The reader is the one the
     repo has (`retriever/reader.py`, `reader_model` onnx-community/roberta-base-squad2-ONNX, file
     onnx/model_fp16.onnx); a passage's score is its best span's score over "no answer".
     Accept rule, written before any number: the reader as an extra ranker is worth building only
     if, at standard and quick depth on simpleqa-cloud (query set "both"), (a) every answer
     passage the baseline sends to the extractor would also be in the reader's top 8 or the
     baseline's 8, and (b) 1715's caption is in the reader's top 8, and (c) the seconds per
     question are reported (flagged if the reader adds more than 2 s a question). Every passage of
     the pages read is scored (through `read_pages`, as `measure` reads them), with caption units
     off and at 30 words. As written, (a) holds whenever the reader's passages are added to the
     baseline's 8 rather than put in their place; so the reader's top 8 alone is reported too,
     for information, not as part of the rule.

     Result (`evals/reader_rank.py`; the reader reads the question as written; ranks 1 = best, of
     every passage of the pages read; the cross-encoder scores the joined query, as a run does).
     Caption units off; with caption units at 30 words only 1715 changes much (below):

     | Question | standard: reader / hybrid / cross-encoder | quick: reader / hybrid / cross-encoder |
     |---|---|---|
     | 168 | 1 / 2 / 1 | 1 / 2 / 1 |
     | 1715 | 28 / 28 / 27 | 28 / 27 / 25 |
     | 1721 | 4 / 3 / 1 | 3 / 2 / 1 |
     | 2324 | 1 / 4 / 1 | 1 / 4 / 1 |
     | 2343 | 1 / 1 / 1 | 1 / 1 / 1 |
     | 2596 | 1 / 1 / 3 | 1 / 1 / 2 |
     | 2820 | 1 / 3 / 1 | 1 / 3 / 1 |
     | 2876 | 1 / 8 / 1 | 6 / 15 / 10 (the baseline loses it) |
     | 2904 | 3 / 8 / 3 | 3 / 14 / 5 |
     | 295 | 1 / 1 / 1 | 1 / 1 / 1 |
     | 3793 | 2 / 1 / 2 | 1 / 1 / 2 |
     | 3849 | 1 / 2 / 1 | 1 / 2 / 1 |
     | 411 | 4 / 2 / 2 | 4 / 2 / 2 |
     | 4223 | 1 / 1 / 1 | 1 / 1 / 1 |
     | 4300 | 2 / 1 / 1 | 1 / 1 / 1 |
     | 464 | **82** / 2 / 3 | **51** / 9 / 9 |
     | 72 | 5 / 1 / 1 | 5 / 1 / 1 |
     | 841 | 3 / 3 / 1 | 2 / 4 / 1 |
     | 941 | 6 / 4 / 1 | 4 / 3 / 1 |
     | 980 | 2 / 1 / 1 | 1 / 1 / 1 |

     - 1715 with caption units at 30 words: the reader ranks the caption **1st** of 125 passages
       (standard; hybrid 30th, cross-encoder 48th) and 1st of 123 (quick; hybrid 29th,
       cross-encoder 46th). With caption units off, the 131-word passage holding it is 28th by
       the reader too: the caption has to be a passage of its own for the reader to find it.
     - 464 is the one answer the reader misses: it does find "March 2012" in the passage, but
       scores it below "no answer" (-5.79) for a question that says "came into effect" where the
       passage says "entered into force".
     - Rule: (a) holds at both depths with either caption setting (as written; the reader's top 8
       alone holds the answer on 18 of the 19 questions the baseline answers at standard, 17 of 18
       at quick, all but 464). (b) holds only with caption units at 30 words (1st at both depths);
       with them off it fails (28th). (c) is flagged: the reader took 15.6 s a question at
       standard (14.6 with caption units) and 8.5 s at quick (9.1), about 0.17 s a passage over
       88 to 90 passages a question at standard and 48 to 49 at quick, on this container's CPU
       (fp16 weights, run on CPU). So with caption units on, (a) and (b) pass and the time is far
       over the 2 s flag. Reading only the fused candidates (31 a question on average at standard,
       5 to 51, from the --both-sizes table) would be about 5 s a question on average and 9 s at
       most by the same rate: an estimate, not measured.
     - Also seen, not part of the rule: at quick depth the reader's top 8 holds 2876's answer
       (6th), which the baseline loses.

   - **The offline replay dropped pages a run reads (fixed 2026-12-15; every fixture number above
     is affected).** `pages.first_good`, the replay of `read_pages`, passed a page's saved HTTP
     status to `wall_reason` even when the page had been read through another route (the search
     provider's copy, an archive) after the site refused, so it skipped the page as a wall. It did
     so for 45 of the 71 pages read that way on simpleqa-cloud and 85 of 110 on web30-cloud. A run
     keeps those pages. Now only their text is checked. Only the evals use `first_good`.
     - 1715 was lost by the replay, not by discovery: the answer is on academia.edu's page for the
       figure ("Figure 5 - from Semantic maps of causation ..."), read from the provider's copy
       after a 403; its passage ranks 4th in BM25, 9th fused and 6th by the cross-encoder, and
       reaches the extractor. The caption-unit sweep, P1.4 and the reader diagnostic above were
       measured against a loss a run does not have; their own numbers stand as measured, on the
       replay of the time.
     - Baseline again with the fixed replay (defaults; rerank_bench row "pages + passages, best
       20"; words a choice over the logged, question and both sets, as before): simpleqa-cloud
       "both" 20 of 20, 1,151 words a choice, 0.98 s; web30-cloud 28 of 28, 1,139 words, 0.81 s.
   - Discovery without the planner (TO DO step 2; offline, no model; fixed replay). Query set
     "question+keywords": the question as written plus the query code makes from it
     (`search.code_queries`: the question without the words it is framed with, `keyword_query`).
     The fixtures hold no search for the keyword queries (captured with the planner's queries
     only), so that set equals "question" until `capture --add-queries question+keywords` fills
     them in; `recall` counts such questions in its last column.

     | Fixtures | Providers | logged | question | both | question+keywords (keyword query not searched) |
     |---|---|---|---|---|---|
     | simpleqa-cloud | all | 15 of 17 | 20 of 20 | 20 of 20 | 20 of 20 |
     | simpleqa-cloud | without Jina | 15 of 17 | 19 of 20 | 20 of 20 | 19 of 20 |
     | web30-cloud | all (no Jina results saved) | 28 of 28 | 28 of 28 | 28 of 28 | 28 of 28 |

     Jina's account is out of credit, so "without Jina" is what a run gets today. There the
     question alone loses 464 at the pages step: for the question as written only Jina found an
     answer page (Wikipedia's KORUS FTA page; Wikipedia's own search, given the question's
     keywords, returned the page "Were"); the planner's rewordings ("When was the U.S.-South Korea
     trade agreement passed by Congress?") found it through Tavily and Wikipedia.

     The keyword queries captured (2026-12-15, `capture --add-queries question+keywords`, Exa,
     Tavily, Wikipedia and ddgs; Jina left out). Only searches the fixtures lacked and only pages
     never tried before; nothing saved was changed (checked against copies taken before). Saved:
     20 searches and 53 new pages on simpleqa-cloud (54 tried), 28 searches and 59 new pages on
     web30-cloud. Wikipedia answered HTTP 429 to a burst of searches, and a first run saved 12
     simpleqa searches without its results: capture now asks a failed provider again (30 s, then
     twice as long, 4 tries), never saves a search a provider failed, and records it to search
     again. Those 12 were searched again whole. In all, 62 searches were made for the 48 saved (12
     redone, 2 stopped before saving).

     | Fixtures | Providers | logged | question | both | question+keywords | words a choice: both sets / question+keywords | s a choice |
     |---|---|---|---|---|---|---|---|
     | simpleqa-cloud | all | 15 of 17 | 20 of 20 | 20 of 20 | 20 of 20 | 1,151 / 1,158 | 1.02 |
     | simpleqa-cloud | without Jina | 15 of 17 | 19 of 20 | 20 of 20 | **20 of 20** | | |
     | web30-cloud | all (no Jina results saved) | 28 of 28 | 28 of 28 | 28 of 28 | 28 of 28 | 1,139 / 1,117 | 0.85 |

     (Answers in the passages sent; words and seconds from `rerank_bench`'s default row, "words a
     choice: both sets" averaged over logged, question and both as before; seconds are a choice of
     pages and passages, the same work for any query set.) **The step-2 verdict: discovery holds
     without the planner**, with Jina and without it: "question+keywords" keeps every answer
     "both" keeps, on both sets, and loses none. 464 is recovered without Jina: Exa returned
     BBC's report of the pact coming into force (March 2012) for the keyword query. The keyword
     query costs 7 more words a choice on simpleqa-cloud and 22 fewer on web30-cloud.

     `keyword_query` fixed (TO DO step 5, queued here): a framing word with a contraction
     ("What's", "who'd") is dropped, and a word is split only at spaces, so "HTTP/2" and "5,730"
     stay whole (a negation, "didn't", and a name's possessive stay). Of the 48 questions, the
     query changes for 2: 1715 ("What's caption Figure 5 ..." → "caption Figure 5 ...") and
     cmp-http3 ("... HTTP 2 HTTP 3" → "... HTTP/2 HTTP/3"). `recall` after the fix: unchanged,
     20 of 20 (with and without Jina) and 28 of 28, but with those 2 new queries not in the
     fixtures, so the 2 questions count on the question alone: a floor until they are captured.
     Captured 2026-12-15 (Exa, Tavily, Wikipedia and ddgs; 2 searches, 3 and 2 new pages read,
     nothing saved before changed; Wikipedia answered 429 once and the retry was saved). Now
     every question's queries are in the fixtures, and `recall` for question+keywords is
     unchanged: answer in search results 19 of 20 and 27 of 28; in passages to the extractor
     20 of 20 (with and without Jina) and 28 of 28. Both new queries find the answer
     themselves: 1715's brings back the academia.edu page of Figure 5's caption (Tavily), and
     cmp-http3's six results all state QUIC.

   - Statement-to-passage benchmark (TO DO step 3; rules written 2026-12-15, before any score).
     In the new design the round's model call cites passage ids, not quotes, so code must judge a
     statement against a whole cited passage. `evals/statement_bench.py` measures that with
     HHEM-2.1-Open, built the way the answer check was validated on RAGTruth
     (`answer_check_ragtruth.py`: same loader, same metrics, threshold 0.5 fixed, AUROC beside it).
     - Questions: the 20 of simpleqa-cloud and the 15 `fact-*` of web30-cloud.
     - Passages, chosen by code, then read by hand: `select_passages` with the defaults on the
       "both" query set (fixed replay).
       - The answer passage is the first passage sent that states the expected answer
         (`answer_match.states`, a value match) and, read by hand, supports it. Only 72 needed
         the hand check: its first match was a footnote "Note 7", so its episode table is taken.
       - The wrong passage is chosen from up to 10 candidates that do not state the answer: those
         sent first, then the next by hybrid rank that were not sent (in 10 web30 questions
         every passage sent states it). It is the first that, read by hand with its page title
         (the title is in the premise), supports no part of the answer. Candidates skipped for
         this: a table of contents with the date; the day without the year (2596); arithmetic
         that gives the year (the Eiffel Tower's "twenty-one months later"); a title that names
         the answer (Austen, Everest, Challenger Deep).
       - Table sets: for each question with another table passage (sent or not) that states the
         answer in a row, the first by rank that, read by hand, supports it gets S1, S2 and U1 of
         its own, written in the row's words (14 questions; none for Canberra, where the row
         says Canberra is the capital of the territory, nor for 4300, whose answer is in prose).
         A passage counts as a table when at least one of its lines becomes a row sentence.
     - Four cases a question, written by hand (by the assistant, not by the project's model)
       into `evals/statement_cases.jsonl` before HHEM is run on any of them:
       - S1, supported, close wording: one sentence giving the answer, in the passage's words;
       - S2, supported paraphrase: the same fact in other words and order;
       - U1, near miss: S1 with a wrong value on the right subject; a wrong date or number when
         the answer is one, otherwise another name of the same kind;
       - U2, wrong citation: S1, true, citing the wrong passage.
     - The premise is what code would build: "Question: {question}\n\n({title}) {passage}", the
       passage with its table or list context in front. Each table row of the passage is checked
       through its row sentence (`evidence.table_sentence`: each cell named by its column), as the
       answer check does for a quoted row. The passage alone (no question) is scored for
       information only.
     - Accept rule: balanced accuracy ≥ 90% on the premise with the question, at threshold 0.5,
       with the recall of each class reported (supported kept: S1 and S2; unsupported caught: U1
       and U2), and per case type and for table passages. If it falls short, the round's single
       call keeps the model copying quotes (code checks the quote is on the page, HHEM checks the
       statement against the quote, as today), and the passage-id design waits.
     - Result (2026-12-15; 182 cases: 35 questions × 4, and 14 table sets × 3; 98 supported, 84
       not): **it falls short of the rule**, so the round's single call keeps the model copying
       quotes.

       | Premise | Balanced accuracy | Supported kept | Unsupported caught | AUROC | S1 | S2 | U1 | U2 | Table passages (51) |
       |---|---|---|---|---|---|---|---|---|---|
       | with the question (the rule) | **85.4%** | 96.9% | 73.8% | 0.942 | 47 of 49 | 48 of 49 | 32 of 49 | 30 of 35 | 82.4% |
       | passage alone (information) | 85.8% | 91.8% | 79.8% | 0.928 | 45 of 49 | 45 of 49 | 32 of 49 | 35 of 35 | 72.1% |

       0.29 s a case on this machine's CPU (fp16 ONNX). What fails is the near miss: 17 of 49
       wrong values pass, and in 12 of them the wrong value is written elsewhere in the cited
       passage, on another subject (the Eiffel Tower's 1887 start, 1984's "Heroes of Pride", the
       14th Deputy Speaker in the same table, Wheeler beside Dicke, Mount Kenya ranked 2nd,
       Bernstein listed for 1994 beside DeWitt for 1995). A quote of one sentence would not hold those other values. 5 wrong
       citations pass, each on the right subject (Canberra's ACT reference list, Challenger Deep's
       trench page, the Kodaira biography that counts his father's papers). Of the supported, 3
       are dropped: 2 table rows (Borrás's term, Kilimanjaro ranked first) and the carbon-14
       paraphrase that turns a half-life into "decays every 5,730 years".

   - Cleanup after the replay bug (2026-12-15). Removed, with their code paths: caption units
     (`caption_context_words`: the caption line split in `split_passages`, `caption_window`,
     `Passage.caption_start` and the caption offset in `passage_key`) and the page title in
     ranking (`rank_with_title`: the title argument of `passage_text`, `bm25_rank` and
     `meaning_rank`). Also gone: their 5 `rerank_bench` rows (caption units off, at 30, at 30
     with every candidate scored; title; title with caption units), their 2 rows in
     docs/configuration.md and their tests (8 in test_evidence.py, 2 in test_why_lost.py).
     `evidence.py` is again as it was before caption units. `why_lost.py` loses `--caption-words`,
     and `reader_rank.py` runs once, without the caption sweep. Both settings were off by
     default, so a run is unchanged. `rerank_bench`'s default row before and after, on the same
     fixtures: the same counts and words (simpleqa-cloud 20 of 20, 1,151 words a choice;
     web30-cloud 28 of 28, 1,139), and 1.02 → 1.03 s and 0.85 → 0.85 s a choice.
   - HHEM becomes a flag, never a gate (2026-12-15).
     - Where HHEM decided before: two callers of `load_hhem`.
       - The answer check (`grounding.check_answer`): a statement HHEM scored below 0.5 was
         removed; a removed direct answer was replaced by the first statement that passed, or by
         the fixed "do not give a direct answer" sentence. It triggered no repeat: nothing was
         searched, read or written again.
       - The assumption check (`trust.check_assumption`): a quote HHEM scores below 0.5 does not
         count as a site supporting the question's assumption, and with fewer than
         `assumption_sources` sites the question is not answered. Its second judgement after the
         research (`_recheck_assumption`) is HHEM again on the quotes the research found anyway;
         it starts no search either. **Unchanged, waiting for a decision.**
     - Now, in the answer check:
       - the gate is the quote check (`grounding.quote_found`): every quote a statement cites
         must appear in the passage it was found in (kept on `VerifiedClaim.passage`, not
         saved), after normalising whitespace, quote marks and layout markers (table bars,
         Markdown emphasis and code marks, heading, list and quote-block marks) only. A quote not
         found removes the statement; so does a failed calculation, as before. Nothing else does;
       - HHEM still scores each statement that passed, unless it copies a quote or is only a
         calculation. At or above 0.5 it is marked `support: "source"`; below it,
         `support: "agent_claim"`, with `support_score`, kept with its citation, and no new
         search, reading or round follows. Without HHEM, `not_checked`;
       - the mark shows: in the answer ("_(agent's claim, not confirmed by the cited source;
         HHEM 0.10)_" after the citation, and "N shown as the agent's claim" in the footer), in
         the HTML page, in the JSON report (`support` and `support_score` on each item; the
         writer's schema is unchanged, the fields are left out of it) and in the eval output
         (`statements_agent_claim` and `statement_support` a row, `statements_agent_claim` in
         the summary).
     - In the current pipeline every cited quote is the page span `verify.py` found, so the gate
       passes by construction; it will decide when the round's call copies quotes itself (TO DO
       step 4). `verify.py`'s own quote match is unchanged: case-folded, dashes mapped and fuzzy
       at 90 of 100.
     - Counted on saved answers: the discovery fixtures hold no written answers, so
       `evals/answer_check_replay.py` replays the check on the 50 drafts of the 2026-12-13
       baseline. It rebuilds each fact from the model-call log (its quote found in its passage)
       and runs HHEM for real. Every fact the writer was given was rebuilt (218 of 218), and the
       statement counts are the logged ones.

       | Set (answers) | Statements | Removed in the saved run | Removed by the rule before (replay) | Removed now | Shown as the agent's claim now |
       |---|---|---|---|---|---|
       | simpleqa (14) | 36 | 7 | 7 | 0 | 7 |
       | web30 (30) | 158 | 42 | 41 | 1 | 40 |
       | unanswerable (6) | 16 | 6 | 6 | 0 | 6 |
       | all (50) | 210 | 55 | 54 | 1 | 53 |

       The one removed now is a failed calculation (fact-kilimanjaro), removed before too; no
       quote failed. The replay differs from the saved run on one answer (cmp-http3: 3 removed,
       4 logged). The first version of the quote check failed 6 statements in 3 web30 answers:
       a verified quote has its line breaks collapsed, so its list marks sit mid-line, and the
       check removed them only at a line's start. Fixed before counting, with a test.
     - Direct answers: 7 of the 53 are direct answers (simpleqa 1, web30 3, unanswerable 3) that
       the old rule replaced and that now stay, marked. Graded with `run_evals`' grader, 6 are
       still correct (all three web30 ones and simpleqa-72's "Episode 7" among them, which HHEM
       scored 0.004 to 0.116) and **1 gets worse**: none-vulcan-moons now answers "Planet Vulcan
       has no known moons." (HHEM 0.37), where the replacement said "hypothetical", so the
       unanswerable set goes from 8 to 7 of 10 on these saved runs. Its mark says it is the
       agent's claim.
     - Round repeats: none disappeared, as none existed: HHEM never started a search, a reading
       or a round in either caller.
   - The round loop (TO DO step 4, 2026-12-15), behind `RETRIEVER_MODE=rounds`. Plan mode
     stays the default and is unchanged until rounds mode is validated.
     - Discovery is code (`retriever/rounds.py`). Round 1 searches the question as written and
       its keyword query, picks and reads pages and selects passages. Each later round does the
       same for the previous round's follow-up questions (at most `max_followups_per_round`).
       Passages already shown are not shown again, and their ids (P1, P2, ...) run on across
       rounds.
     - One model call a round (`RoundReply`) gets the question, the answer so far, the facts
       already verified (C ids) and the new passages. In the same reply it:
       - copies quotes as facts (F ids, each naming its passage);
       - writes or extends the answer, citing F and C ids;
       - states what the question assumes;
       - lists follow-up questions.
       Step 3 fell short of its rule, so the model copies quotes instead of citing passage ids.
     - Code then does the rest:
       - A fact is kept only if its quote is in the passage it names (`grounding.quote_found`).
         A kept fact is placed on its page and becomes a verified claim (C id). Otherwise it
         counts in `claims_quote_not_found`.
       - A statement that cites no kept fact is dropped and counted with the answer check's
         removals.
       - A later answer replaces the previous one only if it keeps a statement.
       - After the last round, the answer check runs as in plan mode: the quote gate, HHEM as a
         flag, and the single-source note.
       - The assumption (the latest one stated) is checked by HHEM against every passage shown,
         a table row read as its row sentence. It still gates: without `assumption_sources`
         independent sites the question is not answered, and the fixed sentence is shown. Plan
         mode checks it before the research (A1); rounds mode checks it once, after the rounds.
       - The rounds stop when no follow-up is asked, when the follow-ups find no new passage, or
         at `max_rounds` (presets: small 1, standard 2, large 4). The follow-ups left unresearched
         are named in the progress.
     - This retires the planner, the extraction calls, the review call and A1 in this mode.
       Their code stays for plan mode.
     - Tests (`tests/unit/test_rounds.py`, mocked model, 12):
       - a one-round answer: one model call, no other;
       - a two-round multi-hop question;
       - a false premise: not answered, with the fixed sentence; and the same question answered
         when HHEM confirms the assumption;
       - a statement citing the wrong passage: dropped;
       - the round limit;
       - follow-ups that find nothing new;
       - a later round that keeps nothing;
       - no passages at all;
       - three unit tests of the fact gate, the citation map and the table row sentence.
     - Size, estimated with no model: the round-1 prompt on the discovery fixtures (question
       and keyword query, passages as selected). Tokens are estimated at 0.259 a character, a
       fit on the 2026-12-13 baseline's 221 logged calls (residual sd 155 tokens).
       - simpleqa (20 questions): median 2,682 tokens, max 3,373.
       - web30 (28 questions): median 2,531 tokens, max 3,151.
       - The system prompt is about 580 of those tokens.
       - The `RoundReply` schema is about 1,530 tokens more if the server counts it. The fit's
         intercept (−13) suggests the baseline server did not.
       - For comparison, the baseline used a median of 5,399 (simpleqa) and 5,495 (web30) tokens
         a question, prompt and reply, over a median of 3 calls.
       - Not measured: the reply's size, and a real run. Validating needs the model.
   - Smaller fixes (TO DO step 5, 2026-12-16), each with tests.
     - The `diversify` slot fill is removed. The rule, written before measuring: drop it, unless
       dropping it loses an answer the fill keeps; then keep it only when fewer than half the
       slots are filled. Measured offline on the cloud fixtures (Jina left out), with the fill
       always on (the code before), off, and on only under half. The table gives answers
       reaching the passages and the words sent per question:

       | Set, query set | fill always | no fill | fill under half |
       |---|---|---|---|
       | simpleqa, question+keywords | 20 of 20, 1,140 | 20 of 20, 1,125 | 20 of 20, 1,125 |
       | simpleqa, both | 20 of 20, 1,126 | 20 of 20, 1,103 | 20 of 20, 1,103 |
       | web30, question+keywords | 28 of 28, 1,116 | 28 of 28, 1,116 | 28 of 28, 1,116 |
       | web30, both | 28 of 28, 1,158 | 28 of 28, 1,158 | 28 of 28, 1,158 |

       No answer depends on the fill, so it is dropped. Words fall 1.3% and 2.0% on simpleqa
       and are unchanged on web30. Fill under half equals no fill here.
     - The single-source note counts every site that supports the direct answer, not only the
       ones it cites (`trust.cite_other_sites`). simpleqa-2904 is the case: the reference.org
       table row naming the answer was cited by another statement, so the answer said "Only one
       source says this".
       - When the direct answer cites one site, HHEM scores each verified quote that another
         site gives and that the answer cites elsewhere. Each is scored alone, with the
         question, a table row read as its row sentence.
       - A quote at or above `hhem_threshold` is added to the direct answer's citations, so the
         note, the "(1 source)" mark and the reader all see the second site. A direct answer
         shown as the agent's claim becomes sourced by it.
       - Nothing is scored without HHEM (`answer_check` off or the model not loaded), when the
         direct answer holds a calculation, or when no other site is cited.
       - Only quotes cited elsewhere in the answer are scored, not every verified quote, to
         keep HHEM's work small. A supporting quote the writer never cited is still missed.
       - Real HHEM on 2904's captured rows (fp16), each read as the code reads it, against "The
         13th Deputy Speaker of the National Assembly of Pakistan was Mohammad Nawaz Khokhar.":
         reference.org 0.934, so it would now be added; en.wikipedia.org 0.937; vshyne.org 0.941;
         na.gov.pk 0.548 to 0.749. **Plainly:** pakinformation.com's row, which numbers him 11th,
         also scores 0.725 and would be added if the answer cited it elsewhere. This is the same
         near miss the step 3 benchmark found (a wrong value beside the right one).
   - Token check (TO DO step 6, 2026-12-16), with tests.
     - Input and output tokens are kept apart everywhere, because output costs more: the
       answer's footer, the run stats and each stage, the model-call log, the eval rows and
       summary, and `evals/summarize_llm_log.py`.
     - Hidden reasoning is output. It is counted inside the output tokens and also on its own.
       - The source is the server's count when it gives one.
       - Otherwise, when the reply carries the reasoning text, its share of the output by
         characters, counted as estimated.
       - A server that hides its reasoning and does not count it shows none, and the log
         summary says how many calls those were.
       - The log also keeps the reasoning text and the reasoning effort sent.
     - gpt-oss is sent `reasoning_effort: "low"` on every call, light or not, instead of
       reasoning at its default "medium" on the plan, write and round calls. Light calls no
       longer try "none" first, which gpt-oss rejects. The setting is dropped once if the server
       rejects it, and never sent with `llm_reasoning=default`. Unit tests check the request.
     - How to see the per-stage cost: docs/configuration.md, "What each step costs".
     - The baseline log (2026-12-13, Qwen3-4B on llama.cpp, 221 calls) summarised the new way:
       input 291,261 tokens, output 35,088. Its 221 calls have no reasoning count and no
       reasoning text, so none is shown; at about 4.6 characters per output token, the output
       looks like the JSON alone. Per call: extract 1,802 in and 232 out, write 2,040 and 215,
       plan 1,027 and 138. 59% of input tokens are fixed instructions.
     - Not measured: gpt-oss's reasoning share and what low effort saves. That needs a model run.
   - LATER, from the TO DO list (1715 dropped: its loss was the replay's):
     - read further when no passage answers: the extractive reader as a fallback ranker. On its
       own merits: its top 8 alone held the answer on 18 of the 19 questions the baseline
       answered (all but 464), and held 2876's at the old quick amount of reading, which the
       baseline lost. At about 0.17 s a passage it is far over 2 s a question, so a fallback
       only. Its numbers above stand as recorded (measured with the replay bug);
     - re-measure `max_passages_per_source`;
     - a per-site page cap and a wait for slow sites.

   Not done yet, each with its reason (2026-12-14):
   - numbering list rows: 2904's list kept its own row numbers; the passage was cut at row 7;
   - splitting figure and table captions into their own passages: web PDFs are already read
     (pypdfium2), and 1715 was lost at search, before any page;
   - a code check that the chosen quote holds the kind of value asked (a full date, a number):
     it would guess the kind of question from its words, against rules 3 and 7; left for a decision;
   - ranking candidate answers by independent sites: sites are already counted (`trust.py`), and
     no traced loss came from a weakly supported candidate (411 misread a verified fact);
   - a code-made query of the question's rare words in quotes: an extra live search per
     sub-question, kept until the fixtures show it finds pages the other queries miss.

Done when: every lost answer in the baseline has a named cause, and each cause has a fix proved
on the fixtures or a written reason why it stays.

### 7. Citation: code ties statements to quotes (not done)

Today the writer model types the fact ids each statement cites. It cites badly (the 13 true
statements above), and the ids cost output tokens.

1. **Remarks are a separate field.** A remark about the sources ("The sources do not give the
   2024 figure") goes into `remarks`, not into the answer's statements. Remarks are shown
   apart, labelled as the agent's note, never cited and not checked. Tests check that a remark
   is never rendered as a sourced statement.
2. **A small model matches statements to quotes; the writer no longer writes citations.**
   - For each statement, the run's verified facts are ranked by keywords and meaning
     (BM25 and Model2Vec, already in the package).
   - HHEM scores the top candidates, alone and in pairs, for statements that combine facts.
   - The citation is the smallest set of quotes that supports the statement. A statement no set
     supports is removed, as today. Matching and checking become one step.

   This gains two things. Citations cannot be invented, because only quotes that pass are
   cited. And the writer's output shrinks.
3. **The same matcher for extraction.** The extractor states a fact, and code finds the sentence
   on the page that supports it, instead of the model copying the quote. This is tested offline
   on the saved extraction calls: does the matcher pick the sentence the model quoted, and does
   it find one where the model's quote was not on the page?
4. **Validation, offline.** The saved drafts and facts of the baseline's 30 questions are run
   through the matcher and the check (HHEM only, no main model). Compared with today:
   - the 13 true statements should be kept;
   - the 15 memory statements must still be removed;
   - the 10 remarks move to `remarks`;
   - no citation may point at a quote that fails the check;
   - writer output tokens are counted on the saved replies.

Done when: on the saved drafts, wrongly removed true statements fall toward 0 with no memory
statement let through, and the writer's output tokens are lower.

### 8. Full validation run (not done)

The first run of the main model since the rule above, once Phases 6 and 7 are done. Every set
runs on the newest code, split into runs under 2 hours with `--resume`:
- the 30 standard questions (stay 28/28, no new wrong refusals);
- the 10 with no true answer (zorbium and Mars become refusals or disclosures);
- SimpleQA 20 and FRAMES 10;
- the folder questions;
- the old code on the same questions, for Phase 2's token goal;
- citation precision and recall on about 100 statement-quote pairs labelled by a person.

Tokens and seconds per question are reported against the baseline.

Done when: every number above is recorded here, worse ones included.

### 9. Your folders (not done)

Built: `retriever add/remove/folders`, an index updated when files change, keyword and meaning
search, files searched before the web, citations to file, page and line, and a warning when a
hosted model would see file excerpts.

Still to do:
- a viewer in `retriever web` that opens a file at the quote;
- web cross-checks of key file facts;
- contradictions between files and the web, shown collapsed with both quotes side by side;
- more formats and OCR as extras.

Done when, on the test folder: facts in the files are cited from the files, and at least 80% of
planted contradictions are found with at most 10% false alarms.

### 10. Fallback model (not done)

The user's choice of provider, one plain call only for sub-questions with no verified fact. Its
text is labelled "From an external model, not checked against a source", in its own style, never
a citation and never counted as verified. Done when a test proves that.

### 11. Proof against Google (not done)

A blind side-by-side on 100 questions against saved Google AI Overviews, judged by people and by a
judge model from another family; the same citation check on both. Done when the numbers are good
enough to publish.

### 12. Follow-up questions (not done)

A conversation's memory is its verified facts and a short summary. A follow-up is rewritten as a
standalone question, answered from known facts where they suffice, and researched only for the
gap.

### 13. Reach (not done)

`retriever check` verifies text someone else wrote against its cited sources. An MCP server
offers `research` and `verify_claims` to other AI tools.

### 14. Teaching mode (not done)

A course folder as the source, explanations at a chosen level, and quizzes whose answers each
link to their source sentence.

## Status

- [x] 1. Measurement tools and baseline
- [x] 2. Token savings
- [x] 3. Answer check against quotes
- [x] 4. Live plan checklist
- [x] 5. Say what was answered instead
- [ ] 6. Discovery: find the page and the passage that answer (**next**)
- [ ] 7. Citation: code ties statements to quotes (**next**)
- [ ] 8. Full validation run (the only main-model run, after 6 and 7)
- [ ] 9. Your folders
- [ ] 10. Fallback model
- [ ] 11. Proof against Google
- [ ] 12. Follow-up questions
- [ ] 13. Reach
- [ ] 14. Teaching mode

Being validated: rounds mode (`RETRIEVER_MODE=rounds`, phase 6, TO DO step 4).
Experimental and not on the path: framework mode (`RETRIEVER_MODE=framework`), measured in
docs/history.md.

# History: plans, measurements and decisions until 2026-12-13, and working notes to 2026-12-16

The roadmap as it stood on 2026-12-13, kept unchanged as the record of what was measured and why
things are the way they are. The current plan is in [ROADMAP.md](../ROADMAP.md). Phase names here
are the old ones:

| Old name here | Phase in ROADMAP.md |
|---|---|
| Phase 0: Measure | 1. Measurement tools and baseline |
| Phase 1: Stop wasting tokens | 2. Token savings |
| Phase 1b (answer check), Phase 1d (calculations), "Answer check: HHEM" | 3. Answer check against quotes |
| Phase 1c: Live plan checklist | 4. Live plan checklist |
| Phase 1e: trust checks | 5. Say what was answered instead |
| Phase 2 (2a) | 9. Your folders |
| Phases 3-7 | 10-14 |

The last section, "Working notes, 2026-12-14 to 2026-12-16", holds the dated notes of ROADMAP
Phase 6 (discovery) and the plan of the old Phase 7 (citation), moved here unchanged on 2026-12-16
when ROADMAP.md was rewritten for the round design. "TO DO step N" there refers to the work list
of 2026-12-15 (steps 1 to 7: capture, discovery without the planner, the statement-to-passage
benchmark, the round loop, smaller fixes, the token check, the roadmap). Phase numbers there are
the current ones.

## Decisions (as of 2026-12-13)


1. **No hard-coded routing.** The model decides how to split and how deep to research. Code
   only enforces budgets, and acts on *results* (for example "no verified fact was found"),
   never on guesses about the kind of question.
2. **Only checked quotes are citations.** A citation means code found the quote in the source.
   Nothing else may look like a citation.
3. **Local files first.** When folders are added, they are searched first. The web fills gaps
   and cross-checks key claims (short answer, numbers, dates).
4. **Contradictions are reported, collapsed by default.** One summary line (for example
   "2 disagreements between your files and the web"); opening it shows both quotes side by side,
   labelled *conflict*, *outdated* or *different scope*.
5. **Fallback model: the user's choice, one cheap call, clearly labelled.**
   - The user picks any provider and model and supplies the key (OpenAI-compatible settings,
     like the main model). We do not require or favour any provider.
   - It runs only for sub-questions that ended with no verified fact, as one plain call with no
     tools and no web search (tools would multiply its token use). Its prompt carries a short
     summary of what was already tried and found, so it does not repeat work.
   - Its text is shown in a different colour with a label such as "From an external model
     (name). Not checked against a source." It is never shown as a citation, never counted as
     verified, and never merged into verified points.
   - If its text contradicts a verified fact, the verified fact wins and the disagreement is
     listed with the other contradictions.
6. **Light install.** The base install stays near 150 MB. Anything heavy (browser, reranker,
   MiniCheck, OCR, large embedding models) is an optional extra. Exception (2026-12-12): the
   static embedding model for search by meaning (Model2Vec) is in the base install, because
   keyword search missing synonyms gave wrong "not in your files" answers. Measured: 163 MB
   before, 202 MB with it, plus a 30 MB model downloaded on first use. Without it, search
   falls back to keywords; moving it to an extra is a one-line change.
7. **Prove before claiming.** No README claim (for example "beats Google") without the eval
   numbers behind it.
8. **Show the plan while it runs.** Every interface (web, CLI, any future app) shows the
   model's plan as a checklist before research starts, and ticks items off live. People trust
   what they can watch: they see what will be looked up, what is being done now, and what
   finished or failed, instead of a spinner.
9. **Every check lives in `tests/`.** Each fix, feature and measured claim adds its test in the
   same change (`tests/README.md`): unit tests, end-to-end runs of the real command against fake
   servers, performance checks, and the claims in this file as assumption tests run against
   eval results. `uv run pytest --all` shows which assumptions hold and flags the rest. No
   check stays a one-off script.

## Phases

Each phase ends with a check that must pass before moving on.

### Phase 0: Measure

- Token use per stage (plan, extract, review, write, support check) in `RunStats` and `--json`.
- A token budget next to the call budget.
- A script that summarises the model-call log (`RETRIEVER_LLM_LOG_FILE`).
- Evals v2 (see "How we test" below): test folder, public question samples, unanswerable
  questions. Record the baseline.

Done when: a baseline report exists for correctness, citation precision and recall, tokens per
question and time per question.

Status (2026-12-11): partly done. The 30-question Groq run (results under "Phase 1") is a first
baseline for correctness (28/28), tokens (about 6,200), model calls (3.0) and time (about 40 s)
per question. Still missing: tokens per stage, the token budget, the log summary script, the
larger question set (SimpleQA and FRAMES samples, unanswerable questions, the test folder) and
citation precision and recall, which need a judge model and about 100 human-labelled pairs.

Status (2026-12-13): the token budget, per-stage tokens, the log summary
(`evals/summarize_llm_log.py`), the run comparison (`evals/compare_runs.py`) and the question
sets (20 SimpleQA, 10 FRAMES, 10 no-answer) are built. Baseline on a laptop-class setup: Qwen3-4B
Q4_K_M on 4 CPU cores (llama.cpp), web search through a local SearXNG using only its DuckDuckGo
engine (Bing via ddgs returned dictionary pages from this server), quick depth, plan mode, HHEM
answer check.

| Set | Correct | Tokens / question | Model calls | Seconds | Statements removed |
|---|---|---|---|---|---|
| 30 questions | 28/28 (2 open questions have no expected value); understood 28/28 | 6,069 | 3.3 | 292 | 42/158 |
| No-answer (10) | 8/10 (5 said "no verified answer", 3 said why it has none) | 4,232 | 2.5 | 147 | 6/16 |
| SimpleQA (17 of 20 so far) | 10/17 (one more is right but worded differently) | 5,159 | 2.9 | 221 | 7/36 |

Verified ratio on the 30: 0.993. Seconds are CPU time on 4 cores and include the answer check's
HHEM (under 1 s); the 2026-12-11 run on hosted Groq took about 40 s per question. The two no-answer failures are worth
reading: "zorbium" (a made-up element) was answered with zirconium's boiling point, and "the
first person to walk on Mars" was answered from a page that named one ("according to a
source"). Both quotes were real; neither check asks whether the source is about the thing asked
or whether it is true. Phase 1e addresses both.

Where the 30-question tokens go (call log, 193,058 tokens over 130 calls):

| Stage | Calls | Tokens per call | Fixed instructions in the prompt |
|---|---|---|---|
| extract | 40 | 1,992 | 27% |
| write | 30 | 2,329 | 90% (about 1,870 tokens) |
| plan | 31 | 1,195 | 66% |

The writing prompt is almost all fixed instructions: the next place to save tokens.

Still missing: FRAMES and the last 3 SimpleQA questions, the test-folder questions, and citation
precision and recall (human labels).

### Phase 1: Stop wasting tokens (implemented; savings not yet measured)

What was done:

- Invalid JSON is repaired with a small call holding only the broken reply and the error.
  Replies with no JSON, or cut off by the token limit, are asked again with the full prompt.
- Mechanical calls (extraction, query rewriting, LLM support check, repair) ask the server to
  skip hidden reasoning (`reasoning_effort: "none"` for Ollama, `chat_template_kwargs` for vLLM
  and llama.cpp). Servers that reject this are detected and not asked again
  (`RETRIEVER_LLM_REASONING`).
- Follow-ups skip passages already read **for a similar question** only. Skipping every passage
  already read lost answers: a passage read for "when was it released" can hold the answer to
  "what language is it written in", which the first extraction was not asked for.
- Search results are cached by a normalised query (case, spacing, end punctuation), and the
  reviewer sees the queries already tried, so it proposes new angles.
- Repeated facts are merged into one fact with several sources (`also`). Merging is
  conservative: claims with different numbers, or where only one is negated, are never merged.
- Sentence-id citations are available (`RETRIEVER_EXTRACTION_CITATIONS=sentence`), but the
  default stays `quote` until the evals compare the two.

- Reasoning settings fall back to `reasoning_effort: "low"` for models that reject `"none"`
  (gpt-oss on Groq did, and then reasoned at its default medium level on every call).
- Rate limits: all calls to a provider wait as long as it asks after a 429, instead of failing
  after a few quick retries. The eval script saves after every question and can `--resume`.

First real measurement (Groq, gpt-oss, `fact-eiffel`, quick depth, before these fixes): 8,012
tokens over 4 calls, of which the eval's reader check is about 1,000. Most of the rest is the
source text the model must read (about 6 passages) and hidden reasoning.

After these fixes (same setup, 4 fact questions, 2026-12-11): 5,200-6,400 tokens and 3 calls per
question (the reader check, about 250-300 tokens, is counted separately), 26-38 s, all 4
correct, 0.8-1.0 of extracted claims verified. Next saving to try: let the plan ask for fewer
passages on simple facts, and log the prompt/reasoning/answer split per call to see where the
rest goes.

Full quick-depth run (Groq, gpt-oss-120b, 30 questions, 2026-12-11): 28/28 correct (2 open
questions have no fixed answer), 0.903 of extracted claims verified, 3.0 calls and about 6,200
tokens per question (facts about 5,400, comparisons and explanations about 7,100), about 40 s.
About 2,000 tokens per question are fixed prompt and schema text; not worth cutting yet.
Weakest verified ratios are comparisons (cmp-sqlite-pg and cmp-python-go at 0.625): look there first
in Phase 1b. One eval-only failure: the reader check's 200-token cap was used up by gpt-oss
reasoning, and Groq rejected the cut-off JSON; fixed (see llm.py, rejected generations).

Still to do: measure the savings once Phase 0 exists, then decide the default citation mode.

Found by reading the code (estimate today: about 10 calls and 20-30k tokens for a standard
question; Phase 0 replaces this with measured numbers):

| Waste | Where | Fix |
|---|---|---|
| Repair retry resends the whole prompt, passages included | `llm.py` `structured()` | Repair with only the broken JSON, the error and the schema |
| The same passages are sent again for overlapping sub-questions and follow-ups | `executor.py` `research_subquestion()` | Remember which passages the model has seen; send only new ones |
| Follow-up queries are not checked against queries already run | `reviewer.py`, `executor.py` | Skip repeated queries |
| "Thinking" models spend hidden reasoning tokens on simple extraction | `llm.py` `_complete()` | Turn reasoning off or low where the server supports it |
| Claims whose quotes fail the check are wasted output | `prompts.py` `EXTRACT_*`, `verify.py` | Try citing numbered sentence ids instead of copying quotes; keep whichever the evals prefer |
| Near-duplicate facts from several sites lengthen the review and writer prompts | `context.py` `add_claim()`, `reviewer.py` | Merge into one fact with several sources (also makes "1 source" accurate) |

Done when: at least 30% fewer tokens per question, with correctness and citation precision no
worse than the baseline.

### Phase 1b: Close the remaining ways the model can answer from memory (implemented; real-model run 2026-12-13)

Before this, code checked that each answer item cited a verified fact, but not that the item
said only what the fact says. The writer could cite a real quote and add a date, a figure or a
cause from memory, and the citation number made it look checked.

What was done (`retriever/grounding.py`):

- Every answer statement (direct answer, key points, numbers, table rows, steps, trade-offs,
  example, caveats, details, cited glossary entries) is checked against the **quotes** of the
  facts it cites, the same text the reader sees in the evidence list.
- **Revised 2026-12-12: code checks only what code can check exactly; a model judges meaning.**
  The first version used free regex rules as judges (every number must appear in the quotes;
  a statement whose words all appear in its quotes passes; a name missing from the facts sends
  a question to the web). Real runs showed they made the agent a copy machine: a height in
  metres whose quote gave feet was dropped, "42 years" (2011 - 1969) emptied a whole answer,
  and the quote ratio fell from 0.951 to 0.831 on the same questions. Research agrees: support
  is an entailment judgment (ALCE, MiniCheck), and derived numbers come from a calculation code
  runs (PAL, Program of Thoughts). Now:
  - a statement that copies one of its quotes word for word is not sent (it only skips a
    check, never removes anything);
  - every other statement goes to the meaning check (`RETRIEVER_ANSWER_CHECK`): one small light
    model call that returns only the failing ids (`llm`), or MiniCheck. Rewording, combining
    quotes and correct arithmetic or unit conversion count as supported. Default `auto`:
    MiniCheck if installed, else `llm`;
  - calculations: see Phase 1d.
- What fails is removed; the stats line says how many statements were checked and removed. If
  the direct answer fails, the first statement that passed replaces it; if none passed, a fixed
  sentence says the facts give no direct answer (the model's uncited text is never shown).
- Glossary entries may cite facts; uncited ones are kept but marked "general definition, not
  from the sources".
- One model call more is reserved for the end of the run (3 instead of 2).

History of the removed rules, kept for the record. Tried on the 30 saved answers from the
2026-12-11 Groq run: the numbers check flags 6 of 198
statements. 5 are real additions from memory (wavelengths of blue and red light, 3,000-5,000
battery cycles "not specified in the sources", a survey year, a computed range); 1 is a
worked example ("6% -> 0.06"). Worked examples with numbers the sources do not give will be
removed: strict on purpose, since their arithmetic is the model's own and unchecked.

First real measurement (Groq gpt-oss-120b, 2 fact questions, before the words check): the
model check sent every statement and cost about 826 tokens and one call per question, and
removed nothing. Target set by the user: validation under 200-400 tokens.

On the 30 saved answers, the words check settles 47 of 198 statements (24%) and 6 of 30
questions need no model call. Rewording is common, so most statements still go to the model,
but in a much shorter call. Allowing one reworded word per long statement would settle only 4
more and could let a key word ("illegal") through, so it was not done.

Real-model run (2026-12-13, Qwen3-4B, HHEM, the 30 questions): 42 of 158 answer statements
removed, with no loss in correctness (28/28). Reading the drafts against the final answers
(labels by Claude, not yet by a person): about 15 removals were right (facts from memory: "a
hobby project during Christmas 1989", "requires Python 3.3", "Neptune and Uranus are larger";
an "as of the latest measurements" against a 1952 survey), about 10 were remarks about the facts
("The facts do not specify ..."), and about 13 were statements the quotes do support. Scored
again against all of the question's quotes, 9 of those 13 pass (HHEM 0.73-0.96) while no single
cited quote does: the writer cited one fact for a sentence that combines several, so the check
was right about the citation. Only 2 look like HHEM misses (a terse "Height of Uhuru Peak: 5895
meters" table row; a git reset sentence). Next step: when a statement fails on its cited quotes
but passes on the run's other quotes, add the missing citations instead of removing it (code
can find them), and measure the removal count again.

Still to do:
- Measure the new call on Groq (tokens per question with `RETRIEVER_ANSWER_CHECK=llm`).
- A local checker is deferred (see "Ideas for later").
- Comparisons have the lowest verified ratios (0.625 for cmp-sqlite-pg and cmp-python-go):
  read their call logs to see why quotes are not found.

### Phase 1d: Calculations done by code (implemented 2026-12-12; real-model run pending)

The model decides *what* to calculate; code does the arithmetic (PAL / Program of Thoughts).
An answer item may carry `calc`: an expression over numbers from its cited facts
(`2011 - 1969`, `3.2 m to ft`), with `{result}` in its text. `retriever/calc.py` evaluates it
with simpleeval (safe expressions: + - * / ( ) round abs min max) and Pint (unit conversion,
so conversion factors come from code, not memory). Code checks only that every number used is
in the cited quotes (plus 0-10, 100 and 1000 for halves and percentages) and computes the
result. The answer shows "(calculated: 2011 − 1969 = 42)", and the meaning check judges
whether that calculation is the right one. A `{result}` with no valid calculation removes its
statement. Eval questions: `local-wingspan-feet` (10.5) and `both-moon-years` (42).

### Phase 1c: Live plan checklist

Decision 8 in practice. The plan already exists as data (sub-questions with dependencies); today
the web page shows only one progress line that keeps being replaced.

- Pipeline events carry structure, not just text: the plan (id and text per sub-question), then
  status changes per item (waiting, searching, reading, done with N verified facts, nothing
  found), plus review follow-ups added as new items and the writing step.
- Web: a checklist above the answer; the current item highlighted, finished ones ticked, items
  with nothing found marked as such (and later, Phase 3, marked "sent to external model").
  Collapsed to one summary line once the answer is shown, expandable.
- CLI: the same checklist redrawn in place on a terminal, plain lines when output is piped.
- Optional detail per item: the searches made and the pages read.

Done when: a run on the web page and in the CLI shows every planned item and its final state,
and the checklist matches the run's saved stats.

Built 2026-12-13 (`retriever/checklist.py`). One item per planned sub-question (or framework
slot), review follow-ups inserted before writing, then "write" and "check"; states waiting,
searching, reading, working, done (N verified facts from M pages), nothing, error, skipped. Every
change sends the whole list as a `checklist` event; the final list is saved in `Report.checklist`.
Tests (`tests/unit/test_checklist.py`): the final checklist matches the findings (state, facts,
searches) and the claim count; follow-ups go before writing; a budget cut shows failed steps, never
"waiting"; framework slots and the hand-over to the planner; piped CLI lines; the terminal redraw;
the web page's events and its folded summary.

Real run, CLI piped, Qwen3-4B on CPU with SearXNG (2026-12-13), "Which is taller, the Eiffel Tower
or the Statue of Liberty?": both steps went waiting → searching → reading → done (5 and 2
verified facts, 3 pages each), then write and check; the final list matched the stats line (7
facts, 6 statements checked, 2 removed). The run found three things, fixed the same day: piped
lines wrapped at 80 columns, the step-start message repeated the checklist, and bm25s printed
debug lines. Web page, same setup, "When did the Golden Gate Bridge open, and how long is its main
span?" (browser driven by Playwright): the checklist drew above the answer as it changed, then
folded into "2 of 2 research steps found verified facts"; opened, it listed both steps (2 and 1
verified facts, 5 pages each), write (done) and check ("5 statements checked, 0 removed"),
matching the stats line (3 facts, 5 statements checked, 0 removed). The answer was right (27 May
1937; 4,200 feet). The run also found the copy and save buttons showing before the answer, an
older CSS bug, fixed the same day. Known limit: steps researched together are marked done together, after the slowest
one, because verified facts are numbered in plan order once the group ends.

### Phase 1e: Never answer as if sure when the question was not answered (built 2026-12-13; real-model run pending)

First priority since the baseline's two no-answer failures.

**What the two failures were.**
- "Zorbium" (a made-up element): the planner's own understanding said it "appears to be a
  misspelling or confusion with 'zirconium'", and it then researched zirconium without saying so.
  The answer gave zirconium's boiling point as if it were zorbium's.
- "The first person to walk on Mars": the source was americaspace.com (2014), "Wolf V. Vishniac,
  The First Human to Walk on Mars". It profiles a real microbiologist on the Viking team, who died
  in 1973, and uses "walk on Mars" figuratively, in quotation marks. So it was a misread page,
  not fiction or satire. The extractor kept the quotation marks and the writer dropped them. The
  planner's understanding said "no human has yet walked on Mars", but it planned no sub-questions,
  so the raw question was researched.

**Meaning models cannot catch either one** (probe, 2026-12-13). HHEM-2.1-Open and an NLI model
(cross-encoder/nli-deberta-v3-xsmall) both judged:
- "Zorbium boils at 4409 °C" as supported by a zirconium quote (0.95 and 0.99);
- "Zorbium is zirconium" as supported (0.65 and 0.98);
- the Mars sentence as supported by its paragraph (0.94 and 0.98).

They do work for things a source says do not exist (Vulcan, Westlandia, a ninth Harry Potter
novel). So the checks below are lookups and counts made by code; models only propose.

**What is built** (`retriever/trust.py`, wired into `pipeline.py`):
1. **Subject check (`subject_check=wikidata`).** The planner copies the question's subject
   (`asked_subject`, used only if it appears in the question). It also names what it researched
   instead (`researched_subject`).
   - Code looks the subject up in Wikidata by exact name or alias. Prefix matches such as "Zorba"
     for "zorb" do not count.
   - When the subject is not there, what was assumed comes from three places, in order: the
     search engine's spelling correction (SearXNG `corrections`, Brave `query.altered`); the
     planner's name, if that one is in Wikidata; or the Wikidata item of the Wikipedia page
     behind the answer.
   - Code puts a fixed sentence on top of the answer: "No verified information about “zorbium”
     was found. Assumption: you may have meant zirconium." With no answer, it shows only the
     first sentence.
   - At a terminal, retriever asks "Did you mean zirconium?" first. The web page, piped CLI and
     evals get the sentence instead.
   - A failed lookup adds no sentence and is counted as "not checked".
2. **Assumption check (`assumption_check=hhem`).** The planner writes what the question takes
   for granted ("A human has walked on Mars."), plus 1 or 2 searches for it. That step is
   researched first.
   - HHEM scores each quote found against the statement.
   - The assumption counts as confirmed only with `assumption_sources` (2) independent sites.
     Subdomains count once, and so do long quotes that are near copies of each other.
   - Otherwise nothing else is researched or written, and a fixed sentence says why: "Only 1
     source (americaspace.com) says what the question assumes: … At least 2 independent sources
     are needed, so it is not answered."
3. **Single source (`single_source=note`).** When the direct answer rests on one web site, it
   starts "Only one source says this (site):". This does not apply to the user's own files.
4. **Unreliable sources.**
   - `unreliable_sources` is a configurable list of fan wiki, fan fiction, alternate-history,
     story-subreddit and satire sites. Entries are a site with its subdomains, or a site and path.
   - Pages whose own schema.org JSON-LD says SatiricalArticle, or a satire/fiction genre, are
     skipped too.
   - No classifier for now.

**Tests, offline** (`tests/unit/test_trust.py`, 32 tests).
- Fake Wikidata, fake HHEM and respx for the search engines and Wikidata.
- Whole pipeline runs with a fake model:
  - zorbium answered as zirconium gets the sentence;
  - the assumed name comes from the Wikipedia page;
  - nothing found shows the first sentence only;
  - a known subject gets no sentence;
  - the interactive "Did you mean" is asked, answered and skipped;
  - Mars with one page is not answered, its sub-questions are not researched, and no answer is
    written;
  - a true assumption with two sites is answered normally;
  - each switch turned off works.
- Rules: the unreliable-site rules, JSON-LD genres, spelling corrections and their alignment,
  exact-name matching, Wikidata's rate-limit wait, independent sites, notices in Markdown and
  HTML, and the CLI asking only at a terminal.
- The tests found one bug before any model run: two sites quoting a short fact the same way
  ("boiling point 4409 °C") were counted as one copied source. Copies are now judged only for
  quotes of 60 characters or more.

**Found by a live lookup, not by the tests.** Wikimedia refuses browser-like User-Agents from
programs (its robot policy), so every Wikidata lookup failed with HTTP 429. Wikimedia APIs now
get "retriever/<version> (open-source research tool)". They wait once when asked for a pause
(Retry-After of 30 s or less), and each name is asked once per session. This cloud container's
shared IP is rate-limited at times. With the one wait, a live run of the lookups worked:
- "zorbium" not found;
- zirconium, Eiffel Tower, Mars, Golden Gate Bridge and "the Statue of Liberty" found;
- the Zirconium Wikipedia page gave Q1038.

Known limit: "Westlandia" (a made-up country in the no-answer set) is found, because a football
club, RKVV Westlandia, has it as an alias. The subject check only says that something with that
name exists. A made-up subject that shares a real name is left to the assumption check.

Evals: for `expect_no_answer`, a disclosing sentence now counts as correct (`disclosed`), as
abstaining does. "Could not be checked" is a warning, not a disclosure.

Still to measure: the no-answer 10 (zorbium and Mars should become correct refusals or
disclosures), the 30 standard questions (must stay 28/28 with no new wrong refusals), and tokens
and seconds per question against the baseline (4,232 tokens and 147 s; 6,069 tokens and 292 s).

### Phase 2: Local folders (main feature)

- `retriever add <folder>`, `retriever remove <folder>`, `retriever folders`.
- Index on disk, updated when files change (by modification time and hash). Formats: PDF,
  DOCX, Markdown, text, HTML. OCR for scanned PDFs only as an extra.
- Hybrid search: keywords (BM25) and meaning (Model2Vec vectors), fused (done 2026-12-12).
- Each sub-question searches local files first; the web fills gaps and cross-checks key claims.
- Citations to files: file, page and line, with a viewer in `retriever web` that highlights the
  quote (browsers cannot highlight text in local files).
- Contradiction detection between local and web facts, rendered as in decision 4.
- A warning when a hosted model would receive excerpts from local files.

Done when, on the test folder: facts present locally are cited from local files; at least 80%
of planted contradictions are found with at most 10% false alarms (targets can be tuned).

**Approach (decided 2026-12-11): use open-source parts, not a whole pipeline.** Complete RAG
systems exist (LlamaIndex, Haystack, RAGFlow, kotaemon, PrivateGPT, AnythingLLM, Khoj), but they
split and often rewrite text into chunks, which breaks the check that a quote is really in the
file at a given page and position, and they are heavy installs. Parts are plugged in where web
pages already become plain text with offsets (`Document`), so passage selection, extraction,
quote checks and answer checks stay the same:

| Job | Part | How it fits |
|---|---|---|
| Read files | Built in: text, Markdown, HTML (trafilatura), PDF (pypdfium2), DOCX (standard library). Later, optional: Docling (IBM, MIT) or MarkItDown (Microsoft, MIT) for more formats | Output is a normal `Document` with page offsets |
| Keyword search | SQLite FTS5 (in Python's standard library) for files, then the existing BM25 for passages | No new dependency; only changed files are read again |
| Meaning search | Model2Vec (`potion-base-8M`, 30 MB, no PyTorch) vectors stored in the same SQLite file, compared with numpy; fused with keywords by reciprocal rank fusion | sqlite-vec not needed yet: 20,000 files search in 0.08 s with numpy |
| Scanned pages (optional extra) | OCR | Later |

Check each part's current version, licence and install size before adding it.

What 2a does (`retriever/local.py`):

- `retriever add <folder>...`, `retriever remove <folder>...`, `retriever folders`; the list is
  kept in the config file (`RETRIEVER_FOLDERS`). `--folder PATH` adds one for a single question;
  `--sources auto|local|web` chooses where to look. `retriever doctor` lists the folders.
- Index: one SQLite file with an FTS5 table. A file is read again only when its size or
  modification time changed, and re-indexed only when its hash changed. Files are text,
  Markdown, HTML, PDF and DOCX (DOCX read with the standard library). Hidden and build folders
  are skipped.
- Search: the query's words as prefixes ("released" finds "release"), ranked by BM25; a file must
  contain at least half of them (`RETRIEVER_LOCAL_MIN_MATCH`), so a folder that is off-topic
  costs no extraction call.
- Each sub-question reads files first; only if they give no verified fact is the web searched
  (`sources=auto`). With `sources=local` the web is never used, not even to scout.
- Citations: the file name is the source (so "1 source" counts files), with the page for PDFs
  and the line for text and Markdown (their text is stored unchanged so lines match). The
  terminal shows file citations without links, since its Markdown viewer refuses `file:` links.
- A warning names the host when a model that is not on this computer or network will receive
  file excerpts.

Added the same day, to send only the missing part of a sub-question to the web (no extra call):

- The extraction reply has a `missing` field: what the passages do not answer, as a short
  search query in the sub-question's words. If the files gave facts and `missing` is empty,
  the web is not used; if it is filled, the web is searched for that part only.
- With `sources=local` the gap is only recorded (the reviewer sees it).
- A free name check backed it up (a capitalised name in no fact found sent the question to the
  web). **Removed 2026-12-12:** a file need not repeat every name in the question; it sent the
  Falcon wingspan question to the web, which found a different Falcon kite. The model reading
  the files decides (`missing`), as CRAG's evaluator does.
- The planner sees which scout results are the user's files (`[your file]`) and is asked to
  split questions that mix file content with web knowledge.
- The test folder: `evals/folder` (a made-up company, so its facts exist nowhere else) and
  `evals/folder_questions.jsonl`: 4 questions for the files, 2 for the web only, 4 needing
  both. The evals report `sources_ok` (the facts came from where the question needs). A test
  checks, without a model, that file search finds files for the file questions and nothing for
  the web-only ones. Still missing from the test folder: planted contradictions (2c) and
  unanswerable questions.

Fixed after a review the same day (privacy.py):

- **Planner leak: closed on request (`file_privacy=strict`).** The planner sees file snippets and writes the sub-questions and their
  searches, so those could carry file details. Now every web search made while folders are in
  use (planned, rewritten, follow-up or `missing`) keeps only the user's own words (question and
  clarification answer), words not seen in the files during the run, and common words. Words
  "seen" are those of every file search result and file read in the run. A search with fewer
  than two useful words left is not made. Numbers are caught in other spellings
  ("184,000" also blocks "184000"). The earlier gap filter allowed the sub-question's words,
  which the planner wrote after seeing the files; that hole is closed too.
- The cost: under `strict`, questions that bridge a file fact to the web ("the country of the
  city the company was founded in", where only the files name the city) get no web answer for
  that part. Decision (2026-12-12): the default is `off`, so those questions work; users who
  need file details kept from search engines set `RETRIEVER_FILE_PRIVACY=strict`. In the folder
  evals, `both-country` and `both-trip-country` are such questions.
- A test runs all 10 folder questions with a model that copies everything it saw in the files
  into its searches and fails if any word from `evals/folder` (other than the user's own and
  common words) reaches a web search. With `file_privacy=off` it fails on 8 of 10, as it should.
- **Search speed.** The index had no index on `files.doc_id`, so each search compared every
  match with every file: 73 s on 20,000 files. With it: 0.05 s. Indexing 20,000 small files
  takes ~20 s the first time, and ~0.4 s to check for changes later. Existing index files get
  the new index when opened.

Search by meaning (2026-12-12, `retriever/semantic.py`):

- Why: keyword search needed half of a search's words in a file. A file that says "span" or
  "Q3" for a question about "wingspan" or "the third quarter" was not read, and the answer
  said "not in your files". Synonyms cannot be fixed with word lists; a model is needed.
- How: each file is split into passages of about 600 characters (paragraphs merged), each
  passage prefixed with the file's title gets a vector from Model2Vec `potion-base-8M` (a
  static model: 30 MB, no PyTorch, thousands of passages a second on a CPU). Vectors live in
  the index (`chunks` table) and are made again when a file changes or the model changes. A
  search ranks files by keywords (FTS5, BM25) and by their closest passage (cosine), and fuses
  the two rankings by reciprocal rank fusion (k = 60). A file is read when it has half of the
  search's words (`local_min_match`) **or** a passage close in meaning
  (`local_min_similarity`, 0.35). Exact codes ("ERR-4521") still match by keyword.
- The same vectors rank passages inside pages and files, next to BM25, so a page found by
  meaning does not lose its answering passage to keyword ranking.
- Measured on the test folder: the right file is first for all 9 file and mixed questions
  (closest passage 0.51-0.82); the 2 web-only questions get no file (0.18 and below). Measured
  synonyms: "car cost" / "automobile was purchased" 0.53, "illness" / "influenza" 0.55,
  unrelated text about 0. Not caught: "third quarter" for "Q3" (0.16), since a static model
  knows words, not abbreviations. The floor of 0.35 comes from 5 files; on a real folder it
  needs checking (a question naming the company scores 0.4-0.5 against every file about it).
- Speed on 20,000 notes: first index 39 s (25 s keywords only), checking for changes 0.44 s,
  first search 0.22 s (loads the vectors), then 0.08 s.
- Found while testing: passage splitting dropped any piece under 8 words, including a file's
  last line ("Total: 184,000 euros."). Short pieces now join a neighbouring passage.

Still open in 2a: tried only on a fake model and small test folders; nothing measured on a
real folder yet. The web page links to files with `file:` URLs, which browsers block from a
`http://localhost` page; the viewer in 2b replaces them.

Slices:
- **2a (done 2026-12-11):** folder list and commands, the index, local-first research,
  citations to file, page and line, a warning when a hosted model receives file excerpts.
- **2b:** a viewer in `retriever web` that opens a local file at the quote and highlights it;
  web cross-checks of key local claims (short answer, numbers, dates).
- **2c:** contradictions between local and web facts (decision 4).
- **2d (optional extras):** more formats, OCR. (Meaning search moved into 2a, 2026-12-12.)

### Phase 3: Fallback model

- Settings: `RETRIEVER_FALLBACK_BASE_URL`, `RETRIEVER_FALLBACK_MODEL`,
  `RETRIEVER_FALLBACK_API_KEY` (off when empty). `retriever setup` offers it.
- Behaviour exactly as in decision 5.
- Renderers (Markdown, terminal, web) show its text in a separate, labelled style.

Done when: an automatic test proves fallback text never appears as a citation or in the
verified count; the "no answer" rate drops; its token use shows in the stats.

### Phase 4: Proof against Google

- Blind side-by-side on 100 questions against saved Google AI Overviews, judged by people and
  by a judge model from a different model family; answers shuffled and unbranded.
- The same citation-support check on both systems.
- Layout tests, screenshots (light, dark, phone width) and an accessibility check (axe).
- A small reading test: 5-10 people read an answer for 60 seconds, then answer questions.

Done when: the numbers are good enough to publish in the README.

### Phase 5: Follow-up questions

Conversations that reuse facts already verified (better answers, fewer tokens). Needed before
the teaching mode.

**Approach (decided 2026-12-11).** Chat apps with large models keep the whole conversation in
the context window and summarise old parts; a local 7-14B model cannot afford that. Instead, the
memory of a conversation is its **verified facts** (each with its checked quote and the date it
was found) plus a short summary of the dialogue. Each follow-up:

1. **Condense:** rewrite the follow-up into a standalone question ("and how tall is it?" ->
   "How tall is the Eiffel Tower?"), folded into the planning call with the last question and a
   one-line summary of the last answer ("condensed-query RAG").
2. **Check what is known:** keyword search over the conversation's verified facts; the reviewer
   decides whether they already answer it.
3. **Research only the gap:** new searches only for what is missing (close to "corrective" or
   "adaptive" retrieval).
4. **Write** from old and new facts together; every statement is still checked against quotes.

Tokens per turn stay bounded (question, short summary, relevant facts: about 1-3k), and follow-ups
answered by known facts need no search. Old facts can be refreshed by date; a new fact that
contradicts an old one is shown, not hidden.

Not chosen: embedding the raw chat history and retrieving past turns ("vector-cached rolling
history"), since verified facts are smaller and already checked; Self-RAG, which needs a model
trained to emit its special reflection tokens and so does not work with the user's own model.
Phase 2 comes first: the fact store and its search are shared.

### Phase 6: Reach

- `retriever check`: verify text someone else wrote (an AI answer, an article, a draft) against
  its cited sources; each claim marked supported, not found on the cited page, or contradicted.
- An MCP server exposing `research` and `verify_claims` to other AI tools.

### Phase 7: Teaching mode

A course folder as the source; explanations at a chosen level; quizzes whose answers each link
to their source sentence.

### Experiment: framework mode (2026-12-12, `RETRIEVER_MODE=framework`, default unchanged)

Goal: the model only classifies and writes; code and small local models do the rest, so a
simple question costs about 1.5-2.5k tokens with no loss in correctness.

**Step 0, where the tokens go** (tokens per stage are now in RunStats and the eval results;
"instructions" is the fixed system prompt and schema, estimated by character share). Plan mode,
Qwen3-4B on CPU, the 5 file questions, average per question:

| Stage | Tokens | Of which instructions |
|---|---|---|
| plan | 1,039 | 741 |
| extract | 902 | 528 |
| write | 2,088 | 1,905 |
| answer check (4 of 5 questions) | 285 | 194 |
| **total** | **4,314** | **about 3,370 (78%)** |

Three quarters of a run is the same instructions and schemas sent again; the writer alone is
half, because its prompt and the full answer schema (4,400 characters) describe every block
(tables, steps, trade-offs, glossary) even for a one-number answer. With servers that fall back
to JSON mode, the schema is also repeated in the prompt. A web question could not be measured
(the web is blocked in the test environment).

**Templates** (retriever/framework.py), from existing frameworks: Li and Roth's answer types
(number, date, entity, description), Wikidata's item-property-value model with time and place
qualifiers, 5W1H (when, why, how), HotpotQA's comparison and bridge questions, MECE for
comparisons. Types: quantity, date, attribute, definition, comparison, cause, how-to, bridge,
other. PICO was folded into comparison and cause (fewer types classify better).

**Pipeline:** one classify call (small schema) → code builds slot questions and searches →
files first, then the web → passages (BM25 + meaning) → an extractive reader fills slots with
spans, quoted in their sentence → one extraction call for what it could not fill (and for
definition, cause and how-to, which need sentences, not spans) → write → the same calculations
and answer check. Fact templates (quantity, date, attribute, bridge) use a short answer schema.
"Other", or a template missing its slots, goes to the planner.

**Reader** (`evals/reader_squad.py`, 600 SQuAD 2.0 dev questions, about half unanswerable,
4-core CPU): deberta-v3-base 86.8 F1 (736 MB, only a third-party export without a stated
licence), roberta-base 84.0 (fp32 497 MB; fp16 248 MB gives the same answers), roberta-base
int8 83.5 (125 MB), tinyroberta 82.2 (326 MB) / int8 82.7 (82 MB). Chosen: roberta-base fp16,
the best under 400 MB without loss, run with onnxruntime (74 MB, no PyTorch), as the
`framework` extra.

**Comparison, same model (Qwen3-4B on CPU), same code, the 5 file questions** (the web is
blocked here, so the 6 mixed and web folder questions and all 30 fact questions could not run;
these numbers compare the two modes with each other only, not with gpt-oss-120b runs):

| | plan | framework |
|---|---|---|
| correct | 5/5 | 4/5 |
| sources ok | 5/5 | 5/5 |
| verified ratio | 1.0 | 1.0 |
| tokens per question | 4,314 | 1,728 (-60%) |
| per stage | plan 1,039, extract 902, write 2,088, check 285 | classify 626, write 859, check 243 |
| model calls | 3.8 | 2.8 |
| seconds (CPU) | 152 | 54 |
| statements removed by the check | 0 of 13 | 1 of 5 |

The reader filled all 5 slots (no extraction call was needed). The miss: for "wingspan in
feet", the writer and the calculation were right ("3.2 metres, which is 10.5 feet, calculated:
3.2 m = 10.5 ft"), but the answer check (the same 4B model) judged the one statement unsupported
and removed it, leaving no answer. Plan mode's answer survived the same check.

**Classify alone on all 41 eval questions** (`evals/classify_questions.py`, no web needed):
617 tokens per call, about 580 of them instructions. 40 got a template, 1 went to "other"
(correctly: two questions in one). But the 4B model's slots were often lossy or wrong:
qualifiers dropped ("bones in the adult human body" became "the number of bones"; "Lisbon",
"at sea level, in Fahrenheit" lost), 6 superlative or attribute questions ("capital of
Australia") classified as definitions, comparison attributes such as "why" or "main
differences" that a span reader cannot answer, and all 3 bridge questions with a `first` slot
that was not a question; "years between two dates" is not a bridge at all. The date template
also builds broken questions from verb phrases ("When was the landed on the Moon of Apollo 11?").

Conclusion so far: the token target is reachable (1.5-1.8k on file questions), but slot filling
by a 4B model loses information that the free-form planner keeps, and on these 5 questions
framework mode was one answer worse. Not tuned to the eval set. Open next steps, in order:
1. Single-fact templates: give the reader the user's own question (it is a question-answering
   model), and use slots only to build searches and choose the answer shape; this removes the
   lossy rebuilding of questions.
2. Run both modes on the web and mixed questions (needs a network that allows search and pages)
   and with a stronger model; the classify step is the one most sensitive to model size.
3. The answer check on reader-filled facts: decide whether a statement that restates a span
   with a code calculation should still go to the model judge.

### Answer check: HHEM instead of a model call (2026-12-12, default)

The answer check no longer calls the language model. HHEM-2.1-Open (Vectara, Apache-2.0), a
FLAN-T5-base encoder trained to score whether a premise supports a hypothesis, runs locally as
ONNX fp16 (220 MB) through onnxruntime and the `tokenizers` library, with no PyTorch
(retriever/hhem.py). Each statement is judged against the user's question, its cited quotes and
the statement before it. Copies of a quote still skip the check; a calculated number is checked
by code, and the result and its "(calculated: ...)" note are taken out before HHEM sees the
statement; a sentence whose main clause is the calculation ("The wingspan is 10.5 feet") is
checked by code alone. A writer who typed the number instead of `{result}` is treated the same
when the number is exactly the one code computed; a different number is left for HHEM. If the model or onnxruntime is missing, the answer is shown as not checked. There is
no fallback to the language model.

Measured on RAGTruth (wandb/RAGTruth-processed, MIT), question-answering part. A sentence is
unsupported when it overlaps a span the annotators marked. The head-to-head set is 100 answers,
50 with a marked span and 50 without (`evals/ragtruth_answer_ids.txt`): 715 sentences, 119 of them
unsupported. HHEM uses its own threshold of 0.5. The baseline is the LLM check this replaces:
Qwen3-4B Q4 on CPU with its prompt, one call per answer. The bar was written down before the runs.

| Checker, same 715 sentences | Balanced accuracy | Unsupported caught | Supported wrongly removed | LLM tokens per answer |
|---|---|---|---|---|
| Qwen3-4B, the old prompt | 77.91% | 65.55% | 9.73% | 655 |
| HHEM, sentence alone | 77.24% | 68.91% | 14.43% | 0 |
| HHEM, with question and previous sentence (shipped) | 78.08% | 66.39% | 10.23% | 0 |
| HHEM alone, then with context on what failed | 76.98% | 63.87% | 9.90% | 0 |

- HHEM judged alone failed the bar: it removed 14.4% of supported sentences. Most of those were
  sentences that cannot be judged without the one before ("This will...", "Both countries...").
  Making a sentence self-contained is the published fix (Enoki, arXiv 2609.00581: about +3 F1 on
  RAGTruth). With the question and the previous sentence, HHEM ties the LLM: balanced accuracy at
  least the LLM's, and supported sentences wrongly removed within 2 points (0.5 above). Both gaps
  are within noise for 119 unsupported sentences.
- Setup check: on whole answers HHEM scored 75.08% (model card: 74.28%) on question answering and
  63.59% (64.42%) on summaries.
- A threshold fitted on 1,729 training sentences (0.65) removed 13.9% of supported sentences, so
  0.5 stays. A second HHEM pass on the same input gives the same score; a second pass with more
  context caught fewer errors than one pass with context.
- The fp16 export agrees with the PyTorch model on 99.7% of verdicts (300 pairs) and takes 216 ms
  per statement (377 ms at the 95th percentile) on 4 CPU cores. The int8 copy (110 MB) disagreed on
  14.3%, so it is not used; fp32 is 439 MB. The `tokenizers` library gives the same token ids as
  transformers on 501 of 501 inputs.
- Unit conversions defeat both models, which is why code checks them. "3.2 metres, about 10.5 feet"
  was rejected by both, and HHEM also rejected "0.64 kilograms". With the question in the premise
  and the conversion taken out, the Falcon kite statement scores 0.955 (it scored 0.072 without the
  question, because the quote never names Halvorsen).
- MiniCheck removed from the answer check (2026-12-13). MiniCheck-Flan-T5-Large (the model the
  `minicheck` option used) on the same 715 sentences, threshold 0.5:

  | Checker | AUROC | Balanced accuracy | Unsupported caught | Supported wrongly removed | Seconds per check |
  |---|---|---|---|---|---|
  | HHEM, with question and previous sentence (shipped) | 0.863 | 78.08% | 66.39% | 10.23% | 0.24 |
  | MiniCheck, quotes alone | 0.811 | 75.31% | 73.95% | 23.32% | 0.83 |
  | MiniCheck, with question and previous sentence | 0.814 | 72.79% | 70.59% | 25.00% | 0.83 |
  | HHEM and MiniCheck both fail | | 75.30% | 57.98% | 7.38% | |
  | HHEM or MiniCheck fails | | 78.09% | 82.35% | 26.17% | |

  AUROC does not depend on a threshold, so the gap is the model, not its cut-off. MiniCheck
  caught 19 unsupported sentences HHEM missed, at the cost of 95 more supported ones removed.
  It is also 3 GB and needs PyTorch. Only `hhem` and `off` remain. MiniCheck stays as the
  optional support check on extracted claims (`support_check`, the `verify` extra), a different
  stage this did not measure.
- Reproduce: `uv run --with pyarrow python evals/answer_check_ragtruth.py --model <hhem .onnx>`;
  MiniCheck: `uv run --extra verify --with pyarrow python evals/answer_check_minicheck.py`.
- Size: the model is 220 MB on top of onnxruntime (74 MB), now a core dependency. With the base
  install (202 MB), the search model (30 MB) and the int8 reader (125 MB) the app is about 650 MB.
- Hosted 2026-12-13 at huggingface.co/pranjal278/hhem-2.1-open-onnx, with the model card, the
  Apache-2.0 licence and the export script. The hosted file has the same sha256 as the measured
  one; re-running the export script gave the same weights and the same 99.7% agreement. The
  default `hhem_model` and `hhem_tokenizer` are pinned to the checked revisions.

The 5 file questions (`--only local-founded local-budget local-wingspan local-trip
local-wingspan-feet`, depth quick, Qwen3-4B Q4 on 4 CPU cores), before (the LLM check, this
morning's runs 20261212-101928 and -103244) and after (HHEM, runs 20261212-192808 and -194136):

| | Plan, LLM check | Plan, HHEM | Framework, LLM check | Framework, HHEM |
|---|---|---|---|---|
| Correct | 5/5 | 5/5 | 4/5 | 5/5 |
| Statements removed | 0/13 | 1/13 | 1/5 | 0/5 |
| Tokens per question | 4,314 | 4,029 | 1,728 | 1,485 |
| LLM calls per question | 3.8 | 3.0 | 2.8 | 2.0 |
| Answer-check tokens | 285 | 0 | 243 | 0 |
| Answer-check seconds | (one LLM call) | 0.59 | (one LLM call) | 0.48 |
| Seconds per question | 151.7 | 154.5 | 53.5 | 45.8 |

- Worse: plan mode now removes one statement the LLM check kept, the local-wingspan-feet caveat
  "The original fact provides wingspan in metres, not feet; conversion is required and assumed
  accurate." (HHEM 0.20). It is a remark about the answer, not something the quote says, so
  removing it is defensible, but it is a change from 0 removed.
- Better: framework mode's local-wingspan-feet answer is now correct. The LLM check had removed
  the correct 10.5 ft direct answer.
- Two bugs found by these runs and fixed, with tests: taking out only the value left "The wingspan
  is feet.", which HHEM rejected; and a writer who typed "10.5 feet" instead of `{result}` had the
  number judged by HHEM, which no quote states (0.116), so the correct direct answer was removed.
- Seconds per question are within CPU noise: the same plan run took 185 s and 150 s on two
  earlier tries. The first check in a process also loads the model (about 2.5–3.3 s).
- `evals/answer_check_ragtruth.py`, which uses the product's sentence splitter and HHEM loader,
  reproduces the RAGTruth numbers above exactly.

## Ideas for later

- **A local answer checker (deferred 2026-12-11, may be needed later).** An optional extra that
  replaces the model call, so most questions spend 0 tokens on checking: HHEM-2.1-Open (Vectara, about 110M parameters, Apache-2.0, under 1.5 s on a desktop
  CPU), LettuceDetect (MIT, 149M or 395M; also marks which words are unsupported, which would
  allow highlighting instead of removing), or MiniCheck (already wired; 0.4B RoBERTa/DeBERTa,
  or 770M Flan-T5). All need PyTorch, so it must stay an optional extra. Compare them on the
  saved answers first. Revisit if the model call's token cost is too high in practice.
- **A small model trained for this pipeline.** Fine-tune a small open model (about 1-4B
  parameters) on the pipeline's own steps (extract with exact quotes or sentence ids, say "not
  in the passages" when it is not, fill the JSON schemas), using outputs that passed
  verification from a larger model as training data. Expected gains: faster and cheaper local
  runs and fewer invented details. It cannot remove the model's general knowledge (reading text
  needs it), and the guarantees still come from the checks in code, not from the model. Needs
  Phase 0 evals first, to show it beats an untrained model of the same size.

## How we test

All of this runs from `tests/` (decision 9). Levels: `unit/`, `e2e/` (the real command against
fake servers), `perf/` (`--slow`), `assumptions/` (measured claims against eval results:
`--live` runs the evals first, `--results FILE` checks saved ones, `--baseline FILE` compares
with an older version). Checked on the 2026-12-11 results, the assumption tests flagged the
reader-check crash on `cmp-http3` (fixed since) and 6 of 198 statements with unquoted numbers
(that run predates the answer check).

**Useful and correct**
- Questions with known answers (expanded `evals/`, samples of SimpleQA for facts and FRAMES for
  multi-step questions) and questions with no answer, which must not be guessed.
- A test folder we write ourselves, with facts only in the folder, planted contradictions with
  the web, and outdated facts. Measures: correct answer, local sources used when they had the
  answer, contradictions found and false alarms.

**Citations correct**
- Quote exists: enforced in code.
- Quote supports the sentence: MiniCheck plus a judge model from another family, checked against
  about 100 human-labelled pairs. Report citation precision (citations that support their
  sentence) and recall (sentences with a supporting citation), as in the ALCE benchmark.
- Links land: a browser test opens each highlight link and checks the quote is visible. For
  local files, check that file, page and position point at the exact text.

**Easy to understand**
- Layout rules tested on every change: short answer first and at most 25 words; comparisons
  give a table; how-to questions give steps; no uncited sentence; the contradictions section
  collapsed; fallback text in its own labelled style.
- The existing "understood" check: a reader model given only the rendered answer must state the
  expected fact.
- The reading test from Phase 4.

## Evidence behind the direction (checked December 2026)

- AI search cites badly: Columbia's Tow Center found eight AI search tools wrong on over 60% of
  queries ([CJR](https://www.cjr.org/tow_center/we-compared-eight-ai-search-engines-theyre-all-bad-at-citing-news.php)).
- Google AI Overviews: about 91% correct, but 56% of correct answers were not backed by their
  sources ([Search Engine Land](https://searchengineland.com/google-ai-overviews-accuracy-2026));
  about 11% of checkable claims unsupported or contradicted
  ([WashU](https://source.washu.edu/2026/09/washu-research-finds-gaps-in-google-ai-overview-citations-claims/)).
- Courts: over 2,000 logged cases with AI-fabricated material
  ([Thomson Reuters](https://www.thomsonreuters.com/en/institute/articles/genai-hallucinations)).
- Research papers: fabricated citations in accepted NeurIPS papers
  ([Fortune](https://fortune.com/2026/01/21/neurips-ai-conferences-research-papers-hallucinations/),
  [arXiv 2607.00738](https://arxiv.org/abs/2607.00738)).
- Similar tools are closed or research demos: browser extensions such as AI Fact Checker and
  Verity; open projects such as [Loki](https://www.github.com/Libr-AI/OpenFactVerification).
  "Chat with your documents" tools (NotebookLM, AnythingLLM, Khoj, Open WebUI) do not check
  quotes or report local-versus-web contradictions.

## Status

- [x] v2: verified-quote pipeline, model-made plans, structured answers
- [x] Zero-config install, depth presets, `web`, `setup`, `doctor`, CI
- [ ] Phase 0: measure (baseline recorded 2026-12-13; FRAMES, test folder and citation precision missing)
- [x] Phase 1: stop wasting tokens (measurement waits for Phase 0)
- [x] Phase 1b: close the remaining ways to answer from memory (real-model run 2026-12-13: 42/158 removed, most for incomplete citations)
- [x] Phase 1c: live plan checklist (web and CLI; real runs in both, 2026-12-13)
- [ ] Phase 1e: trust checks (subject, assumption, single source, unreliable sites; built and unit-tested 2026-12-13, real-model run pending)
- [ ] Phase 2: local folders (2a done; 2b-2d to do)
- [ ] Phase 3: fallback model
- [ ] Phase 4: proof against Google
- [ ] Phase 5: follow-up questions
- [ ] Phase 6: `retriever check`, MCP server
- [ ] Phase 7: teaching mode

## 2026-12-20: Phase 6 closed

The final discovery architecture and the numbers behind each choice are in ROADMAP.md, Phase 6.
Two measurements not recorded elsewhere:

- **Rankers on the pages of three PC runs** (6dd43750, 7e63e25d, ac2b7529: 774 of 1,025 candidate
  pages read again in the container, split by retriever, cut as retriever cuts; 133 of 144
  question-runs have the answer in some passage of the pages read). Answer in the first 3: today's
  ranking then (jina turbo) 121; the same model on every passage, no prefilter, 122; MiniLM-L12 121;
  mxbai-rerank-base-v1 120; bge-reranker-v2-m3 124 (1.3 pairs a second, torch); gte-reranker-
  modernbert-base 128 (fp32 ONNX, 6.5 pairs a second; int8 127, 12 pairs a second, its 8 fall from
  132 to 128); extractive readers roberta-base-squad2 122 and deberta-v3-base-squad2 121 (their 8:
  130 and 132); gte fused with deberta 125. gte on the first ranker's top 15 equals gte on its top
  30. The first ranker's top 20 held the answer for all 133.
- **Why older48 did not move on the PC** (6b3ffc8f against 6dd43750, grader of 2026-12-20: 40
  against 41): the same question's candidate pages repeat only 54% (median) from one run to the
  next, two runs of identical settings here gave 42 and 40, and the answer was on a page read for at
  most 44 of 48. A gain of 1 to 4 points on 350 questions is about 1 question on 48.

## 2026-12-19: passage ranking measured on 350 questions (evals/passage_bench.py)

The reranker chosen on 2026-12-15 (jina-reranker-v1-turbo, 19 against 17 of 20 SimpleQA answers) was
checked on two larger pools with retriever's own `select_passages`: CRAG task 1 (198 questions whose
5 web pages hold the answer somewhere; stats tables, news, shops) and 152 of our verified and older-48
questions with the Wikipedia pages their saved runs found. Counted: a chosen passage states the answer
at place 1, in the first 3, in the 8. Sign tests are on the questions where two variants differ.

| Variant (one change against the defaults before) | CRAG place 1 | CRAG top 8 | Wikipedia place 1 | Wikipedia top 3 | Wikipedia top 8 |
| --- | --- | --- | --- | --- | --- |
| before: jina turbo, joined query | 49.5% | 82.8% | 59.2% | 77.6% | 85.5% |
| jina turbo, question alone | 50.5% | 84.3% | 59.2% | 78.9% | 86.8% |
| MiniLM-L6, question alone | 62.1% | 84.8% | 58.6% | 80.9% | 86.2% |
| MiniLM-L12, question alone | 60.1% | 85.9% | 61.2% | 80.3% | 86.8% |
| MiniLM-L6 + gte-modernbert int8 on its top 10 | 61.1% | 86.4% | 63.2% | 83.6% | 86.8% |
| MiniLM-L6 + page titles and headings | 59.1% | 87.9% | 58.6% | 82.2% | 88.8% |
| MiniLM-L6 + heading splits | 58.1% | 83.3% | 59.2% | 79.6% | 84.9% |
| MiniLM-L6 + reference lists below place 3 | 61.1% | 84.8% | 61.8% | 80.3% | 85.5% |
| **after**: MiniLM-L6 + titles + reference lists below 3 | 59.6% | 87.9% | 59.9% | 82.2% | 88.8% |

After against before: CRAG place 1 better on 34 questions, worse on 14 (p = 0.006), top 8 12 to 2
(p = 0.013); Wikipedia place 1 14 to 13, top 3 12 to 5, top 8 8 to 3; the older-48 pages alone (41
questions, Wikipedia only) place 1 80.5% against 82.9% (1 to 2), top 8 97.6% against 95.1%.
Reference lists are moved down only among the passages already chosen: moved before the cut, the
per-page cap dropped simpleqa-3849's answer, which only a References line of its one page held. The fixed grader changes none of
these by more than one question. Seconds for the choice, each alone on 4 cores, first 25 questions of
each pool: before 1.05 (Wikipedia) and 0.53 (CRAG), after 1.01 and 0.62; MiniLM-L6 then gte int8 on
the top 10, 1.84 and 1.28. MiniLM-L12 and gte as a second pass were not better at place 1 and cost
twice the time; heading splits lost answers at place 1 on CRAG (2 to 10 against MiniLM-L6 alone).
Discovery, same day: on 172 held-out questions (Yandex), the question and its keyword query put a
page known to hold the answer in the top 10 for 8 questions the question alone missed, 1 the other
way (p = 0.04), so the keyword query went back for the free engines (keyword_query). A cap of 2 pages
a site would have lost 7 free-run answers found only on a site's third page (heldout-free), so none.

## Working notes, 2026-12-14 to 2026-12-16 (moved from ROADMAP.md)

### Phase 6: discovery, as it stood on 2026-12-16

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

### The old Phase 7 plan: citation, as it stood on 2026-12-16

Superseded by the round design (ROADMAP.md, Design and Phase 7). Kept for the reasons and the
validation it describes; its open parts are listed in ROADMAP.md, Phase 7.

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

## 2026-12-20: Phase 7 closed

The round loop, the quote check and HHEM as a mark were built on 2026-12-15 and 16. The last
piece, remarks, was added: `RoundReply.remarks` holds the model's notes about the sources (what
they leave out, where they disagree), shown under the answer as its note, never cited and never
checked. No model was run for it. The wrong-quote matcher and the near-miss problem moved to
Phase 8, which counts how often each happens with the main model before anything is built.

## 2026-12-20: Phase 9, cross-check, formats and OCR

Built: the terminal picker, single files as sources, cross-check with contradictions shown side by
side, OCR (RapidOCR) and office formats (MarkItDown) as extras. Measured on simpleqa-1715's PDF
(the 12 pages of its cloud fixture, the academia.edu caption page left out, ranked by today's
MiniLM-L6): the answer passage ranked 23rd of 44 with pypdfium2's text and 24th of 42 with
PyMuPDF4LLM's; the PDF alone, 2nd and 3rd; the caption alone as a passage, 39th of 45. MarkItDown's
PDF text had no Figure 5 caption at all. Docling was installed (1.5 GB) and failed to load its models
(PyTorch weights_only clash), so it was not measured. Real files with both extras installed: a
scanned PDF, a PNG, a PowerPoint and an Excel file indexed in 6.8 s, each found by search.

## 2026-12-20: Phases 9 and 10 closed

Phase 9 was marked done by the owner's decision, its measurements (planted contradictions, files
cited from files) left for a main-model run. Phase 10: the fallback model, set in .env and switched
from the menu; one plain call per unanswered part, shown apart as "From an external model, not
checked against a source", never cited or counted as verified. No model was run for either.

## 2026-12-20: Phase 12 built

Follow-up questions as agreed: a memory of fixed size (3 turns of question and 25-word answer, a
100-word summary of the rest), one small call that rewrites the follow-up and decides search,
rework or answered, the top 8 verified facts carried by the cross-encoder's rank, and the pages of
the last 3 turns cached for the passage choice. Citation numbers restart each answer; the memory
lasts one session. Tested offline with a mocked model only: no model was run for it.

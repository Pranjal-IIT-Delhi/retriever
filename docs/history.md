# History: plans, measurements and decisions until 2026-12-13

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

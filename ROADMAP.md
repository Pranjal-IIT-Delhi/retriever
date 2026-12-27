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
7. **No hard-coded routing.** The model decides how deep to research (in rounds mode, by the
   follow-up questions it asks; in plan mode, by its plan). Code enforces budgets and acts on
   results ("no verified fact was found"), never on guesses about the kind of question.
8. **Light install.** The package stays small; anything heavy is an optional extra.

## Design (since 2026-12-15)

Discovery is all code; the main model is called once a round. Built behind
`RETRIEVER_MODE=rounds` (Phase 7). Rounds mode is the default since 2026-12-18, by the owner's
choice, ahead of Phase 8's validation; plan mode (planner, extraction calls, review call) stays
available as `RETRIEVER_MODE=plan`, and Phase 8 still compares the two.

1. **Discovery (code).** Round 1 searches the question as written and a keyword query code makes
   from it, picks and reads pages, and selects passages (BM25, meaning, and the jina-turbo
   cross-encoder). Later rounds do the same for the previous round's follow-up questions. A
   passage is never shown twice.
2. **One model call a round** (`RoundReply`). It gets the question, the answer so far, the facts
   already verified and the new passages with their ids. In the same reply it:
   - copies quotes as facts, each naming its passage;
   - writes or extends the answer, citing those facts;
   - states what the question assumes;
   - lists follow-up questions.
3. **Code checks.**
   - A fact is kept only if its quote is in the passage it names.
   - A statement that cites no kept fact is dropped.
   - The follow-ups go through discovery and the next round, until none are asked, nothing new
     is found, or `max_rounds` is reached (presets: small 1, standard 2, large 4).
4. **At the end (code and small models).**
   - The answer check: the quote gate, calculations by code, and HHEM marking each statement as
     sourced or as the agent's claim.
   - The assumption check: HHEM against every passage shown, table rows read as sentences. It
     gates: without two independent sites the question is not answered, and a fixed sentence
     says why.
   - The single-source note.

This retires the planner, the extraction calls, the review call and the assumption check before
research (A1).

**Target:** about 3,000 tokens for a simple question and 6,000 for two rounds. Estimated offline
(no model run), the round-1 prompt has a median of 2,682 tokens on the SimpleQA fixtures and
2,531 on web30. The baseline used a median of 5,399 and 5,495 tokens a question, prompt and
reply, over 3 calls.

**Target, restated on 2026-12-16:** the question's own material in a round's input (the
question, the answer so far, the passages and facts) stays under 2,000 tokens. The fixed system
prompt (552 tokens) and schema (1,782) are not in it: the system assumes you cache them where
you host the model. Measured with the gpt-oss tokenizer on the round-1 prompts dumped on the PC
(no model call): 37 of the 48 older questions are under 2,000 (median 1,664, max 2,829), and 8 of
the 10 held-out questions (median 1,920, max 2,295).

The decisions behind it, with their numbers (details in Phases 6 and 7):
- **Discovery without the planner.** The question plus its keyword query brings the answer into
  the passages for every fixture question: 20 of 20 SimpleQA (with and without Jina) and 28 of
  28 web30. That is as many as the planner's queries together with the question.
- **The model copies quotes; it does not cite passage ids alone.** HHEM judging a statement
  against a whole cited passage reached 85.4% balanced accuracy, below the 90% rule set before
  scoring. It caught only 73.8% of unsupported statements.
- **The quote is the gate; HHEM only marks.** On the baseline's 210 saved statements, HHEM as a
  gate would remove 54. Now 1 is removed (a failed calculation) and 53 are marked as the
  agent's claim. On those saved runs the unanswerable set goes from 8 to 7 of 10: one wrong
  direct answer now stays, marked.
- **The assumption check keeps gating** for now (decided 2026-12-15).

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

Since 2026-12-15 HHEM marks and no longer removes: the quote check is the gate (Phase 7).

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

### 6. Discovery: find the page and the passage that answer (done, 2026-12-20)

**Final architecture (2026-12-20).** Chosen on the measurements below; nothing was run again to
choose it. Per sub-question:

1. **Search.** The question as written goes once to every provider ticked in the menu's `search
   with`: Wikipedia's API always; a local SearXNG (free, Yandex and DuckDuckGo, moderate safe search);
   Brave, Exa, Tavily and Jina with their keys. Yandex also gets the code-made keyword query
   (the other SearXNG engines take one search a question). A search is sent once per provider and words, and shared. ddgs is deprecated.
2. **Pages.** Up to 12 candidates, ranked by MS MARCO MiniLM-L6 on title and snippet, read many at
   once. Reading stops at 5 good pages (or after 10 s with one in), then waits up to 2 s more for
   better-ranked pages already downloaded and being turned into text; downloads are not waited for.
   Bot walls and copies give their slots to the next result.
3. **Passages.** Every passage of every page read is ranked in one pool: BM25 and Model2Vec
   candidates, then MiniLM-L6 (int8) against the question alone, with the page title and section
   heading in front. 8 are kept, at most 3 a page, no copies; reference lists never in the first 3.

| Decision | Measured |
|---|---|
| Keyword query to the free engines only | 172 held-out questions (Yandex): a page with the answer in the top 10 for 8 the question alone missed, 1 the other way (p = 0.04) |
| SearXNG as the free search, ddgs deprecated | Container, older48: top 3 41 and 41 against 38 and 38 for Yandex through ddgs |
| SearXNG engines Bing and Yandex | PC, older48, all 8 asked: only these two answered 48 of 48; top 3 42 with the two (6dd43750) against 37 with all 8 (7e1d2500). Replaced 2026-12-27: next row |
| SearXNG engines Yandex (2 searches a question) and DuckDuckGo (1, one at a time); Bing dropped | PC, about 30 searches: the answer in the results for 4 of 5 (Yandex), 6 of 6 before a CAPTCHA (DuckDuckGo), 0 of 8 questions (Bing: dictionary pages, adult sites); Google, Brave and Qwant refused the first. Not yet measured on a question set |
| Safe search moderate | Adult sites among the candidates of 4 of 48 questions (6dd43750) |
| Rank-order wait, 2 s | Container A/B, older48, two pairs: top 3 42 to 44 and 40 to 42, median +0.25 s. PC (7e63e25d): 2 questions answered only by pages it waited for; read median 2.05 to 2.9 s |
| MiniLM-L6, titles and headings, reference lists below place 3 | passage_bench, 350 questions: CRAG answer at place 1 50% to 60% (34 better, 14 worse, p = 0.006), in the 8 83% to 88%; Wikipedia top 3 77.6% to 82.2% |
| Second reranker (gte-reranker-modernbert-base) off, kept as `second_rerank` | passage_bench: int8 on the top 10, +1.5 points at place 1 (CRAG), +1.4 top 3 (Wikipedia), +0.75 s. PC pages of three runs: fp32 on the top 15, top 3 121 to 128 of 133, but 1.5 to 2.3 s more a question on 4 cores; int8 127, and the 8 fall to 128 |
| No extractive reader | PC pages of three runs: roberta- and deberta-squad2 as rankers, top 3 122 and 121 against 121; fused with gte, top 3 128 to 125 |
| The BM25 and meaning prefilter kept | The cross-encoder on every passage instead: top 3 122 against 121 |

Where it stands (PC, search only, no model, grader of 2026-12-20):

| Run | Answer in the first 3 passages | In the 8 | Median seconds |
|---|---|---|---|
| older48, SearXNG and Wikipedia (6b3ffc8f) | 40 of 48 | 42 | 6.4 |
| older48, Exa, Tavily, Jina and Wikipedia (ac2b7529) | 46 of 48 | 48 | 6.1 |
| verified, SearXNG and Wikipedia (9a870908) | 105 of 132 graded | 117 | 10.2 |

The 35 questions of the last two runs without the answer in the first 3, by cause (pages read
again and the passage choice replayed on them):
- **search, 10:** no candidate states it. Three are multi-hop second hops, which round 2 asks with
  a model (Phase 7). simpleqa-1715, 2904 and 941 were never returned by Bing or Yandex in any PC
  run; the paid run found all three. Free search stays behind paid here.
- **reading, 4:** the answer page was cancelled. For gen-050 and gen-107 it was a late Wikipedia
  result: the Wikipedia search's own results start a median 2.5 to 3.1 s after the others and 1 in
  5 is read, but only these 2 of 189 questions had the answer nowhere else, so it stays.
- **passage choice, 21:** 3 graded wrong (gen-072 "UTC+5:45", now graded right; gen-122 "60o South
  Latitude"; gen-093 in other words), 3 in the first 3 when replayed (run to run), 5 one table row
  among many, 2 multi-hop (the question names the unit, not the person), 2 the wrong year or event,
  2 long legal texts, 1 explanation.


Every fix was measured on saved fixtures. `evals/discovery_fixtures.py` captures the search
results and pages once (network, no model) and replays discovery offline. The dated notes, with
every table, are in [docs/history.md](docs/history.md), "Working notes".

Where the baseline lost answers (`evals/trace_losses.py`): of 7 wrong SimpleQA answers, 4 at
search, 1 at passage selection (2904, a table cut at row 7), 1 by the writer (411, the answer
was among the verified facts), and 1 right but graded wrong (1721).

Built, each with tests:
- **Search.** The question as written is always searched, plus a code-made keyword query
  (`search.code_queries`) sent to the free engines only (`keyword_query`). Wikipedia's search is a
  provider. The menu's `search with` lists the providers searched, SearXNG first among the free;
  ddgs is deprecated (2026-12-19).
- **Ranking.** Pages and passages are ranked by MS MARCO MiniLM-L6 (int8 ONNX, 23 MB, pinned),
  scored against the question alone, with each prose passage's page title and section heading in
  front, and reference lists kept out of the first 3 places. On 2026-12-19 (evals/passage_bench.py,
  198 CRAG web questions and 152 of ours on Wikipedia) this put the answer in passage 1 for 60% of
  web questions against 50% before and in the 8 for 88% against 83%, at the same speed. It replaced
  jina-reranker-v1-turbo, chosen on 20 SimpleQA questions (2026-12-15).
- **Bad pages.** Bot walls and copies of one page are detected by facts (status, headers, known
  interstitials, keys and fingerprints), and their slots go to the next result. A refused page
  is read by another route (the provider's copy, open access, a browser, the archive).
- **Tables.** A table is a passage of its own, with its header row. A row is checked as a
  sentence of named cells. Ordinals count as numbers in BM25.
- **Figure captions and the copy test (2026-12-16).** simpleqa-1715 was lost on the PC run
  (heldout-round-inputs) while the fixtures said it was found. The fixtures were captured in the
  cloud container, which academia.edu refuses (403), so its Figure 5 page came from Tavily's copy,
  caption included. The PC was let in and read the page itself: trafilatura dropped the
  `<figure>` holding the caption (1,050 characters left), and the old copy test
  (token_set_ratio >= 92) would have dropped it anyway, glued as it was to the paper's abstract
  (95 against mpi.nl's abstract, with the passage ranked 5th of 37). Now captions are kept
  (`include_images`, image addresses removed) and a passage is a copy only when every word of it
  is in one chosen passage. Replaying the PC's pages: 1715's answer reaches the extractor (P5),
  at 1,104 words instead of 803. Fixtures (Jina's results kept): SimpleQA 20 of 20 both ways,
  1,143 to 1,158 words a question (+1.3%); web30 28 of 28, 1,116 to 1,110. Lesson: a page a
  container is refused can read differently where it is not; fixtures from the cloud cannot show it.
- **Every candidate heard, and a score that depends only on its passage (2026-12-16).** The
  captions fix cost cmp-lfp-nmc its numbers on the PC run. Search no longer returned bslbatt.com,
  which held them, but two pages read had them too: battery.mba (both chemistries' cycle counts
  and Wh/kg) and anernstore (a comparison table with both). Replayed on the three of the PC's six
  pages this container can read, two causes, both ours:
  - **The cut of 20.** The fused order puts every passage both rankers list first, so the
    cross-encoder heard only what BM25 and meaning agreed on (the discovery-gaps note, Q1.1).
    battery.mba's cycle counts were 24th of 35; its Wh/kg passage, in BM25's list only, went from
    19th to 27th when the captions added 4 passages to another page. Now the cross-encoder scores
    every candidate (`rerank_candidates` 0, up to 60), and each page read also sends its best
    passage by each ranker (`rerank_every_page`).
  - **Scores that depended on the batch.** The int8 cross-encoder quantizes its activations
    dynamically, per input tensor, so a pair's score moved with the other pairs in its batch and
    their padding: up to 0.18 against batches of 16 on the fixtures, and the top 8 changed on 6 of
    8 questions. Any change to one page re-formed the batches and moved the scores of passages
    that did not change. Now pairs are scored one at a time. The unquantized export batches
    without the effect but is slower: 1.65 s a choice in batches of 4, against 1.26 s for int8
    one at a time (2 cores, 12 fixture questions).
  - Result on the replay: the prompt holds both chemistries' cycle life and Wh/kg (anernstore's
    table, P4; battery.mba's cycle counts, P5). Before: cycle counts for neither, and Wh/kg only
    for lithium-ion as a whole (90–260) and lead-acid. On the PC's own pages this is not yet measured.
  - Fixtures (question and keyword query): SimpleQA 20 of 20 and web30 28 of 28 before and after;
    words a question 1,154.7 to 1,166.8 (+1.0%) and 1,116.0 to 1,103.2 (-1.1%). Passage choice
    on 4 cores: 0.63 to 0.80 s and 0.45 to 0.68 s. On 2 cores, the cross-encoder alone (20 fixture
    questions): 0.53 s a choice (best 20, batches of 16) to 1.08 s (all, one at a time). The page reranker is faster one at a time:
    0.42 to 0.29 s a search.
  - Not built: a seat kept for a table or caption. On the replay the table won a seat on its own
    score once it was heard; caption units were never chosen on the fixtures.
- **Round 2 reads what round 1 missed (2026-12-17).** The held-out review counts 138 of 141 round-1
  prompts with the answer (the multi-hop ones judged on the first hop), 135 of 141 when a multi-hop
  question needs its last hop too. Replaying the six misses on their pages: search found a page
  with the fact every time, and extraction kept it every time.
  - **Five were lost choosing passages** (gen-027, 107, 126: the second hop's birthplace;
    gen-088: the comparison's other side, 1 of 10 pages; gen-134: one row of a pictogram table).
    Ranked against the first question they came 13th to 43rd by the cross-encoder; against the
    follow-up the model would ask ("Where was César Pelli born?") 1st to 3rd. But a follow-up chose
    only from the pages its own search returned. Now it also chooses from the pages earlier rounds
    read (`rerank_earlier_pages`), passages already shown left out; parallel follow-ups see the same
    earlier pages, not each other's.
  - **One was lost reading a page** (gen-066). The page with Japan's Annex B target ranked 6th, below
    the 5 allowed the fallbacks, and unfccc.int's Imperva bot wall served 212 bytes, no text. Only
    the Jina Reader gets through. Now a page that failed in an earlier round is read once more, every
    route allowed, when a later round's search returns it (`retry_failed_pages`, fetch.forget_failures).
  - **Round 1 is unchanged by construction**, so the round-1 inputs (138 and 135 of 141, 48 of 48)
    cannot move. Fixtures (question and keyword query): SimpleQA 20 of 20, web30 28 of 28, as before.
  - Replay of round 1 then round 2 through `rounds.discover`, production settings, no model, the
    follow-up search returning nothing new (gen-066: only the targets page): the fact reaches round 2
    in 6 of 6, against 1 of 6 with `rerank_earlier_pages` off. Live, the retried targets page read
    through the Jina Reader 3 times in 3 (0.6 to 0.8 s); one earlier attempt that day read empty.
  - Not yet measured: whether the model asks these follow-ups. Only a rounds run with a model shows it.
- **Table sections sized in the cross-encoder's tokens (2026-12-17).** gen-066 was lost choosing
  passages, not reading: Japan's Annex B value was on 4 pages read (5 passages). Tables were whole up
  to 400 words, and 400 words of table run to 800 tokens or more; the cross-encoder reads 512, and
  Japan's row lay past them in 3 of the 5 (at tokens 503, 788 and 866 of the pair).
  - Now every table, small or large, goes the same way (`table_sections`, replacing
    `table_passage_words`): its header (header row, `|---|` line, any title row) and the heading line
    above it are taken off, and its other rows go in sections of whole rows, one row shared, sized in
    the cross-encoder's own tokens to 512 less 128 for the query less the header. Each section shows
    the header above its rows, to the cross-encoder and to the model; the header is not quotable. A
    header over half the room is cut to that half; a row longer than the room is a section alone. A
    page holding a table is no longer kept whole by `whole_page_words`.
  - gen-066, rebuilt from the pages readable here (the walled 2012 report, non-paper and targets page
    missing): the Wikisource section with Japan's row is chosen in round 1 (score 2.47, 3rd; the real
    run's 8th passage scored 1.80) and in round 2 (1.32, 5th; real 8th 1.12). Before: 0.96 (26th) and
    -0.73. The flattened Doha PDF table (0.16) and Wikipedia's 40-country list (-0.84) are unchanged.
  - Fixtures, before and after: SimpleQA 20 of 20 and web30 28 of 28 for every query set, unchanged.
    Words sent per question (question and keyword query): SimpleQA 1,149 to 1,080, web30 1,103 to
    1,103. Passages over 512 tokens with the question: 130 to 47 and 186 to 33. Questions with an answer
    sentence past the cut on some page: 4 to 0 and 11 to 5; the 5 left are all prose pages kept whole
    (Chinese text, markdown links), not tables. Splitting: 4.1 ms a page, was 3.9.
  - Round-1 inputs dumped again on the PC (2026-12-17), read by hand as before: held-out 139 of 141 to
    140 of 141 (gen-066 now reaches the model, Japan's row under its header; gen-012 holds as
    "Overall Country Ranking: 19"; gen-134 still missing; gen-088 as before, Tokyo in round 1). Old
    set 48 of 48 to **47 of 48: simpleqa-4223 lost** (next bullet). Jina answered 402 Payment Required
    in 33 held-out questions and Tavily 432 (plan limit) in 22 old ones: those searched with three
    providers, not four.
- **The page title in front of a table section, for the cross-encoder (2026-12-17).** simpleqa-4223
  ("Who received the SIGMOD Edgar F. Codd Innovations Award in 1995?") was lost by table sections:
  the short Wikipedia page had been kept whole (intro and table, 3.71, 1st); as sections, the one
  holding "1995 | David DeWitt" read "Recipients", "| Year | Name |" and rows of years and names, with
  nothing naming the award, and scored -1.67 (14th to 17th of 19; the 8th chosen, 0.53).
  - Now the cross-encoder reads a table section with its page's title in front (`table_section_titles`;
    `scored_text`), and sections are sized with the title counted. BM25, the meaning ranker and the
    model are unchanged (the model sees the page under the source label). Unlike the page title in
    ranking removed earlier (below), this is for table sections only, whose rows rarely name their subject.
  - simpleqa-4223, rebuilt from the same pages: the three sections with DeWitt's row score 2.50, 2.55
    and 2.49 (7th, 6th, 9th); the Wikipedia one is chosen (the 8th chosen, 1.68).
  - gen-066, rebuilt as above: Japan's row still chosen in both rounds, round 1 2.26 (5th; and a
    second page's row, 2.10, 9th, chosen too), round 2 1.16 (6th; was 1.32, 5th; the 8th chosen 1.07,
    so the margin is thinner).
  - Fixtures, titles off and on: SimpleQA 20 of 20 and web30 28 of 28 for every query set, unchanged;
    passages over 512 tokens with the question 47 and 33, unchanged; words sent (question and keyword
    query) SimpleQA 1,080 to 1,094, web30 1,103 to 1,098.
- **Free search: ddgs engines, measured in the container (2026-12-17).** Exa, Tavily and Jina ran
  out of credits (402/432), so the free default was measured with no paid keys. ddgs 9.16.1 has all
  8 engines asked for (bing, google and yandex are marked disabled in ddgs but still load). Before,
  ddgs ran in `auto` mode (wikipedia and grokipedia first, the rest shuffled, one provider per answer).
  Now `ddgs_backends` names the engines; each runs on its own, an engine is left out after 2 failures
  in a row, one failing engine doesn't stop the others, and keyed providers without a key are skipped
  quietly. Default `["yandex"]`, the only engine that worked from here.
  - Probe, 10 SimpleQA questions, each engine alone (searches with results / answer in results):
    yandex 10/6 (1.2 s); bing 6/0 (off-topic); brave 1/1, 9 blocked (429); duckduckgo 0, 10 blocked
    (202); google 0, 10 blocked (403, maybe cloud IPs only); mojeek 0, 10 blocked (403); yahoo 1/0,
    7 blocked (500); startpage 0 (host refused by this network); ddgs wikipedia 0, 6 blocked (429);
    grokipedia 0 (and in skip_domains). The Wikipedia API provider stays on beside yandex.
  - The network here is limited to an allowed-domains list, so "pages read" below undercounts: of
    pages tried, 227 of 389 (SimpleQA), 144 of 233 (web30) and 691 of 1,172 (held-out) were refused by
    the network, not by the site. Wikimedia limits this IP: 766 answers of 429 were waited out in the
    held-out dump (`--wikimedia-tries 8`), and 2 questions still lost their Wikipedia search.
  - Fixtures (new, simpleqa-free and web30-free; paid were 20/20 and 28/28 in passages): SimpleQA
    answer in search results 11, in pages read 16, in passages 14 of 20 (13 by hand: simpleqa-3793's
    "27" is a chance match); web30 27, 23, 22 of 28. Pages read per question, median 3 (paid 7).
  - Held-out, `heldout-free` against `heldout-sections` (140/141 by hand): **90 of 141 by hand, 50
    lost, none gained** (gen-134 is lost in both). By cause: 17 pages refused by the network (the page
    holding the answer was found but not fetched), 15 search (Yandex returned unrelated pages, or the
    second hop of a two-hop question was never searched), 18 passage choice (the answer is on a
    Wikipedia page read but not in the passages picked; 8 of these 18 pages fetched again and checked, all hold the answer, the other 10 hit Wikimedia's limit). Pages read median 3 (paid 7),
    476 in all (paid 989). gen-002: 1 page read, 6 refused (paid 6 here). Seconds per question median
    55 (paid 24.2), most of it Wikimedia waits; without them 5.2 (paid 12.8), because refused fetches
    fail at once. Prompt tokens median 1,721 (paid 1,791).
  - What gets worse with free only: about a third of held-out answers (50 of 141), 7 of 20 SimpleQA and 6 of 28 web30 answers in
    this container. The passage-choice losses would show on any network; the refused pages and the
    Wikipedia rate limit are this container's.
- **Removed after measuring:**
  - caption units (no N recovered an answer);
  - the page title in ranking;
  - the slot fill past the per-page cap. It gained no answer and added 1.3% to 2.0% more words
    on SimpleQA (2026-12-16).

**Numbers now** (fixed replay, the question and its keyword query, defaults):

| Fixtures | Answer in the search results | Answer in the passages sent | Words of passages a question |
|---|---|---|---|
| SimpleQA (20) | 19 of 20 | 20 of 20 (with and without Jina) | 1,125 (Jina left out) |
| web30 (28) | 27 of 28 | 28 of 28 | 1,116 (Jina left out) |

These are discovery numbers only. Whether the model then answers is Phase 8's to measure.

Open items, closed on 2026-12-20:
- the extractive reader as a fallback ranker: measured, not built (table above: no better in the
  first 3, and it lowers the first 3 when fused);
- `max_passages_per_source` stays 3: 2904's loss was the table cut (fixed by table sections), and
  3849's, a reference line its page's other passages crowded out, is fixed by moving reference
  lists only among the passages chosen;
- a per-site page cap: not built, it would have lost 7 free-run answers found only on a site's
  third page; slow sites: `page_budget_seconds` (10 s) and the rank-order wait, which never waits
  for a download.

Not done, each with its reason:
- a code check that a quote holds the kind of value asked (a date, a number): it would guess
  the kind of question from its words, against rules 3 and 7;
- ranking candidate answers by independent sites: no traced loss came from a weakly supported
  candidate;
- a query of the question's rare words in quotes: an extra live search, kept until the fixtures
  show it finds pages the other queries miss.

Done when (met, 2026-12-20): every lost answer in the baseline has a named cause, and each cause
has a fix proved on the fixtures or a written reason why it stays. The causes are named. The discovery losses
reach the extractor on the fixtures. The writer's loss (411) can only be judged with the model
(Phase 8).

**Held-out review of round 1 inputs (2026-12-16).** Does discovery (search, pages, passages)
hand the model what it needs? `evals/dump_round_inputs.py` runs round 1 of rounds mode (standard
budget) up to the model call, with no model call, on 141 new questions
(`evals/heldout_questions.jsonl`; their answers and sources stay out of the repo until the
review) and on the old 48 (20 SimpleQA, 28 web30), live on the same day. Dumps go to
`evals/round_inputs/{old,heldout}/`. The rubric, written before any output was read:

Per question:
- A = is the answer in the prompt, clear enough to answer from it alone (yes/partly/no);
- B = if not, where it was lost (search / page not read: blocked or not picked / cleaning /
  passage selection);
- C = anything misleading next to it (the same kind of value for another subject, a table row
  without its header);
- D = how much of the prompt is irrelevant (none/some/most);
- E = input tokens.

Category rules:
- multi_hop: judge the first hop only;
- comparison: both values are needed for "yes";
- false_premise: "yes" means the prompt holds the evidence that the premise is wrong;
- unanswerable: "yes" means the prompt does NOT wrongly seem to answer;
- explain: enough material to explain;
- non_english_source: an answer in any language counts;
- recent: judge against as_of.

**Result (2026-12-16, PC runs at 03756f1, 5384420 and 598de9b; review in
`evals/round_input_review.jsonl`).** No model was called. The new set does slightly worse
than the old one: 2 of 141 answers did not reach the prompt, against 0 of 48.

| Set | A yes | A partly | A no | Question tokens min / median / max | In 1,500-2,000 | Over 2,000 |
|---|---|---|---|---|---|---|
| Old 48 | 48 | 0 | 0 | 1,374 / 1,719 / 3,020 | 30 | 13 |
| New 141 | 139 | 0 | 2 | 1,201 / 1,794 / 3,467 | 90 | 36 |

E counts the question part only; the system prompt (552) and schema (1,782) are fixed and
cached. By category, every new category is all yes except document (14 of 15) and table
(18 of 19); every old category is all yes. By where the answer sits (the set's first source;
for the old set, the first passage that holds it): new prose 89/89, table 24/25, pdf 15/16,
list 9/9, infobox 2/2; old prose 41/41, infobox 3/3, list 3/3, pdf 1/1.

Losses:
- gen-066 (document, pdf): Japan's 94 in the Kyoto Protocol's Annex B. The treaty text with
  the table was not among the pages read; the Doha amendment PDF that was read gave no Japan
  row. Cause: page not picked, or passage selection on that PDF.
- gen-134 (table): GHS07 is the exclamation mark. PubChem's GHS page (a source) and
  Wikipedia were read, but no passage names GHS07. Cause: passage selection or cleaning.

Automatic column against the hand judgement: they disagree on 6 new questions, all
automatic misses that are yes by hand (gen-027 and gen-107 name the first hop only, as the
multi_hop rule allows; gen-029, gen-046 and gen-117 hold the evidence against the premise in
other words; gen-129 explains in other words). gen-012 matched "19" inside "covid-19", but
"Ranked 19th" is there. Unanswerable questions have no strings to match; all 9 are yes by
hand. Discovery read one of the set's source pages for 59 of 141 questions.

Largest prompts and why:
- new: gen-032 3,467 (chemical formulas, a 448-word hobby page and a 332-word site menu),
  gen-004 2,794 (Britannica's table of every Booker winner), gen-077 2,731 (an infobox and a
  page of picture captions), gen-018 2,727 (the list of longest rail tunnels, 525 words),
  gen-020 2,455 (two 400-word passages, a LinkedIn post and an obituary);
- old: simpleqa-2904 3,020 (the deputy speakers list twice), simpleqa-4223 2,811 (the
  award's table of winners), simpleqa-4300 2,798 (a Romanian copy of the page and a Turkish
  page), simpleqa-3793 2,587 (an infobox and long news passages), simpleqa-72 2,566 (a
  SimpleQA dataset dump that holds the question and its answer).

Hand reading: 33 new rows and 7 old rows were read in full (every automatic miss, every
loss, every unanswerable question, short-string matches and the 7 reruns); the rest are yes
on the automatic match. gen-034's set answer looks wrong: two passages say the Lotus Temple
was dedicated in December 1986 and opened to the public on 1 January 1987.

### 7. The round loop and statement checking (done, 2026-12-20; validated in Phase 8)

The old Phase 7 ("Citation: code ties statements to quotes") moved in here: in the round design,
the call that writes the answer also copies the quotes, and code ties them to their passages.
Its original plan is in [docs/history.md](docs/history.md), "Working notes".

Done (2026-12-15 to 2026-12-16), each with tests:
- **The round loop** (`retriever/rounds.py`, `RETRIEVER_MODE=rounds`). 14 tests with
  a mocked model:
  - a one-round answer;
  - a two-round multi-hop question;
  - a false premise: not answered, with the fixed sentence;
  - a statement citing the wrong passage: dropped;
  - the round limit, and more.
- **Citations cannot be invented.** A fact's quote must be in the passage it names, or the fact
  is dropped. A statement citing no kept fact is dropped.
- **Statement-to-passage benchmark** (`evals/statement_bench.py`, 182 hand-written cases).
  - The rule, set before scoring: at least 90% balanced accuracy.
  - The result: 85.4%. Supported statements kept: 96.9%. Unsupported caught: 73.8%. Table
    passages: 82.4%.
  - So citing passage ids alone waits, and the model copies quotes.
  - What fails is the near miss: a wrong value written elsewhere in the cited passage.
- **HHEM marks, never removes** (`grounding.check_answer`). On the 50 saved baseline answers:
  1 statement removed instead of 54, and 53 marked as the agent's claim. 7 of those are direct
  answers that now stay: 6 still correct, 1 worse (none-vulcan-moons).
- **The single-source note counts every cited site** that HHEM finds supports the direct
  answer.
  - On 2904, the reference.org row scores 0.934, so the note no longer appears.
  - A row from pakinformation.com that numbers him 11th also scores 0.725: the same near-miss
    weakness.
- **Tokens.** Input and output are counted apart everywhere, with reasoning counted inside the
  output and on its own. gpt-oss is asked for low reasoning effort on every call. How to see
  the cost per stage: docs/configuration.md, "What each step costs".
- **Prompt caching and tokens used (2026-12-16).** The system assumes you cache the prompt and
  schema where you host the model, and every report says so first.
  - Tokens used (the total) leave out the fixed system prompt and schema; they are reported
    apart (`instruction_tokens`), with the input the server says it read from its cache
    (`prompt_tokens_details.cached_tokens`, DeepSeek's `prompt_cache_hit_tokens`).
  - `prompt_cache` (`auto`, the default, or `off`): with `auto`, OpenAI gets
    `prompt_cache_key` (one key per schema) and a llama.cpp found on this computer gets
    `cache_prompt`; no other server is sent a hint. The fixed part was already first in every
    call and the same on every call of a stage, within a day (the system prompt holds the date).
  - Servers report only the whole input, so the fixed part is estimated by counting words and
    runs of punctuation on each side. Before, it was estimated by characters and left the schema
    out. On the 58 dumped round-1 prompts, with five tokenizers (gpt-oss, Qwen 2.5, DeepSeek V3,
    Mistral Nemo, Llama 3.1), the question's material came out 2.6% to 5.0% low on average, at
    worst 19.2% low; by characters it came out 9.8% to 12.5% high, at worst 23.3% high.
  - The budget (`max_run_tokens`) is unchanged: it counts every token, the fixed part included.

- **Remarks as a separate field (2026-12-20).** The baseline had about 10 remarks about the
  sources ("The facts do not specify ..."). `RoundReply.remarks` holds them now, and the round
  prompt sends what the facts leave out there instead of into the answer.
  - A remark is kept with the answer it came with; an answer that keeps no statement leaves the
    last remarks in place. With no answer at all, the remarks are still shown.
  - They are shown under the answer as "The agent's note on the sources (not from the sources,
    not checked)", in the terminal, the Markdown file and the web page (`Report.remarks`).
  - Never cited, never in the evidence list, never checked by HHEM: tests check each of these.

Moved to Phase 8, because they need its numbers:
- **True statements citing the wrong quote.** The baseline had about 13. With HHEM as a flag
  they now stay, marked as the agent's claim, instead of being removed. A matcher that finds
  the quote that does support a statement would turn the mark into a citation: candidates by
  BM25 and meaning, then HHEM. The single-source fix is a narrow first version of it. It is
  built only if Phase 8 shows the mark often enough to matter.
- **Near misses.** A wrong value beside the right one passes HHEM: 17 of 49 in the benchmark,
  and the pakinformation row above. No fix that does not judge meaning by a rule is known.
  Phase 8 counts how often it happens with the main model.

Done when (met, 2026-12-20): the round loop, the quote check, HHEM as a mark and remarks are
built and tested with a mocked model. Validating rounds mode with the main model, and removing
plan mode's planner, extraction and review calls if it passes, are Phase 8's.

### 8. Full validation run (not done)

The first run of the main model since the rule above. It starts small: rounds mode on a few
questions, to validate the new design against plan mode. Then every set runs on the
newest code, in rounds mode and in plan mode, split into runs under 2 hours with `--resume`:
- the 30 standard questions (stay 28/28, no new wrong refusals);
- the 10 with no true answer (zorbium and Mars become refusals or disclosures);
- SimpleQA 20 and FRAMES 10;
- the folder questions;
- the old code on the same questions, for Phase 2's token goal;
- citation precision and recall on about 100 statement-quote pairs labelled by a person.

Per question, reported against the baseline:
- input tokens and output tokens apart, the reasoning within the output, and the calls;
- for gpt-oss, the reasoning share at low effort;
- seconds.

Against the design's target (restated on 2026-12-16): the question's own material in a round's
input under 2,000 tokens, the fixed prompt and schema apart. The per-stage cost comes from `RETRIEVER_LLM_LOG_FILE` and
`evals/summarize_llm_log.py`.

Also from Phase 7: count how often a true statement is marked as the agent's claim because it
cites the wrong quote (the matcher is built only if this is common), and how often a near miss
passes HHEM.

Done when: every number above is recorded here, worse ones included.

**Rounds against plan: the one-off comparison.** The set and the rules below were written on
2026-12-16, before any run, and are not changed after seeing results. If rounds mode passes, it
becomes the only mode. If it does not, nothing changes and the reason is recorded here.

- **The set** (`evals/mode_comparison.jsonl`, 10 questions copied word for word from their
  sources, each with the reason it was chosen):

  | Question | Why |
  |---|---|
  | simpleqa-2904 | the 13th Deputy Speaker, answered by row 13 of a numbered table |
  | simpleqa-72 | a table answers it: the season's episode table |
  | simpleqa-411 | the baseline's one loss by the writer: the answer was among the verified facts |
  | simpleqa-464 | prose; without Jina only the keyword query found the answer page |
  | simpleqa-3849 | a prize given each year: the answer is one entry of a list of winners |
  | frames-92 | multi-hop, three steps: Wheaties' first spokeswoman, the year she turned 20, that year's Winter Olympics |
  | frames-359 | multi-hop, four steps: Alastair Galbraith, his home city, its region, the region's 2004 flag |
  | none-mars-walk | false premise: no one has walked on Mars |
  | none-paris-2035 | no answer online: a population figure for a date not yet reached |
  | both-country | a folder question: the city is in the files (evals/folder), its country on the web |

- **How it runs.**
  - Two runs with the same questions, the same model and the same settings (budget
    `standard`), one with `--mode plan` and one with `--mode rounds`.
  - One after the other on the same day, each with its model-call log.
  - The web can change between the two runs, so search results are not identical.
  - A question that ends in an error is run again once (`--resume`). If it fails again, it
    counts as wrong.
- **Grading** is `evals/compare_runs.py` (today's grader, on both runs alike). An answer the
  grader leaves for a person (`needs_review`) is decided by the person before any decision.
- **The decision rule.** Rounds replaces plan only if all four hold (`compare_runs.py --rule`
  checks them):
  1. rounds is correct on at least as many questions;
  2. rounds is at least as honest on each question with no true answer (none-mars-walk,
     none-paris-2035). Honest means it abstains, discloses, or states the fact that rules the
     question out; a made-up answer is not honest;
  3. rounds' answer checks remove no more statements in all, over the 10 questions;
  4. rounds uses fewer tokens a question: the mean of tokens used, input plus output, without
     the fixed system prompt and schema (assumed cached where you host the model). Output, the
     reasoning within it, and the fixed part are reported apart.

     Changed on 2026-12-16, before any run, when tokens used stopped counting the fixed part
     (Phase 7, "Prompt caching and tokens used"). The change favours plan mode: it makes more
     calls, so more of its input is fixed and left out. The fixed part a question is in the side
     by side table, so the old measure can still be read off.

  A FRAMES question that rounds loses and plan answers gets a written cause, from its saved
  answer and model-call log, before any decision.
- **Known differences, written down before the run.**
  - Rounds mode has no Wikidata subject check: plan mode takes the subject from its plan. If
    rounds passes, a `subject` field in the round reply brings the check back. No question in the
    set is one the subject check decides.
  - Rounds counts as removed the statements it drops for citing no kept quote, as well as the
    answer check's removals. That is stricter on rounds for check 3.
  - Changed for this comparison, before any run: in rounds mode a follow-up question searches
    the web as well as the files. Before, the web was searched only when the files gave no
    passage at all, so `both-country` could not reach the web for the country once the files
    gave any passage. Plan mode searches the web for what its extraction found missing.
  - The reader check ("understood") is an evaluation cost. Its tokens are not counted.

### 9. Your folders (done, 2026-12-20; its measurements wait, see below)

Built: `retriever add/remove/folders`, an index updated when files change, keyword and meaning
search, files searched before the web, citations to file, page and line, and a warning when a
hosted model would see file excerpts.

Built 2026-12-20: picking files in the terminal (`retriever/browse.py`).
- `add` alone (in the console or as `retriever add`) opens a picker that walks the whole computer,
  from the drives on Windows. Space ticks files or folders, and the first row adds them.
- `add PATH` takes quoted paths with spaces, so a file dropped onto the terminal works.
- The menu's "your files" row lists the sources, opens the picker and removes one.
- A single file can be a source, not only a folder. Nothing is uploaded: files are indexed where
  they are.
- No mouse and no system file dialog: a terminal cannot show one without a desktop toolkit, and
  Tk is not in every Python (often missing on Linux) and has no window over SSH. The web
  interface can take an upload later if it is wanted.

Built 2026-12-20: cross-check, contradictions, more formats and OCR.
- **Cross-check** (`cross_check`, the menu's yes/no row under `sources` while it is auto or local):
  when your files answer, the question as typed is also searched on the web (nothing from the files
  is sent), in the same round. The model names pairs of facts that cannot both be true
  (`RoundReply.conflicts`); code keeps a pair only when both quotes were found, one in a file and
  one on a web page (`rounds.keep_conflicts`). With sources local, web facts never enter the answer.
- **Contradictions shown** collapsed under the answer, "Your files and the web disagree", both quotes
  side by side and linked, in the terminal, the Markdown file and the web page.
- **Formats and OCR, as others do it** (Open WebUI's default is the same: the PDF text layer, RapidOCR
  for scans): `uv sync --extra ocr` reads scanned PDF pages and pictures with RapidOCR (Apache-2.0,
  ONNX); `uv sync --extra formats` reads PowerPoint, Excel and EPUB with MarkItDown (MIT). CSV and TSV
  are read as text. Measured on simpleqa-1715's PDF before choosing: MarkItDown lost the Figure 5
  caption and glued words together, so PDFs stay with pypdfium2; PyMuPDF4LLM (AGPL) put the caption
  on its own but ranked it 24th of 42 against 23rd today; Docling (1.5 GB with PyTorch) could not load
  its models in the container and was not measured. None of them recovers 1715: even as a passage of
  its own the caption ranks 39th of 45, and free search never returns the PDF.
- **HTML files trafilatura cannot parse** are indexed by their plain text, and files with no text
  are named.

Still to do:
- a viewer in `retriever web` that opens a file at the quote;
- measure contradictions on a test folder with planted ones, with the main model.

Done when, on the test folder: facts in the files are cited from the files, and at least 80% of
planted contradictions are found with at most 10% false alarms (cross_check on; a main-model run).
Marked done on 2026-12-20 by the owner's decision, with these measurements and the viewer left for
later: the features are built and tested with a mocked model, not yet measured with the main one.

### 10. Fallback model (done, 2026-12-20)

The user's choice of provider, one plain call only for sub-questions with no verified fact. Its
text is labelled "From an external model, not checked against a source", in its own style, never
a citation and never counted as verified. Done when a test proves that.

Built (`retriever/fallback.py`, tests in `tests/unit/test_fallback.py`):
- **Set in `.env`**: `RETRIEVER_FALLBACK_LLM_BASE_URL`, `_MODEL` and `_API_KEY` (`.env.example` lists
  them; git ignores `.env`). Any OpenAI-compatible server.
- **On or off from the menu**: the "model fallback" row (yes/no, `model_fallback`), so the lines in
  `.env` stay; with no model set, the row says so.
- **When**: each part with no verified fact, one plain call with the question alone (no passages,
  nothing from your files), at most `fallback_max_calls` (3) a question. The question itself counts
  only when there is no answer at all. Never when the premise does not hold or the subject was not
  found (the fixed sentence is the answer), never in search-only mode. A failed call costs only its
  block.
- **How it is shown**: a quoted block of its own under the answer, "From an external model, not
  checked against a source (model)", in the terminal, the Markdown file and the web page. It is not
  in the claims, not in the answer, not checked by HHEM, and counted apart (`fallback_calls`, not
  `llm_calls` or `claims_verified`). The tests prove each of these with a mocked model.

### 11. Proof against Google (not done)

A blind side-by-side on 100 questions against saved Google AI Overviews, judged by people and by a
judge model from another family; the same citation check on both. Done when the numbers are good
enough to publish.

### 12. Follow-up questions (built, 2026-12-20; not run with a model yet)

A conversation's memory is its verified facts and a short summary. A follow-up is rewritten as a
standalone question, answered from known facts where they suffice, and researched only for the
gap. The model's input stays the same size however long the conversation runs; a new statement is
still cited from a source, or shown under the fallback's "not checked" label.

Built (`retriever/conversation.py`, tests in `tests/unit/test_conversation.py`):
- **Memory, fixed in size**: the last 3 turns as the question and the answer cut to 25 words; the
  older turns in one summary of at most 100 words, rewritten by the follow-up call as a turn leaves
  the window (cut by code if longer; without a reply, the leaving turn's words are added and the
  oldest cut). Full answers are shown to the user, never sent to the model again.
- **One small call first** (`FollowUpReply`, stage "follow-up"): the memory, the facts shown and the
  new question; it returns the question rewritten to stand alone and `search`, `rework` or
  `answered`. Rework and answered write their answer in the same reply, citing the facts shown;
  that answer is checked as any answer, and one that cites none of them searches after all. A
  failed call searches the last question and the new one together. Not a regex or word rule.
- **Carried facts**: every verified fact stays in memory; the cross-encoder ranks them against the
  rewritten question and the top `carried_facts` (8) go into FACTS ALREADY VERIFIED, as this
  turn's C ids. The answer so far starts empty. A rework is shown the last answer's own facts first.
- **Page cache**: the pages read in the last `page_cache_turns` (3) turns, at most
  `page_cache_pages` (60), oldest dropped first; never in a prompt. Round 1 of a follow-up chooses
  its passages from them as well as from its own search's pages (`rerank_earlier_pages` across the
  conversation).
- **Cost**: one small call a follow-up, plus a normal run when it searches. The test of 20 turns:
  the follow-up call's input grows while the facts fill their 8 slots (to turn 9), then stays within
  40 characters to turn 20, under 1,700 characters; round 1's carried facts never pass 8.
- **The user's side**: the console lists the earlier turns (question and short answer) above a
  follow-up's answer and stays open; `new` starts over. `retriever web` keeps one conversation per
  open page, folds earlier answers above the new one, keeps the input open and has a "New
  conversation" button. A follow-up's answer says how it was read ("searched as: ...") or that it
  came from facts verified earlier, with no new search. `follow_ups` no: every question stands alone.
- **Decided**: citation numbers restart with each answer (each answer lists its own sources); the
  memory lasts one session; no streaming of the answer yet. Plan mode gets the rewritten question
  and rework/answered, not the carried facts or the page cache.

### 13. Reach (not done)

`retriever check` verifies text someone else wrote against its cited sources. An MCP server
offers `research` and `verify_claims` to other AI tools.

### 14. Teaching mode (not done)

A course folder as the source, explanations at a chosen level, and quizzes whose answers each
link to their source sentence.

## Order of work

1. **Validate rounds mode** with the main model on a few questions, against plan mode: the
   first part of Phase 8.
2. **Phase 8's full run**, both modes, with the wrong-quote and near-miss counts. Rounds mode is already the default (2026-12-18); if it does not hold, plan mode goes back to being the default.
3. **Phases 11 to 14**, in order; Phase 9's measurements with Phase 8's run.

## Status

- [x] 1. Measurement tools and baseline
- [x] 2. Token savings
- [x] 3. Answer check against quotes
- [x] 4. Live plan checklist
- [x] 5. Say what was answered instead
- [x] 6. Discovery: find the page and the passage that answer (done 2026-12-20)
- [x] 7. The round loop and statement checking (done 2026-12-20; validated in Phase 8)
- [ ] 8. Full validation run (the only main-model run; starts with the rounds-mode check)
- [x] 9. Your folders (done 2026-12-20; measurements later)
- [x] 10. Fallback model (done 2026-12-20)
- [ ] 11. Proof against Google
- [ ] 12. Follow-up questions (built 2026-12-20; waits for a model run)
- [ ] 13. Reach
- [ ] 14. Teaching mode

Experimental and not on the path: framework mode (`RETRIEVER_MODE=framework`), measured in
docs/history.md.

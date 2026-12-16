# Discovery gaps: research notes (2026-12-15)

Written from a reading of the code at `discovery-fixes` 3f82547 and from published sources. No code
was run for this report and no fixture was opened (`evals/fixtures/` is not in git). So every claim
about behaviour on the fixtures is a **hypothesis**, each with the run that would confirm or refute
it. Statements marked **finding** follow from the code alone (arithmetic or control flow), with the
file and line. Every code sketch is an **untested proposal**. Nothing under `retriever/`, `tests/` or
`evals/` was changed; any proposal adopted needs its unit test in the same change (Rule 2).

## Summary

1. **simpleqa-1715.** The cut before the cross-encoder is not "the best 20 of 37". It is, by
   arithmetic, "20 of the passages that BOTH rankers put in their top 30" (finding, Q1.1). With
   `RRF_K = 60` and lists 30 deep, any passage in both lists outscores any passage in only one, and
   37 candidates means 23 were in both. So a passage that only one ranker liked, which is the case
   the meaning ranker was added for, can never reach the cross-encoder. The caption line is such a
   passage: the joined query repeats the paper's title words, bm25s weighs a repeated query word
   linearly, and the caption shares only "figure" and "5" with the query (hypothesis, Q1.2). The
   structural fix is to build the rerank pool so each ranker contributes its own best (interleave),
   or to fuse full rankings instead of top-30 cuts. A cheap first run is `rerank_candidates=0` with
   caption units, which the bench has no row for today.
2. **Answers lost in cleaning.** trafilatura deletes whole subtrees before it extracts: `<time>`,
   `<figure>` (and so `<figcaption>`), elements whose class or id contains "caption" (because
   `include_images=False`), `<aside>`, `<footer>`, `<nav>`, `<form>`, `<label>`, `<button>`, hidden
   or `aria-hidden` elements, boilerplate class names (sidebar, meta, author, navbox...) and
   link-dense lists and tables (it still runs with `include_links=False`). Any of these can hold a
   date, a name or a caption (hypotheses, Q2). The audit's `visible_text` also counts `<title>` and
   hidden text as "visible", so some of the 4 may be audit artefacts. The run that tells them apart
   is to print the answer node's ancestors in each raw page and re-extract with option variants.
3. **Duplicate slots.** The audit counts copies that today's keys already catch (it applies
   `url_key`, `fingerprint` and `canonical` to every saved page of every search), so by
   construction it cannot see copies that the keys miss, and `first_good` already drops the copies
   it counts (finding, Q3.1). A different measurement is needed: pairwise near-copy comparison of the
   pages `first_good` keeps. Patterns the keys likely miss: Wikipedia spaces vs underscores and
   first-letter case, AMP, session ids, DOI and arXiv twins, PDF/HTML twins, syndicated copies,
   archive prefixes, encoding differences; and the 4,000-character fingerprint both misses near
   copies and can merge pages that only share their first 4,000 characters.
4. **Background reading.** RRF was defined over full rankings with k=60 chosen in a pilot and "not
   critical" (Cormack et al. 2009). Convex combination of normalised scores beat RRF in- and
   out-of-domain (Bruch et al. 2022). Published pipelines rerank 100 to 1000 candidates, not 20;
   multi-query fusion gains are often erased by a small rerank cut. Prepending a document title or
   context to chunks cut retrieval failures by about a third (Anthropic, self-reported). Tables as
   their own chunks and captions as units are standard in document parsing work.

**Test first** (reasons at the end): (1) the rerank-pool fix in Q1, after the diagnostic run;
(2) page title as ranking context for passages; (3) the cleaning diagnosis on the 4 pages, then
`include_images=True` / `favor_recall` as fallback variants.

---

## Q1. simpleqa-1715: why the caption ranks low

### Findings (code)

**Q1.1 The rerank cut is an intersection, not a top 20.**

- `hybrid_rank` (`retriever/evidence.py:452-465`) takes the BM25 top `k` and the meaning top `k`,
  `k = bm25_candidates = 30` (`retriever/config.py:311`), and fuses them with `fuse`.
- `fuse` (`retriever/semantic.py:70-76`) adds `1 / (RRF_K + rank)` per list, `rank` counted from 0,
  `RRF_K = 60` (`semantic.py:67`).
- A passage in only one list scores at most `1/60 = 0.01667` (rank 0 in that list).
- A passage in both lists scores at least `2/89 = 0.02247` (rank 29 in both).
- So every passage in both top-30 lists comes before every passage in only one. The fused order is
  two blocks: "both" (sorted by fused score), then "one" (sorted by its single rank).
- With 37 candidates, |both| = 30 + 30 − 37 = **23**; with caption units, 40 candidates, |both| = 20.
- `rerank` (`evidence.py:503`) keeps `passages[:rerank_candidates]` = the first 20, appends the rest
  in hybrid order, and `diversify` (`evidence.py:513-535`) fills its 8 slots from the reranked 20
  first. The rest can be reached only when the 20 cannot fill 8 slots, which the second, uncapped
  pass of `diversify` makes all but impossible.
- So in both configurations the cross-encoder sees only passages that **both** rankers put in their
  top 30. The caption at 27th of 37 (29th of 40) is in the "one" block: one ranker liked it, the
  other did not have it in its top 30.
- This defeats the stated purpose in `hybrid_rank`'s docstring: "BM25 alone misses a passage that
  answers in other words". A passage only meaning finds now never reaches the cross-encoder when
  23 or more passages are in both lists, and neither does one only BM25 finds.
- The bench measurement "best 20 kept the same answers as all candidates" (ROADMAP Phase 6) was
  taken while 1715 was lost at pages, so it never tested this case.

**Q1.2 Why a short caption ranks low against the joined query.**

- The BM25 query is `focus = " ".join([question, *queries])` (`retriever/executor.py:206`; fixture
  replay `evals/discovery_fixtures.py:121`). In query set "both", `queries` already ends with the
  question (`queries_for`), and live `with_question` (`executor.py:112-121`) adds the question when
  the planner did not, so the question can appear **twice**.
- Each planner query restates the subject (the paper's title words: "semantic maps of causation",
  "hybrid approaches", "corpora", "grammar descriptions", "Levshina 2022"). bm25s sums one score row
  per query token id, duplicates included (bm25s 0.3.17 `_compute_relevance_from_scores`), so a word
  that appears n times in the query weighs n times. There is no query-term saturation (Robertson's
  k3).
- The target words ("figure", "5", "caption") appear once or twice. The caption line "Figure 5: A
  MDS solution. Top: dimensions 1 and 2; bottom: dimensions 1 and 3" matches only "figure" and "5"
  (the token pattern keeps single digits). In a 30-page PDF both are frequent, so their IDF is low.
- The passages about the paper's subject match many repeated title words: they take the BM25 top.
  Length normalisation (b = 0.75) helps a short passage, but only multiplies the few terms it has.
- Model2Vec (`meaning_rank`, `evidence.py:443-449`) mean-pools token vectors. A query made mostly of
  topic words has a vector near the topic's centre. "MDS solution dimensions" is off-topic, so a
  caption unit sits low in the meaning list too.
- The caption passage has no context: `passage_text` (`evidence.py:379-381`) adds `context` only for
  tables and lists; the page title is never part of what is ranked. For a PDF the Document title is
  the search hit's title (`fetch.py`, `pdf_to_text`), not text of the page.

**Q1.3 Other things that can hide or move the caption.**

- Cross-encoder input: `MAX_TOKENS = 512`, truncation `longest_first`
  (`retriever/cross_encoder.py:30, 42`). With a joined query of 5 or 6 restatements and a 131-word
  passage, the pair is near or over 512 tokens; `longest_first` trims the longer side token by token
  from the end. The caption is at the **end** of the 131-word passage, so it is the first thing cut
  when the passage is the longer side.
- The fixture replay joins **all** logged planner queries of the question (`measure`,
  `discovery_fixtures.py:98-138`), while a live run joins only one sub-question's queries. The
  fixture query is longer and more repetitive than the live one.
- `evals/why_lost.py` does not replay what `measure` does: `pick_pages(focus, ...)` with no
  `page_candidates` limit and no `first_good` (no wall or copy filtering), cross-encoder on `focus`
  rather than `model_query`, and `split_passages` without `caption_context_words`. Its "rank" is the
  position after rerank, so ranks above 20 are hybrid order. The 27th and 29th may come from a
  different page set than the one `measure` scores.

### Hypotheses

- **H1.a** The caption (as a caption unit) is in the meaning top 30 but not the BM25 top 30, or the
  reverse; it is never in both. Confirm: print its BM25 rank and meaning rank over all passages.
- **H1.b** With `rerank_candidates=0` (all candidates) and caption units on, the cross-encoder ranks
  the caption unit in the top 8 and 1715 reaches the extractor. Refute: it stays below 8 even when
  scored.
- **H1.c** With caption units off, the 131-word passage is truncated before its last sentence when
  scored with the joined query. Confirm: tokenizer length of `(focus, passage_text)` > 512.
- **H1.d** The repeated subject words are what pushes the caption down in BM25. Confirm: the
  caption unit's BM25 rank with the query's tokens deduplicated is much better.

### Proposals

Each is an **untested proposal**. "Rules" lists the rules it could touch.

**P1.1 Diagnostic first (no change to behaviour).** Add one bench row and one print, in `evals/`
only, in a later change:

- `rerank_bench.py`: a row "caption units, all candidates" (`caption_context_words` 30,
  `rerank_candidates` 0). Today `CAPTION_WORDS` rows run only at best 20 (`rerank_bench.py:84-93`).
- `why_lost.py`: make `diagnose` replay `measure` (pick with `page_candidates`, `first_good`,
  `model_query`, `caption_context_words`), and print for the answer passage: BM25 rank, meaning rank,
  fused rank, cross-encoder rank over all candidates, and the pair's token count.
- Rules: none (measurement; small models may be run, Rule 1).

**P1.2 Build the rerank pool by interleaving the two rankings.** Instead of the first 20 of the
fused order, take alternately from the BM25 list and the meaning list (skipping ones already taken)
until `rerank_candidates` are in. The cross-encoder then decides among each ranker's own best.

```python
# untested proposal: retriever/evidence.py
def rerank_pool(by_words: list[Passage], by_meaning: list[Passage], n: int) -> list[Passage]:
    """Up to n candidates, alternately the next best of each ranker, no repeats."""
    pool, seen = [], set()
    for pair in itertools.zip_longest(by_words, by_meaning):
        for p in pair:
            if p is not None and passage_key(p) not in seen:
                seen.add(passage_key(p)); pool.append(p)
                if len(pool) == n:
                    return pool
    return pool
```

- `hybrid_rank` would return the pool first and the fused rest after it, so `rerank` stays as is.
- Variant P1.2b: fuse **full** rankings (all passages, not the top 30) so a single-list passage's
  score is compared with real ranks in the other list; then the "both" block no longer dominates.
  This is how RRF was defined (Cormack et al. fused complete rankings). Cost: Model2Vec already
  embeds every passage, BM25 scores all of them anyway; only the sort grows.
- Variant P1.2c: keep the top 20 fused but reserve m (say 4) slots for the best of each list not
  yet in.
- Rules: Rule 3, no: this is how candidates are chosen for a model; nothing judges meaning by words.
  Rule 7, no: same for every question. Rule 4: the cross-encoder (a model) proposes the order; code
  only chooses which candidates it sees. Rule 8: no dependency.
- Cost: same 20 cross-encoder pairs, so the same 2.2 s.

**P1.3 Per-query BM25, then fuse.** Score each query (question, each planner query) as its own BM25
query and fuse the per-query rankings with RRF, instead of one joined query. A query like "Levshina
2022 Figure 5 caption" then ranks the caption on its own terms, and repetition across queries no
longer multiplies the subject words.

- Variant P1.3b (cheaper): deduplicate query tokens before scoring (`k3 = 0` in Robertson's terms,
  i.e. binary query term frequency). One line in `bm25_rank`: `query_tokens` per unique id.
- Rules: 3, 7, 8: no (token handling, same for every question). Cost: BM25 over n queries is
  milliseconds; the fused list may be longer, so P1.2 matters more.
- Caution: RAG-Fusion reports show multi-query recall gains "largely neutralized after re-ranking
  and truncation" (Q4), which is the same cut problem as Q1.1. Test P1.3 with P1.2, not alone.

**P1.4 Page title in front of each passage, for ranking only.** `passage_text` returns
`f"{doc.title}\n{context}\n{text}"` for the rankers (not for the extractor).

- For 1715 this gives the caption unit the paper's title words, so it competes on the subject and
  on "figure 5". In general it lets a passage that says "it" be found by the subject.
- Needs `Passage` to carry the page title (or a per-URL title map in `select_passages`).
- For a PDF, the title is the search hit's title (`fetch.py`); a PDF's own first line or metadata
  title could be used where present.
- Rules: 3, 7: no. Rule 8: no. Risk: every passage of a page gains the same words, so BM25 between
  pages shifts toward the page whose title matches; within a page it is neutral (same words added to
  every passage). Measure both effects.
- Source: Anthropic's contextual retrieval prepends 50-100 tokens of context per chunk (Q4).

**P1.5 Pair tokens for BM25.** Add adjacent token pairs ("figure_5", "table_3") to both query and
passage tokens, as a second field or inline. Rare pairs get high IDF where the single words do not.

- Rules: 3, no (token normalisation, like the ordinal rule in `bm25_text`). Do not limit it to
  "Figure/Table N" patterns detected from the question, which would be routing on question kind
  (Rule 7); apply it to all adjacent pairs, or to all `word number` pairs.
- Cost: about double the vocabulary; bm25s stays sparse.

**P1.6 Score normalisation instead of RRF.** Min-max (or z-score) normalise BM25 scores and cosine
similarities over all passages and combine `alpha * bm25 + (1 - alpha) * cos` (convex combination,
Bruch et al.). Then a passage that one ranker scores near the top keeps most of its score.

- Rules: no rule broken; but alpha is a tuned constant, so Rule 6 applies: choose it on one fixture
  set and report on another (SimpleQA vs web30), never tune on the 20 questions alone.

**P1.7 `rerank_query = question`** (already a setting). Shorter query side, so no truncation of the
passage's end (H1.c), and no repeated subject words for the cross-encoder.

- Rules: none. Already in the bench (`rerank_bench.py`, "the sub-question alone").

**Not proposed:** detecting "caption" or "figure" questions and routing them to caption units (Rule
7), or boosting passages that match `_CAPTION_RE` when the question says "caption" (word-overlap
judging meaning, Rule 3).

### How to measure

All on the saved SimpleQA fixtures, query set "both", jina-turbo, standard and quick depth; and on
web30 to check nothing else moves.

| Run | Accept | Reject |
|---|---|---|
| P1.1 `why_lost` with replayed `measure` | Prints BM25, meaning, fused and CE ranks for 1715 | — (diagnostic) |
| P1.1 bench row caption units, all candidates | 1715 reaches the extractor; tells whether only the cut hides it | 1715 still lost: the CE ranks it low too; look at H1.c |
| P1.2 / P1.2b / P1.2c `rerank_bench.py` at best 20 | 19 → 20 standard, ≥ 18 quick, no other question lost, words sent ±10 %, time per question ±10 % | any question lost on SimpleQA or web30 |
| P1.3 and P1.3b | 1715's BM25 rank of the caption unit moves into the top 30; count unchanged or up | a question lost |
| P1.4 | 1715's fused rank improves; no question lost; web30 28/28 | page-level shifts lose a question |
| P1.5 | caption unit's BM25 rank improves; no loss | a loss, or BM25 time > 2x |
| P1.6 | ≥ RRF on both sets with alpha chosen on the other set | worse on the held-out set |
| P1.7 | already measured: read the existing row with H1.c's token counts | — |

Also print, for every question, |both| (the size of the intersection block). If it is ≥ 20 on most
questions, Q1.1 applies everywhere, not just to 1715.

---

## Q2. Answers lost in cleaning (simpleqa 168, 2343, 72, 980)

### Findings (code)

- `html_to_text` (`retriever/fetch.py:44-56`) calls
  `trafilatura.extract(html, url=url, include_tables=True, include_comments=False,
  include_links=False, output_format="txt")`. Defaults left: `fast=False`, `favor_precision=False`,
  `favor_recall=False`, `include_images=False`, `include_formatting=False`, no `prune_xpath`.
- No fallback re-extracts a page whose text came out short but not empty; the fallbacks
  (`page_fallbacks`) are for blocked, short or failed pages, and all take other routes, not other
  extraction settings.
- What trafilatura 2.3.1 removes before extraction (read from its source):
  - `MANUALLY_CLEANED` (`settings.py`): whole subtrees of `aside`, `embed`, `footer`, `form`,
    `head`, `iframe`, `menu`, `object`, `script`, `audio`, `canvas`, **`figure`**, `map`,
    `picture`, `svg`, `video`, `button`, `dialog`, `fieldset`, **`label`**, `legend`, `nav`,
    `noscript`, `option`, `select`, `style`, `textarea`, **`time`**, and more. `figure`, `picture`
    and `source` are kept only with `include_images=True` (`PRESERVE_IMG_CLEANING`,
    `htmlprocessing.py:36`). A `figure` that holds a table becomes a `div` and is kept.
  - With images off, `div`, `p`, `section`, `span`, list items whose class or id contains
    "caption" are deleted (`DISCARD_IMAGE_ELEMENTS`, in `main_extractor.prune_unwanted_sections`).
  - `OVERALL_DISCARD_XPATH`: class or id tokens such as sidebar, banner, author, byline, tags,
    newsletter, social, share, footer, nav, menu, related, navbox, bar, widget, embed, meta, rating,
    attachment, timestamp, slide, overlay, options, expand; hidden ids or styles (`display:none`,
    `aria-hidden="true"`, classes "hide" / "hidden").
  - `TEASER_DISCARD` (unless `favor_recall`).
  - With comments off, `REMOVE_COMMENTS_AND_LISTS_XPATH` prunes comment sections (and some lists)
    from the raw tree.
  - Link density: `delete_by_link_density` on `div`, lists and `p` (short elements with over 80 %
    link text), and `link_density_test_tables` on tables (200-1000 characters with over 80 % link
    text, or over 1000 with over 50 %). The table test runs because `include_tables=True`.
    `include_links=False` does not stop it: links are turned into `ref` elements before the tests.
- The extraction itself is a cascade (`core.py`, `trafilatura_sequence`): the main extractor, then,
  unless `fast`, a comparison with readability and jusText that can choose the other output, then a
  baseline rescue, then a recall pass when the result is short.
- The audit's `visible_text` (`evals/discovery_fixtures.py:146-156`) drops only `script`, `style`,
  `noscript` and `template`. It keeps `<head>` text (the `<title>`), hidden elements, `aria-hidden`
  elements and form option text. "In the visible HTML" therefore means "in any text node".
- A page's title is kept in `Document.title`, but passages are built from `Document.text` only.

### Hypotheses (one or more per page; which applies is unknown without the raw HTML)

- **H2.a `<time>`** holds the answer (a date or year). Very likely for date questions on news or
  blog pages: `<time datetime="...">12 March 2019</time>` is deleted with its text.
- **H2.b `<figure>`/`<figcaption>` or a "caption" class** holds it (a caption, a photo credit, an
  infobox image caption).
- **H2.c A link-dense list or table** holds it: a Wikipedia list of names, a table of winners where
  each cell is a link, a "Notable people" list. Deleted by link density.
- **H2.d A boilerplate class** holds it: an infobox-like `div class="meta"`, an "author" box, a
  "tags" line, a `navbox` (Wikipedia's bottom navigation boxes are `navbox` and contain real facts:
  lists of office holders, award winners).
- **H2.e Hidden or collapsed content**: an "expand" section, a collapsed table, `aria-hidden`.
- **H2.f The comparison chose a shorter body**: readability or jusText output replaced the main
  extractor's.
- **H2.g Audit artefact**: the answer is only in `<title>`, `<head>` meta, hidden text or a
  `<select>` option. Then nothing in extraction is wrong; the answer may still be lost (title not in
  passages), which is a different fix.

### Options and their costs (each an **untested proposal**)

| Option | Keeps | Costs |
|---|---|---|
| `include_images=True` | `figure`, `figcaption`, "caption" classes (H2.b) | image alt text and captions of decorative images enter the text; slightly more words per page |
| `favor_recall=True` | teasers, less aggressive pruning, recall pass (part of H2.c-e) | trafilatura's own benchmark (990 documents): recall 0.942 vs 0.946 standard, precision 0.898 vs 0.906, F1 0.919 vs 0.926; so on average not more recall, but it is documented for "when parts of your documents are missing" |
| `favor_precision=False` (already) | — | — |
| `fast=True` | the main extractor's output, without the comparison (H2.f) | loses the readability/jusText rescue for odd layouts |
| `output_format="markdown"`, `include_formatting=True` | nothing deleted is kept; it keeps headings and lists marked | more characters; only helps chunking |
| `prune_xpath` | — | can only delete more, never keep |
| Code fallback: when the extracted text is much shorter than `visible_text`, re-extract with `include_images=True, favor_recall=True` and keep the longer | H2.a-e partly | a second extraction only on suspect pages (tens of ms); a threshold to choose (Rule 6) |
| Code fallback for `<time>`: before calling trafilatura, rename `<time>` to `<span>` (lxml, 3 lines) | H2.a | none known; a date in a byline enters the text |
| Code fallback for tables: when trafilatura's text has fewer table rows than the HTML, take tables from the lxml tree as pipe rows | H2.c for tables | tables of navigation links come back; `table_passage_words` already bounds their size |
| Add the page title as the first line of the text, or as a passage of its own | H2.g | one line per page |

Rules for all: Rule 3, no: these are layout decisions (which elements to keep), not judgments of
meaning. Rule 7, no: same for every page. Rule 8, no: lxml and trafilatura are already dependencies.
Rule 6: the "much shorter" threshold must be measured, not guessed.

Sketch for the `<time>` case:

```python
# untested proposal: retriever/fetch.py, before trafilatura.extract
def keep_dates(html: str) -> str:
    """trafilatura deletes <time> elements with their text; make them plain spans."""
    tree = lxml.html.fromstring(html)
    for el in tree.iter("time"):
        el.tag = "span"
    return lxml.html.tostring(tree, encoding="unicode")
```

### How to measure

1. For each of the 4 pages (raw HTML saved beside the fixture): find the text node holding the
   answer, print the node and its ancestors' tag, class, id, style and `aria-hidden`. This names the
   cause (H2.a-g) per page. A 20-line script in `evals/`.
2. Re-extract each of the 4 with: today's options; `include_images=True`; `favor_recall=True`; both;
   `fast=True`; `keep_dates` first. Record whether the answer survives.
3. On all raw pages saved (287): for each variant, the number of pages whose text holds the answer
   (`audit`'s lost-in-cleaning count), total characters and words, and then `measure` (standard and
   quick) with the variant's texts.
   - Accept: answers lost in cleaning drop (4 → ≤ 2), no answer newly lost, words per page up by at
     most ~10 %, passages count unchanged or up, web30 28/28.
   - Reject: any answer lost that was found, or words up by more than ~25 % with no answer gained.
4. Fix the audit's yardstick first: compute `visible_text` without `<head>` and without hidden
   elements, and report the title-only cases separately (H2.g).

---

## Q3. Duplicate slots (12 slots in 9 questions)

### Findings (code)

**Q3.1 The audit counts the copies the keys catch, not the ones they miss.**

- `audit` (`evals/discovery_fixtures.py:189-202`) takes every URL of every search of the question
  (`urls`, line 171), and for each saved page builds `{url_key(u), fingerprint(text)}` plus the
  canonical's key. A page is a copy when one key was seen before.
- These are the keys `read_pages` (`retriever/pages.py:257-343`) and `first_good`
  (`pages.py:353-377`) already use to refuse a copy its slot (`first_good` also uses the final URL).
  `merge_results` (`retriever/search.py:69-90`) also merges `url_key` twins before any page is read.
- So the 12 are pairs that today's code **detects**: among all saved pages, not among the 5 pages a
  sub-question keeps. In replay, `first_good` skips them and the next result takes the slot.
  Whether they cost a slot live depends on timing in `read_pages` only (both copies in flight).
- Copies the keys miss are, by definition, not counted. The audit gives no number for them.

**Q3.2 What `url_key` does and does not normalise** (`pages.py:52-84`).

- Does: lowercase host, drop port, `www.`/`m.`/`mobile.` and `en.m.`, unquote the path, MediaWiki
  `index.php?title=X` → `/wiki/X` (spaces to underscores only there), index pages, trailing slash,
  tracking and view parameters, `action=raw|render|view`, sorted parameters, no scheme.
- Does not: `/wiki/A B` vs `/wiki/A_B` outside the `index.php` form; first-letter case on Wikipedia;
  AMP forms; session ids in the path (`;jsessionid=`) or parameters (`PHPSESSID`, `sid`); print
  views other than `printable`; DOI landing pages vs publisher pages; arXiv `abs`/`pdf`/`html`/
  `ar5iv`/`export` forms; PDF vs HTML of one paper; syndicated copies; `web.archive.org/web/<ts>/`
  prefixes; double percent-encoding (`%2520`); Unicode NFC vs NFD; IDNA (`xn--`) vs Unicode hosts.
- `fingerprint` (`pages.py:87-91`): md5 of the first 4,000 characters of case-folded words.
  - Misses: two copies that differ anywhere in their first 4,000 characters (a date line, a
    "cookies" sentence, a different header) are not merged.
  - Over-merges (risk today): two pages that share their first 4,000 characters but differ later
    (long common header or table of contents, "Part 1" and "Part 2" of one article, a list page and
    its page 2 with a long preamble) **are** merged, and the second page is dropped.
- Possibly risky today: `ref` and `src` in `TRACKING_PARAMS` (`pages.py:42`) are content parameters
  on some sites (`?ref=v2.3` on a docs site, `?src=` naming a file); `redirect` in `VIEW_PARAMS`
  (`pages.py:48`): Wikipedia's `?redirect=no` shows the redirect stub, not the article, so merging
  it with the target is harmless only because the stub is short.

### Proposed rules (each an **untested proposal**, with its guard against merging different pages)

| Pattern | Rule | Guard: why it can't merge two different pages |
|---|---|---|
| Wikipedia `/wiki/A B` vs `/wiki/A_B` | spaces → `_` in `/wiki/` paths on MediaWiki hosts | MediaWiki itself treats them as one title |
| Wikipedia first-letter case | upper-case the first letter of the title on `*.wikipedia.org` only | MediaWiki's `$wgCapitalLinks` is on for Wikipedia, off for Wiktionary, so only those hosts |
| AMP | drop `/amp` path end, `amp=1`, `outputType=amp`, `amp.` host; `cdn.ampproject.org/c/s/<host>/<path>` → `<host>/<path>` | content check: merge only if the fingerprint or the near-copy test below agrees |
| Session ids | drop `;jsessionid=...` and parameters `PHPSESSID`, `sid`, `sessionid` | names are standard; a `sid` that selects content fails the near-copy check below |
| Per-host parameters | a parameter is ignored on a host only after two pages differing only in it had the same fingerprint (learned per run) | content decides, not a list |
| DOI | key `doi:<lowercased DOI>` from the URL (`doi.org/...`), from `<meta name="citation_doi">`, or from the first page of a PDF | merge only when the shorter text is contained in the longer (near-copy test) and every number in the shorter is in the longer; keep the **longer** text (full text beats abstract) |
| arXiv | `arxiv.org/abs|pdf|html/<id>vN`, `export.arxiv.org/...`, `ar5iv.labs.arxiv.org/html/<id>` → `arxiv:<id>vN`; without a version → `arxiv:<id>` | keep the version: v1 and v3 can differ; merge versionless with versioned only on the near-copy test |
| PDF / HTML twin | same DOI or arXiv key, or same title and near-copy | near-copy test on text |
| Syndicated copies | none by URL | near-copy test only; keep the better-ranked |
| Archive prefix | `web.archive.org/web/<ts>[id_]/<url>` → `url_key(<url>)` | archived text can differ from today's page; merge only with the near-copy test |
| Encoding | unquote until stable (`%2520` → ` `), NFC-normalise path, IDNA-decode host | the same resource by RFC 3986 / 3987 |
| Pagination | never drop `page`, `p`, `start`, `offset` | — |
| Fingerprint over-merge | when two fingerprints match, compare the full texts; if they differ beyond the first 4,000 characters, keep both | — |

**Near-copy test** (for content rules): word 5-shingles, hashed with `zlib.crc32`; containment of
the shorter text's shingles in the longer's ≥ 0.9 (Broder; IR book threshold 0.9); and every number
token of the shorter page also appears in the longer (so two season pages that share a template but
differ in results are kept apart); optionally same title. No dependency: sets of ints.

```python
# untested proposal: retriever/pages.py
def shingles(text: str, n: int = 5) -> set[int]:
    words = text.casefold().split()
    return {zlib.crc32(" ".join(words[i:i + n]).encode()) for i in range(max(1, len(words) - n + 1))}

def near_copy(a: str, b: str) -> bool:
    short, long_ = sorted((a, b), key=len)
    s, l = shingles(short), shingles(long_)
    if not s or len(s & l) / len(s) < 0.9:
        return False
    return set(re.findall(r"\d+", short)) <= set(re.findall(r"\d+", long_))
```

Rules: Rule 3: the `\d+` check is a layout-free exact comparison of numbers, not a judgment of
meaning, and shingle containment measures copying, not meaning; but it is word overlap, so it must
only ever decide "same page" (a slot), never what a page says. State that in its docstring. Rule 7,
no. Rule 8, no (stdlib). Rule 6: the 0.9 threshold must be checked on the fixtures.

### How to measure

1. New audit line, after `first_good` in `measure` (not over all saved pages): for each sub-question,
   pairwise `near_copy` over the kept documents; count slots and print the URL pairs. This is the
   number the 12 was meant to be. Expected (hypothesis): fewer than 12, with the pairs showing which
   patterns above occur.
2. False-merge check: for every pair the new rules would merge, print both URLs and the first
   differing line of their texts; any pair with a differing number or a different title is a false
   merge. Accept a rule only with zero false merges on SimpleQA and web30 fixtures.
3. Fingerprint over-merge: for every pair `first_good` drops by fingerprint, compare full texts;
   count pairs whose texts differ after 4,000 characters.
4. Then `measure` with the rules on: answers at pages and at passages, standard and quick; accept if
   nothing is lost and freed slots are used (pages read per sub-question unchanged).

---

## Q4. Background reading

Only what applies to a small, CPU-only, no-PyTorch package.

### How many candidates to rerank

- Nogueira and Cho (2019), BERT reranking on MS MARCO, reranked the BM25 top 1000; query cut to
  64 tokens, pair to 512. https://arxiv.org/abs/1901.04085
- Anthropic, contextual retrieval: retrieve the top 150, rerank, keep the top 20.
  https://www.anthropic.com/engineering/contextual-retrieval
- Elasticsearch RRF: `rank_window_size` (how many of each list are fused) defaults to the result
  size; a smaller window means a passage outside it in one list contributes nothing from that list.
  https://www.elastic.co/guide/en/elasticsearch/reference/current/rrf.html
- A 2026 preprint on margin-gated rerank cascades finds a fixed top-k hard to beat with cheap-score
  margins, and full reranking helping on FiQA (a preprint; cite with care).
  https://arxiv.org/html/2611.38368
- Applies here: with about 40-60 passages per sub-question, scoring all is 4.5 s vs 2.2 s for 20
  (ROADMAP). The structural point (Q1.1) matters more than the count: which 20.

### How BM25 and embedding rankings are fused

- Cormack, Clarke and Büttcher (SIGIR 2009), RRF: score `1/(k + r)`, `k = 60` "was fixed during a
  pilot investigation", results "near-optimal, but that the choice was not critical". The rankings
  fused were complete runs, not top-30 cuts. https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf
- Bruch, Gai and Ingber (2022), "An Analysis of Fusion Functions for Hybrid Retrieval": a convex
  combination of normalised scores beats RRF in- and out-of-domain; RRF is sensitive to its
  parameters; the convex combination needs few labelled examples to tune; the normalisation choice
  matters little. https://arxiv.org/abs/2210.11934
- Weaviate: `rankedFusion` (`1/(rank + 60)`) and `relativeScoreFusion` (min-max normalised, weighted
  by alpha), the latter default since v1.24; reports about 6 % recall gain on FIQA (vendor's own
  number). https://weaviate.io/blog/hybrid-search-fusion-algorithms
- Multi-query fusion: RAG-Fusion (Rackauckas 2024) https://arxiv.org/abs/2402.03367v2 and a 2026
  deployment study https://arxiv.org/html/2603.02153v1 report recall gains from fusing several
  query rewrites "largely neutralized after re-ranking and truncation" (Hit@10 0.51 → 0.48 in some
  setups). Same lesson as Q1.1: the cut after fusion decides.
- BM25 query term frequency: Robertson's BM25 has a k3 parameter saturating repeated query terms;
  with long queries a large k3 (linear) over-weights repeated words.
  https://nlp.stanford.edu/IR-book/html/htmledition/okapi-bm25-a-non-binary-model-1.html ;
  Robertson and Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond",
  https://staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf . bm25s 0.3.17 sums one score
  row per query token (read from its source), i.e. linear query term frequency.

### Captions and tables as retrieval units

- Anthropic, contextual retrieval: 50-100 tokens of document context prepended to each chunk before
  embedding and BM25. Failure rate (top-20 retrieval) 5.7 % → 3.7 % with contextual embeddings, →
  2.9 % adding contextual BM25, → 1.9 % adding reranking (their numbers). The cheap version without
  an LLM is the document title and section heading. https://www.anthropic.com/engineering/contextual-retrieval
- Jimeno Yepes et al. (2024), chunking financial reports by element type (titles, tables, narrative):
  page retrieval 84.40 % vs 68-73 % for fixed-size chunks; QA 53.19 % vs 48.23 %.
  https://arxiv.org/abs/2402.05131
- Herzig et al. (NAACL 2021), table retrieval: a table-aware dense retriever raised recall@10 from
  72.0 to 81.1 over a text retriever. https://aclanthology.org/2021.naacl-main.43
- SPIQA (2024): question answering over figures and tables of scientific papers; captions are the
  main text evidence for figure questions. https://arxiv.org/abs/2407.09413
- Siegel et al. (JCDL 2018), figure extraction: a caption is found by a line starting "Figure N" or
  "Table N" (the same layout rule as `_CAPTION_RE`); PDFFigures 2.0 at F1 87.9 %.
  https://ar5iv.arxiv.org/html/1804.02445
- Near-duplicates: whole-document fingerprints miss near copies; use Jaccard or containment over
  k-shingles, threshold 0.9, MinHash for scale.
  https://nlp.stanford.edu/IR-book/html/htmledition/near-duplicates-and-shingling-1.html
- trafilatura: `favor_recall` is documented for "when parts of your documents are missing"
  https://trafilatura.readthedocs.io/en/latest/usage-python.html ; benchmark of 2.3.0 on 990
  documents (precision / recall / F1): standard 0.906 / 0.946 / 0.926, precision mode 0.924 / 0.921 /
  0.922, recall mode 0.898 / 0.942 / 0.919. https://trafilatura.readthedocs.io/en/latest/evaluation.html

---

## The 3 proposals to test first

1. **The rerank pool (P1.2, preceded by the P1.1 diagnostic).** It follows from arithmetic, not from
   a guess about 1715: with `RRF_K = 60` and 30-deep lists, the 20-cut admits only passages both
   rankers liked, on every question where 20 or more passages are in both lists. So it can affect
   every question, not only 1715, and it costs no extra time (still 20 pairs). The diagnostic run
   (all candidates, caption units on, plus the |both| count per question) says in one bench run
   whether the cut is what hides 1715 and how often the intersection fills the pool.
2. **Page title as ranking context (P1.4).** Small change (`passage_text` for rankers), no
   dependency, backed by the largest published effect of the options here (contextual BM25 and
   embeddings), and it gives a short caption unit the subject words it lacks, which is the other
   half of why 1715 ranks low.
3. **Cleaning diagnosis on the 4 pages, then option variants (Q2 steps 1-3).** It turns 4 known
   losses into named causes in one short script, and the likely fixes (`include_images`,
   `favor_recall` as a fallback, `<time>` kept) are one-line settings. The duplicate work (Q3) comes
   next: its first step is a new measurement, because today's audit cannot see the copies that
   still cost slots.

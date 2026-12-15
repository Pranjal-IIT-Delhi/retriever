import pytest

from retriever.evidence import bm25_rank, diversify, select_passages, split_passages
from retriever.models import Document, Passage

PARAS = [
    "Cats are small carnivorous mammals that people keep as pets in many homes around the world today.",
    "The stock market fell sharply on Tuesday after a weak report on manufacturing output in several regions.",
    "Domestic cats sleep for twelve to sixteen hours a day and are most active at dawn and dusk hours.",
    "Rainfall in the region was below average for the third consecutive year, worrying local farmers greatly.",
]


def test_passages_point_back_into_the_document():
    doc = Document(url="https://a.org", title="A", text="\n".join(PARAS * 3))
    passages = split_passages(doc, target_words=30)
    assert len(passages) > 3
    for p in passages:
        assert doc.text[p.start : p.start + len(p.text)] == p.text


def test_no_text_is_dropped_a_short_line_joins_a_passage():
    text = "Budget\n\n" + "The meeting discussed the plan for the new kites in detail. " * 4 + "\n\nTotal: 184,000 euros.\n"
    passages = split_passages(Document(url="file:///b.md", title="B", text=text), 20)
    joined = " ".join(p.text for p in passages)
    assert "Budget" in joined and "Total: 184,000 euros." in joined  # both once fell below 8 words
    for p in passages:
        assert text[p.start : p.start + len(p.text)] == p.text
    tiny = split_passages(Document(url="file:///w.md", title="W", text="Wifi password: kite2011\n"), 20)
    assert [p.text for p in tiny] == ["Wifi password: kite2011"]


def test_sentences_keep_decimals_and_lines_without_a_full_stop():
    from retriever.evidence import sentence_spans

    text = "Falcon kite\n| Q3 budget | 184,000 |\nIt has a wingspan of 3.2 metres. It weighs 640 grams.\nHe said \"stop.\" Then left."
    assert [text[a:b] for a, b in sentence_spans(text)] == [
        "Falcon kite",  # a heading, and below a table row: once dropped, so they could not be cited
        "| Q3 budget | 184,000 |",
        "It has a wingspan of 3.2 metres.",  # once cut into "...of 3." and "2 metres."
        "It weighs 640 grams.",
        'He said "stop."',
        "Then left.",
    ]


def test_very_long_line_is_split_into_sentences():
    long_line = " ".join(f"Sentence number {i} talks about something rather specific." for i in range(60))
    doc = Document(url="https://b.org", text=long_line)
    passages = split_passages(doc, target_words=40)
    assert len(passages) >= 5
    assert all(len(p.text.split()) <= 90 for p in passages)


def test_bm25_ranks_relevant_passages_first_with_stemming():
    passages = [Passage(url="u", text=t, start=0) for t in PARAS]
    ranked = bm25_rank("how long does a cat sleep", passages, k=4)
    assert "sleep" in ranked[0].text


def test_bm25_does_not_print_its_debug_lines(caplog):
    import logging

    passages = split_passages(Document(url="u", title="T", text="Cats sleep a lot.\nDogs bark at night."), 5)
    with caplog.at_level(logging.ERROR):
        bm25_rank("cats", passages, k=1)
    assert logging.getLogger("bm25s").getEffectiveLevel() >= logging.WARNING
    assert not [r for r in caplog.records if r.name == "bm25s"]


def test_diversify_limits_per_source_and_drops_near_duplicates():
    topics = ["apples ripen in autumn orchards", "bees pollinate spring blossoms", "frost damages young buds",
              "pruning happens during winter dormancy", "cider presses run in October"]
    a = [Passage(url="https://a.org", text=f"Growers note that {t}.", start=i) for i, t in enumerate(topics)]
    dup = Passage(url="https://b.org", text=a[0].text, start=0)
    other = Passage(url="https://c.org", text="A completely different statement about rivers and boats.", start=0)
    chosen = diversify(a + [dup, other], limit=3, per_source=2)
    urls = [p.url for p in chosen]
    assert urls.count("https://a.org") == 2  # the cap first gives the other page its slot
    assert "https://b.org" not in urls
    assert "https://c.org" in urls


def test_diversify_fills_empty_slots_past_the_per_page_cap_without_near_copies():
    """simpleqa-1715 (2026-12-15): the cap and the copy filter left 4 of 8 slots empty, while the
    answer waited further down one page. Empty slots now go to the next best passages."""
    topics = ["apples ripen in autumn orchards", "bees pollinate spring blossoms", "frost damages young buds",
              "pruning happens during winter dormancy", "cider presses run in October"]
    a = [Passage(url="https://a.org", text=f"Growers note that {t}.", start=i) for i, t in enumerate(topics)]
    dup = Passage(url="https://b.org", text=a[0].text, start=0)
    other = Passage(url="https://c.org", text="A completely different statement about rivers and boats.", start=0)
    ranked = a[:2] + [dup, other] + a[2:]
    chosen = diversify(ranked, limit=8, per_source=2)
    assert [p.text for p in chosen] == [p.text for p in a[:2] + [other] + a[2:]]  # in rank order
    assert all(p.url != "https://b.org" for p in chosen)  # a near copy never fills a slot
    assert len(diversify(ranked, limit=4, per_source=2)) == 4
    copies = [Passage(url="https://d.org", text="The same sentence about kites.", start=i) for i in range(5)]
    assert len(diversify(copies, limit=8, per_source=2)) == 1  # nothing new left: the slots stay empty


@pytest.mark.asyncio
async def test_select_passages_assigns_ids(settings):
    docs = [Document(url=f"https://{i}.org", title=str(i), text="\n".join(PARAS)) for i in range(3)]
    selected = await select_passages("cat sleep hours", docs, settings)
    assert [p.id for p in selected] == [f"P{i}" for i in range(1, len(selected) + 1)]
    assert len(selected) <= settings.passages_per_subquestion


TABLE_PAGE = (
    "List of Chief Ministers\n"
    "The chief ministers of the province since it was formed, with the dates of their terms in office.\n"
    "| No. | Name | Took office |\n"
    "|---|---|---|\n"
    + "".join(f"| {i} | Minister number {i} of the province | 19{60 + i} |\n" for i in range(1, 15))
    + "After the table, a paragraph about the elections that followed in the province.\n"
)


def test_a_passage_starting_inside_a_table_carries_the_heading_and_header_row():
    doc = Document(url="https://w.org/cm", title="CM", text=TABLE_PAGE)
    passages = split_passages(doc, target_words=30)
    first, inside = passages[0], [p for p in passages if p.text.startswith("| ") and p is not passages[0]]
    assert first.context == ""  # it starts above the table and shows the header itself
    assert inside, "the table should be split over several passages"
    for p in inside:
        assert p.context == "List of Chief Ministers; | No. | Name | Took office |"
        assert doc.text[p.start : p.start + len(p.text)] == p.text  # the quotable text is unchanged
    assert not any(p.context for p in split_passages(doc, target_words=30, headers=False))


def test_list_items_carry_the_heading_but_paragraphs_carry_nothing():
    text = "Winners\n" + "".join(f"- Winner {i} of the yearly prize for kites and gliders\n" for i in range(12))
    passages = split_passages(Document(url="u", text=text), target_words=20)
    assert passages[0].context == "" and all(p.context == "Winners" for p in passages[1:])
    assert all(p.context == "" for p in split_passages(Document(url="u", text="\n".join(PARAS * 3)), 30))


def test_bm25_reads_the_table_header():
    rows = [Passage(url="u", text=f"| {i} | Someone {i} | 19{70 + i} |", start=i * 40,
                    context="| No. | Chief minister | Took office |" if i == 13 else "") for i in range(10, 16)]
    assert bm25_rank("chief minister", rows, k=1)[0].text.startswith("| 13 |")


def test_the_extractor_label_shows_the_context():
    from retriever.evidence import source_label

    assert source_label(Passage(url="u", title="CM", text="t", start=0)) == "(from CM)"
    assert source_label(Passage(url="u", title="CM", text="t", start=0, context="H; | a | b |")) == "(from CM; H; | a | b |)"


# --- tables and small pages as whole passages (simpleqa-2904, 2026-12-15) ---------------------------

NAMES = ["Muhammad Hashim Gazdar", "Ghulam Mustafa", "Tamizuddin Khan", "Abdul Wahab Khan", "Sardar Bahadur",
         "Ali Bakhsh Talpur", "Abdul Jabbar Khan", "Fazal Ilahi", "Ashraf Khatoon Abbasi", "Syed Sharifuddin",
         "Mir Abdul Rehman", "Hamid Nasir Chattha", "Mohammad Nawaz Khokhar", "Zafar Ali Shah", "Rasheed Akbar",
         "Sardar Muhammad Yaqoob", "Faisal Karim Kundi", "Murtaza Javed Abbasi", "Qasim Suri", "Zahid Akram Durrani"]
ROWS = "\n".join(f"| {i + 1} | {name} | {1947 + 3 * i}–{1950 + 3 * i} | Party {i % 4} |" for i, name in enumerate(NAMES))
DEPUTY = Document(url="https://en.wikipedia.org/wiki/Deputy_Speaker", title="Deputy Speaker", text=(
    "The Deputy Speaker of the National Assembly of Pakistan is the second-highest officer of the house. "
    "Currently, the position is held by Ghulam Mustafa Shah, elected by the members after a general election. " * 2
    + "\n\nRole and responsibilities\n"
    + "The Deputy Speaker presides over the house when the Speaker is absent and keeps order in debates. " * 4
    + "\n\nList of Deputy Speakers [edit]\n"
    + "| Deputy Speakers of the National Assembly |  |  |  |\n|---|---|---|---|\n"
    + "| Order | Deputy Speaker | Time Duration | Party |\n" + ROWS
    + "\n\nSee also\nSpeaker of the National Assembly of Pakistan."))


def test_a_table_is_one_passage_of_its_own_with_every_row():
    """2904: the table was cut after row 9, and the passage holding row 13 ranked 8th of the page."""
    passages = split_passages(DEPUTY, target_words=120, table_words=400)
    tables = [p for p in passages if "| 13 | Mohammad Nawaz Khokhar" in p.text]
    assert len(tables) == 1
    table = tables[0]
    # its heading starts it: alone, the heading was a passage of its own that outranked the table
    assert table.text.startswith("List of Deputy Speakers [edit]\n| Deputy Speakers of the National Assembly")
    assert "| 20 | Zahid Akram Durrani" in table.text
    assert "Role and responsibilities" not in table.text and "See also" not in table.text  # no prose merged in
    for p in passages:
        assert DEPUTY.text[p.start : p.start + len(p.text)] == p.text


def test_a_big_table_comes_in_windows_of_whole_rows_each_with_the_real_header():
    passages = split_passages(DEPUTY, target_words=120, table_words=60)
    windows = [p for p in passages if "\n|" in p.text or p.text.startswith("|")]
    assert len(windows) > 2
    assert windows[0].text.startswith("List of Deputy Speakers [edit]\n")  # the heading starts the first window
    rows_seen = []
    for w in windows:
        rows = [line for line in w.text.splitlines() if line != "List of Deputy Speakers [edit]"]
        assert all(line.startswith("|") and line.endswith("|") for line in rows)  # never cut in a row
        rows_seen += rows
    for i, name in enumerate(NAMES):
        assert any(f"| {i + 1} | {name} |" in r for r in rows_seen)
    first_rows = [w.text.splitlines()[0] for w in windows[1:]]
    assert all(any(r == f for r in windows[k].text.splitlines()) for k, f in enumerate(first_rows))  # one row shared
    # the header is the real one, not the one-cell title row above it
    assert windows[1].context == ("List of Deputy Speakers [edit]; Deputy Speakers of the National Assembly; "
                                  "| Order | Deputy Speaker | Time Duration | Party |")
    assert windows[0].context == ""  # the first window shows the header itself


def test_with_table_passages_off_a_table_is_split_like_prose():
    passages = split_passages(DEPUTY, target_words=60, table_words=0)
    assert not any("| 1 | Muhammad Hashim Gazdar" in p.text and "| 20 | Zahid Akram Durrani" in p.text for p in passages)


def test_a_small_page_is_one_passage_and_a_long_one_is_split():
    small = Document(url="https://a.org", title="A", text="\n".join(PARAS))
    assert len(split_passages(small, target_words=30, whole_page_words=400)) == 1
    assert split_passages(small, target_words=30, whole_page_words=400)[0].text == small.text.strip()
    long = Document(url="https://a.org", title="A", text="\n".join(PARAS * 20))
    assert len(split_passages(long, target_words=30, whole_page_words=400)) > 1
    assert len(split_passages(small, target_words=30, whole_page_words=0)) > 1


async def test_the_cross_encoder_can_score_against_the_question_alone(settings, monkeypatch):
    from retriever import evidence

    class Model:
        def __init__(self):
            self.queries = []

        def score(self, pairs):
            self.queries += [q for q, _ in pairs]
            return [0.0] * len(pairs)

    model = Model()
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: model)
    settings.rerank, settings.embedding_model, settings.whole_page_words = "onnx", "", 0
    doc = Document(url="https://a.org", title="A", text="\n".join(PARAS * 3))
    await select_passages("cats sleep hours domestic cats", [doc], settings, rerank_query="How long do cats sleep?")
    assert model.queries and set(model.queries) == {"How long do cats sleep?"}


@pytest.mark.parametrize("whole_page_words", [400, 0])
async def test_row_13_reaches_the_extractor_with_the_table_whole(settings, whole_page_words):
    """2904 with today's defaults: the table, header and row 13 included, is among the passages
    sent, whether the small page is kept whole or split around the table."""
    settings.whole_page_words, settings.embedding_model = whole_page_words, ""
    settings.passages_per_subquestion, settings.max_passages_per_source = 3, 3
    question = "Who was the 13th Deputy Speaker of the National Assembly of Pakistan?"
    chosen = await select_passages(question, [DEPUTY], settings)
    holder = [p for p in chosen if "| 13 | Mohammad Nawaz Khokhar" in p.text]
    assert holder and "| Order | Deputy Speaker | Time Duration | Party |" in holder[0].text


# --- headings with their tables, ordinals as numbers (simpleqa-2904, 2026-12-15) -----------------


def test_a_short_heading_starts_the_table_below_it_and_is_never_a_passage_alone():
    """2904: the pending text above a table was flushed on its own, so a heading of a few words
    became a passage and took the top ranks above the table it named."""
    prose = "The assembly elects its officers at the first sitting after a general election is held. " * 3
    table = "| Order | Name |\n|---|---|\n" + "".join(f"| {i} | Officer {i} |\n" for i in range(1, 6))
    text = f"{prose}\nDeputy Speakers\n{table}Former officers\n{table}Notes\nThe list ends here after five officers."
    doc = Document(url="https://a.org", title="A", text=text)
    passages = split_passages(doc, target_words=40, table_words=400)
    assert all(len(p.text.replace("|", " ").split()) >= 8 for p in passages)  # no heading alone
    starts = [p.text.splitlines()[0] for p in passages if "| Order | Name |" in p.text]
    assert starts == ["Deputy Speakers", "Former officers"]
    assert passages[0].text.startswith("The assembly") and "Deputy Speakers" not in passages[0].text
    for p in passages:
        assert text[p.start : p.start + len(p.text)] == p.text
    # a page that opens with its heading and table: the heading still goes with the table
    top = split_passages(Document(url="u", text=f"Deputy Speakers\n{table}"), target_words=40, table_words=400)
    assert len(top) == 1 and top[0].text.startswith("Deputy Speakers\n| Order")


def test_a_long_line_above_a_table_stays_with_the_prose():
    sentence = "This long introduction explains in many words how the officers below were chosen by vote."
    table = "| Order | Name |\n|---|---|\n" + "".join(f"| {i} | Officer {i} |\n" for i in range(1, 6))
    text = f"{sentence} {sentence}\n{table}"
    passages = split_passages(Document(url="u", text=text), target_words=40, table_words=400)
    assert passages[0].text == f"{sentence} {sentence}" and passages[1].text.startswith("| Order")


def test_bm25_text_gives_ordinals_their_number():
    from retriever.evidence import bm25_text

    assert bm25_text("the 13th Deputy Speaker") == "the 13th 13 Deputy Speaker"
    assert bm25_text("1st, 2nd and 3rd") == "1st 1, 2nd 2 and 3rd 3"
    assert bm25_text("First and Twentieth") == "First 1 and Twentieth 20"
    assert bm25_text("firstly 13thx 2024") == "firstly 13thx 2024"  # whole words only


def test_bm25_matches_an_ordinal_in_the_query_to_a_number_in_a_table_row():
    """2904: "13th" in the question did not match "| 13 |" in the table."""
    rows = [Passage(url="u", text=f"| {i} | Someone named {i} | 19{70 + i} |", start=i * 40) for i in range(1, 21)]
    assert bm25_rank("Who was the 13th Deputy Speaker?", rows, k=1)[0].text.startswith("| 13 |")
    assert bm25_rank("Who was the first Deputy Speaker?", rows, k=1)[0].text.startswith("| 1 |")  # one digit
    prose = [Passage(url="u", text="The 1st prize went to a kite.", start=0),
             Passage(url="u", text="The second prize went to a glider.", start=40)]
    assert bm25_rank("who won first prize", prose, k=1)[0].start == 0
    assert bm25_rank("who won the 2nd prize", prose, k=1)[0].start == 40


# --- table rows as sentences for the meaning checks (simpleqa-2904, 2026-12-15) ---------------------


def test_a_table_row_becomes_a_sentence_of_its_cells_named_by_the_header():
    from retriever.evidence import table_sentence

    text = DEPUTY.text
    row = text.index("| 13 |")
    end = text.index("\n", row)
    assert table_sentence(text, row, end) == (
        "List of Deputy Speakers [edit]; Deputy Speakers of the National Assembly. Order: 13; "
        "Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1983–1986; Party: Party 0.")
    # only the cells the quote covers are said
    part = text.index("13 | Mohammad")
    assert table_sentence(text, part, text.index("Khokhar") + len("Khokhar")).endswith(
        "Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar.")
    # two rows: two sentences
    two = table_sentence(text, row, text.index("\n", end + 1))
    assert two.endswith("Party: Party 0. Order: 14; Deputy Speaker: Zafar Ali Shah; Time Duration: 1986–1989; Party: Party 1.")
    assert table_sentence(text, 0, 40) == ""  # prose is left as it is
    assert table_sentence(text, text.index("Role and"), row) == ""  # prose and rows together: as it is


def test_a_row_sentence_skips_an_empty_row_and_an_edit_link_as_heading_and_works_without_a_header():
    from retriever.evidence import table_sentence

    for text in ("Deputy Speakers\n|  |  |\n\n| S/No | Name |\n|---|---|\n| 13 | Haji M. Nawaz Khokhar |\n",
                 "Deputy Speakers\n[edit]\n| S/No | Name |\n|---|---|\n| 13 | Haji M. Nawaz Khokhar |\n"):
        row = text.index("| 13")
        assert table_sentence(text, row, len(text) - 1) == "Deputy Speakers. S/No: 13; Name: Haji M. Nawaz Khokhar."
    bare = "Former officers of the house\n| 11. | Haji Muhammad Nawaz Khokhar | 04-11-1990 |\n"
    row = bare.index("| 11")
    assert table_sentence(bare, row, len(bare) - 1) == (
        "Former officers of the house. 11.; Haji Muhammad Nawaz Khokhar; 04-11-1990.")


async def test_select_passages_fills_every_slot_when_few_pages_were_read(settings):
    """simpleqa-1715 (2026-12-15): two pages, 3 passages each at most, left 2 of 8 slots empty; the
    answer passage ranked below them on one page never reached the extractor."""
    settings.embedding_model, settings.whole_page_words = "", 0
    settings.passages_per_subquestion, settings.max_passages_per_source, settings.passage_words = 8, 3, 12
    things = ["harbour", "orchard", "glacier", "library", "stadium", "meadow", "canyon", "bakery", "lighthouse",
              "vineyard", "observatory", "marketplace", "quarry", "monastery", "greenhouse", "railway"]
    colours = ["amber", "crimson", "violet", "silver", "olive", "scarlet", "teal", "golden"]
    docs = [Document(url=f"https://{s}.org", title=s, text="\n\n".join(
        f"Festival judges near the {t} counted {colours[(i + k) % 8]} kites flying above {things[(i + 5) % 16]} lanes."
        for i, t in enumerate(things[k * 8 : k * 8 + 8]))) for k, s in enumerate(("a", "b"))]
    assert all(len(split_passages(d, 12)) == 8 for d in docs)
    chosen = await select_passages("how many kites were counted at the festival", docs, settings)
    assert len(chosen) == 8 and {p.url for p in chosen} == {"https://a.org", "https://b.org"}


# --- caption units (simpleqa-1715, 2026-12-15) ---------------------------------------------------

FILLER = ("The survey asked speakers about many verbs and recorded how each language marks the causer "
          "and the causee in its grammar, with notes on word order and agreement. ")
CAPTION_PAGE = (
    "Results\n" + FILLER * 3 + "\n"
    "The resulting map is shown in Figure 5, from two perspectives.\n"
    "Semantic maps of causation | 195\n"
    "Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3.\n"
    + FILLER * 2 + "\n"
    "| Event | Label |\n|---|---|\n| curative | CUR |\n"
    "Table 2. Events and their labels used in the maps above.\n"
    "Fig. 3: Cluster analysis of the events.\n"
    + FILLER
)


def test_a_caption_line_is_a_passage_of_its_own():
    doc = Document(url="https://a.org/p.pdf", title="P", text=CAPTION_PAGE)
    passages = split_passages(doc, target_words=60, table_words=400, caption_words=30)
    captions = [p for p in passages if p.caption_start is not None]
    assert [p.text for p in captions] == [
        "Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3.",
        "Table 2. Events and their labels used in the maps above.",
        "Fig. 3: Cluster analysis of the events."]
    assert all(p.caption_start == p.start for p in captions)
    others = [p for p in passages if p.caption_start is None]
    assert not any("Figure 5: A MDS" in p.text or "Fig. 3:" in p.text for p in others)  # not sent twice
    assert any("shown in Figure 5, from" in p.text for p in others)  # a mention in prose is not a caption
    assert any(p.text.startswith("| Event | Label |") for p in others)  # the table stays a table
    for p in passages:
        assert CAPTION_PAGE[p.start : p.start + len(p.text)] == p.text
    # not a caption: mid-line, a letter after the number, no ":" or "."
    for text in ("as in Figure 5: the map", "Figure 4c. The combination is found", "Figure 5 shows the map",
                 "Figures 5: plural"):
        doc = Document(url="u", text=FILLER + "\n" + text + "\n" + FILLER)
        assert all(p.caption_start is None for p in split_passages(doc, 60, caption_words=30)), text


def test_a_short_heading_above_a_caption_goes_with_it():
    """What is left above a caption, too short to be a passage (a heading), is not one alone."""
    text = "Results\nFigure 1: Map of the events.\n" + FILLER
    passages = split_passages(Document(url="u", text=text), target_words=60, caption_words=30)
    assert passages[0].text == "Results\nFigure 1: Map of the events." and passages[0].caption_start == 0
    assert len(passages) == 2


@pytest.mark.parametrize("doc", [Document(url="https://a.org", title="A", text="\n".join(PARAS * 5)), DEPUTY,
                                 Document(url="https://w.org/cm", title="CM", text=TABLE_PAGE)])
@pytest.mark.parametrize("table_words", [0, 400])
def test_a_page_without_a_caption_splits_exactly_as_before(doc, table_words):
    off = split_passages(doc, 40, table_words=table_words, caption_words=0)
    on = split_passages(doc, 40, table_words=table_words, caption_words=60)
    assert [p.model_dump() for p in on] == [p.model_dump() for p in off]


def test_a_chosen_caption_is_widened_with_a_bounded_window_of_the_text_before_it():
    from retriever.evidence import caption_window

    doc = Document(url="https://a.org/p.pdf", title="P", text=CAPTION_PAGE)
    passages = split_passages(doc, target_words=60, table_words=400, caption_words=30)
    fig5 = next(p for p in passages if p.text.startswith("Figure 5"))
    for n in (0, 5, 12, 30):
        w = caption_window(CAPTION_PAGE, fig5, n, [])
        assert CAPTION_PAGE[w.start : w.start + len(w.text)] == w.text  # the page's own text, real offset
        assert w.text.endswith(fig5.text) and w.caption_start == fig5.start
        assert len(w.text.split()) - len(fig5.text.split()) == n
    assert caption_window(CAPTION_PAGE, fig5, 12, []).text.startswith("in Figure 5, from two perspectives.")
    # never into a passage already chosen from the page
    prose = next(p for p in passages if "Figure 5, from" in p.text)
    w = caption_window(CAPTION_PAGE, fig5, 30, [(prose.start, prose.start + len(prose.text))])
    assert w.text == fig5.text
    # never across a table: "Table 2." sits right under one
    table2 = next(p for p in passages if p.text.startswith("Table 2."))
    assert caption_window(CAPTION_PAGE, table2, 30, []).text == table2.text
    # the window keeps the caption's identity, so a follow-up question can leave it out
    from retriever.evidence import passage_key

    assert passage_key(caption_window(CAPTION_PAGE, fig5, 30, [])) == passage_key(fig5)


async def test_a_caption_at_the_end_of_a_long_passage_reaches_the_extractor(settings):
    """simpleqa-1715: the caption that answered closed a 131-word PDF passage about other things,
    which ranked 27th of 37 and never reached the extractor."""
    settings.whole_page_words, settings.passage_words = 0, 120
    settings.passages_per_subquestion, settings.max_passages_per_source = 3, 3
    others = [Document(url=f"https://site{i}.org", title=f"S{i}", text=t) for i, t in enumerate([
        "The paper on semantic maps of causation plots Finnish verbs in Figure 5 and the caption explains the axes.",
        "Reviewers of the semantic maps of causation paper praised Figure 5 because its caption names each dimension.",
        "A talk about the paper on semantic maps of causation showed Figure 5 again and read its caption aloud slowly.",
        "Students copied Figure 5 from the semantic maps of causation paper, caption and all, into their own notes.",
        "Two dimensions of the semantic maps of causation are named in the paper, and Figure 5 plots them for verbs.",
        "An MDS plot like Figure 5 needs a caption; the semantic maps of causation paper gives one under the plot."])]
    caption = "Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3."
    paper = Document(url="https://levshina.github.io/p.pdf", title="Semantic maps of causation",
                     text=FILLER * 3 + "\n" + caption + "\n")
    assert len(split_passages(paper, 120)) == 1  # off: the caption closes one long passage about other things
    question = "Which dimensions does the MDS solution in Figure 5 of the semantic maps of causation paper show?"
    settings.caption_context_words = 0
    assert not any(caption in p.text for p in await select_passages(question, [paper, *others], settings))
    settings.caption_context_words = 30
    hit = [p for p in await select_passages(question, [paper, *others], settings) if caption in p.text]
    assert hit and hit[0].text.endswith(caption)
    assert len(hit[0].text.split()) == 30 + len(caption.split())  # the caption and 30 words before it
    assert paper.text[hit[0].start : hit[0].start + len(hit[0].text)] == hit[0].text


def test_passage_text_puts_the_page_title_first_only_when_asked():
    from retriever.evidence import passage_text

    p = Passage(url="u", title="Semantic maps of causation", text="| 5 | MDS |", start=0, context="Figures; | No. | Name |")
    assert passage_text(p) == "Figures; | No. | Name |\n| 5 | MDS |"
    assert passage_text(p, title=True) == "Semantic maps of causation\nFigures; | No. | Name |\n| 5 | MDS |"
    untitled = Passage(url="u", text="Figure 5: A MDS solution", start=0)
    assert passage_text(untitled, title=True) == passage_text(untitled) == "Figure 5: A MDS solution"


def test_bm25_finds_a_passage_by_its_page_title_when_asked():
    """A caption that names its subject only in the page's title (report P1.4)."""
    caption = Passage(url="https://a.org/p.pdf", title="Semantic maps of causation", start=0,
                      text="Figure 5: A MDS solution Top: dimensions 1 and 2.")
    others = [Passage(url=f"https://s{i}.org", title=f"Notes {i}", start=0,
                      text=f"The caption of Figure 5 in paper {i} on rainfall names its dimensions.") for i in range(6, 12)]
    query = "semantic maps of causation figure 5 caption"
    assert bm25_rank(query, [*others, caption], 1)[0].url != caption.url
    assert bm25_rank(query, [*others, caption], 1, title=True)[0].url == caption.url


async def test_rank_with_title_reaches_every_ranker_but_never_the_extractor(settings, monkeypatch):
    from retriever import evidence

    scored, embedded = [], []

    class Model:
        def score(self, pairs):
            scored.extend(pairs)
            return [float("causation" in text.lower()) for _, text in pairs]

    class Embedder:
        def encode(self, texts):
            import numpy as np

            embedded.extend(texts)
            return np.ones((len(texts), 2), dtype=np.float32)

    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: Model())
    monkeypatch.setattr(evidence, "load_embedder", lambda name: Embedder())
    settings.rerank, settings.whole_page_words, settings.passage_words = "onnx", 0, 30
    caption = "Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3."
    paper = Document(url="https://a.org/p.pdf", title="Semantic maps of causation",
                     text=FILLER + "\n\n" + caption + "\n\n" + FILLER)
    question = "What is the caption of Figure 5 in the semantic maps of causation paper?"
    settings.rank_with_title = False
    await select_passages(question, [paper], settings)
    assert not any("Semantic maps" in t for _, t in scored) and not any("Semantic maps" in t for t in embedded)
    scored.clear()
    embedded.clear()
    settings.rank_with_title = True
    chosen = await select_passages(question, [paper], settings)
    assert scored and all(t.startswith("Semantic maps of causation\n") for _, t in scored)
    assert embedded and all(t.startswith("Semantic maps of causation\n") for t in embedded[:-1])  # the last: the query
    assert all(not p.text.startswith("Semantic maps") and paper.text[p.start : p.start + len(p.text)] == p.text
               for p in chosen)  # the extractor reads the page's own text

import itertools

import pytest

from retriever.cross_encoder import MAX_TOKENS, QUERY_ROOM, TokenEstimate
from retriever.evidence import (
    bm25_rank,
    diversify,
    passage_text,
    scored_text,
    select_passages,
    shown_text,
    split_passages,
)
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


def test_diversify_leaves_slots_empty_rather_than_go_past_the_per_page_cap():
    """The refill past the cap (2026-12-15) gained no answer on the fixtures and added words; it
    was removed (2026-12-16). Passages stay in rank order."""
    topics = ["apples ripen in autumn orchards", "bees pollinate spring blossoms", "frost damages young buds",
              "pruning happens during winter dormancy", "cider presses run in October"]
    a = [Passage(url="https://a.org", text=f"Growers note that {t}.", start=i) for i, t in enumerate(topics)]
    dup = Passage(url="https://b.org", text=a[0].text, start=0)
    other = Passage(url="https://c.org", text="A completely different statement about rivers and boats.", start=0)
    chosen = diversify(a[:2] + [dup, other] + a[2:], limit=8, per_source=2)
    assert [p.text for p in chosen] == [p.text for p in [*a[:2], other]]  # 3 of 8 slots: the cap holds
    copies = [Passage(url=f"https://d{i}.org", text="The same sentence about kites.", start=0) for i in range(5)]
    assert len(diversify(copies, limit=8, per_source=2)) == 1  # near copies never fill a slot


def test_a_passage_is_a_copy_only_when_it_adds_no_word():
    """simpleqa-1715 on the PC (2026-12-16): academia.edu's figure page gave the caption glued to the
    paper's abstract; the old test (token_set_ratio >= 92) dropped it as a copy of the abstract on
    another site (95), and the answer with it. A passage whose words are all in a chosen one, in
    any order or case, is still a copy."""
    abstract = ("The present paper discusses connectivity and proximity maps of causative constructions and "
                "combines them with different types of typological data from corpora and grammars.")
    chosen_first = Passage(url="https://mpi.nl/item", text=abstract, start=0)
    caption = Passage(url="https://academia.edu/fig5", start=0,
                      text="Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3. " + abstract)
    shorter = Passage(url="https://other.org", text="Proximity MAPS of causative constructions, and typological data.",
                      start=0)
    chosen = diversify([chosen_first, caption, shorter], limit=8, per_source=2)
    assert [p.url for p in chosen] == ["https://mpi.nl/item", "https://academia.edu/fig5"]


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


RULER = TokenEstimate()
ROOM = MAX_TOKENS - QUERY_ROOM
TABLE_LINES = ("| Deputy Speakers of the National Assembly |  |  |  |\n|---|---|---|---|\n"
               "| Order | Deputy Speaker | Time Duration | Party |")


def is_row(line: str) -> bool:
    return line.startswith("|") and line.endswith("|")


def test_a_table_that_fits_is_one_section_its_header_shown_above_its_rows():
    """2904: the table was cut after row 9, and the passage holding row 13 ranked 8th of the page."""
    passages = split_passages(DEPUTY, target_words=120, tables=RULER)
    tables = [p for p in passages if "| 13 | Mohammad Nawaz Khokhar" in p.text]
    assert len(tables) == 1
    table = tables[0]
    assert table.text.startswith("| 1 | Muhammad Hashim Gazdar") and "| 20 | Zahid Akram Durrani" in table.text
    assert table.header == TABLE_LINES and table.context == "List of Deputy Speakers [edit]"
    assert passage_text(table) == f"List of Deputy Speakers [edit]\n{TABLE_LINES}\n{table.text}"
    assert shown_text(table) == f"{TABLE_LINES}\n{table.text}"  # what the model reads under the label
    assert "Role and responsibilities" not in table.text and "See also" not in table.text  # no prose merged in
    # the heading went with the table: no passage holds it, so it is never a passage alone
    assert not any("List of Deputy Speakers" in p.text for p in passages)
    for p in passages:
        assert DEPUTY.text[p.start : p.start + len(p.text)] == p.text


def big_table(rows: int) -> Document:
    body = "\n".join(f"| {i} | Officer number {i} of the assembly | {1900 + i} | Party {i % 5} |" for i in range(1, rows + 1))
    text = (PARAS[0] + "\n" + "Officers of the assembly\n" + "| No. | Name | Year | Party |\n|---|---|---|---|\n"
            + body + "\n" + PARAS[1])
    return Document(url="https://a.org/officers", title="Officers", text=text)


def test_a_big_table_comes_in_sections_of_whole_rows_that_fit_what_the_cross_encoder_reads():
    doc = big_table(120)
    sections = [p for p in split_passages(doc, target_words=40, tables=RULER) if p.header]
    assert len(sections) > 2
    rows_seen = []
    for p in sections:
        assert p.header == "| No. | Name | Year | Party |\n|---|---|---|---|" and p.context == "Officers of the assembly"
        assert RULER.count(passage_text(p)) <= ROOM  # heading, header and rows: all read
        assert all(is_row(line) for line in p.text.splitlines())  # never cut in a row
        assert "| No. |" not in p.text  # the header is shown, not repeated as a row
        rows_seen += p.text.splitlines()
        assert doc.text[p.start : p.start + len(p.text)] == p.text
    for i in range(1, 121):
        assert any(line.startswith(f"| {i} | Officer number {i} ") for line in rows_seen)
    for before, after in itertools.pairwise(sections):  # neighbours share one row
        assert before.text.splitlines()[-1] == after.text.splitlines()[0]


def test_the_sections_are_sized_by_the_ruler_given_not_by_words():
    class Heavy:  # ten tokens a word: the same table needs many more sections
        def count(self, text):
            return 10 * len(text.split())

        def cut(self, text, tokens):
            return " ".join(text.split()[: tokens // 10])

    doc = big_table(15)
    light = [p for p in split_passages(doc, target_words=40, tables=RULER) if p.header]
    heavy = [p for p in split_passages(doc, target_words=40, tables=Heavy()) if p.header]
    assert len(light) == 1 and len(heavy) > 5
    assert all(Heavy().count(passage_text(p)) <= ROOM for p in heavy)


def test_a_header_too_wide_is_cut_so_rows_still_fit():
    columns = [f"Column {i} with a long descriptive name" for i in range(1, 41)]
    header = "| " + " | ".join(columns) + " |\n|" + "---|" * 40
    rows = "\n".join("| " + " | ".join(f"{r}.{c}" for c in range(1, 41)) + " |" for r in range(1, 4))
    doc = Document(url="u", text=f"{header}\n{rows}")
    sections = split_passages(doc, target_words=40, tables=RULER)
    assert RULER.count(header) > ROOM // 2
    for p in sections:
        assert RULER.count(p.header) <= ROOM // 2 and header.startswith(p.header)
        assert p.text.startswith("| ") and all(is_row(line) for line in p.text.splitlines())
    assert "".join(p.text for p in sections).count("| 1.1 |") == 1


def test_a_row_longer_than_the_room_is_a_section_of_its_own():
    long_row = "| 2 | " + " ".join(f"word{i}" for i in range(600)) + " |"
    doc = Document(url="u", text=f"| No. | Text |\n|---|---|\n| 1 | short |\n{long_row}\n| 3 | short |")
    sections = split_passages(doc, target_words=40, tables=RULER)
    assert [p.text for p in sections] == ["| 1 | short |", long_row, "| 3 | short |"]
    assert all(p.header == "| No. | Text |\n|---|---|" for p in sections)


def test_a_table_without_a_header_row_shows_its_heading_only():
    doc = Document(url="u", text=f"{PARAS[0]}\nPrices\n| apples | 3 |\n| pears | 4 |\n| plums | 5 |")
    table = next(p for p in split_passages(doc, target_words=40, tables=RULER) if "| apples |" in p.text)
    assert table.text == "| apples | 3 |\n| pears | 4 |\n| plums | 5 |" and table.header == "" and table.context == "Prices"


def test_a_table_that_is_all_header_is_one_passage_of_its_own_text():
    doc = Document(url="u", text=f"{PARAS[0]}\n| Name | Year |\n|---|---|")
    table = [p for p in split_passages(doc, target_words=40, tables=RULER) if "| Name |" in p.text]
    assert len(table) == 1 and table[0].text == "| Name | Year |\n|---|---|" and table[0].header == ""


def test_with_table_sections_off_a_table_is_split_like_prose():
    passages = split_passages(DEPUTY, target_words=60, tables=None)
    assert not any("| 1 | Muhammad Hashim Gazdar" in p.text and "| 20 | Zahid Akram Durrani" in p.text for p in passages)
    assert not any(p.header for p in passages)


def test_a_small_page_is_one_passage_unless_it_holds_a_table():
    small = Document(url="https://a.org", title="A", text="\n".join(PARAS))
    assert len(split_passages(small, target_words=30, tables=RULER, whole_page_words=400)) == 1
    assert split_passages(small, target_words=30, whole_page_words=400)[0].text == small.text.strip()
    long = Document(url="https://a.org", title="A", text="\n".join(PARAS * 20))
    assert len(split_passages(long, target_words=30, whole_page_words=400)) > 1
    assert len(split_passages(small, target_words=30, whole_page_words=0)) > 1
    with_table = Document(url="https://a.org", title="A", text=PARAS[0] + "\n| No. | Name |\n|---|---|\n| 1 | Ada |")
    parts = split_passages(with_table, target_words=30, tables=RULER, whole_page_words=400)
    assert [p.text for p in parts] == [PARAS[0], "| 1 | Ada |"] and parts[1].header == "| No. | Name |\n|---|---|"
    assert len(split_passages(with_table, target_words=30, tables=None, whole_page_words=400)) == 1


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


async def test_the_cross_encoder_scores_a_section_as_heading_header_and_rows(settings, monkeypatch):
    from retriever import evidence

    class Model:
        counter = RULER

        def __init__(self):
            self.texts = []

        def score(self, pairs):
            self.texts += [t for _, t in pairs]
            return [float("Khokhar" in t) for _, t in pairs]

    model = Model()
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: model)
    settings.rerank, settings.embedding_model = "onnx", ""
    chosen = await select_passages("Who was the 13th Deputy Speaker?", [DEPUTY], settings)
    section = next(p for p in chosen if "| 13 | Mohammad Nawaz Khokhar" in p.text)
    assert f"Deputy Speaker\nList of Deputy Speakers [edit]\n{TABLE_LINES}\n{section.text}" in model.texts  # title first
    settings.table_section_titles, model.texts = False, []
    await select_passages("Who was the 13th Deputy Speaker?", [DEPUTY], settings)
    assert f"List of Deputy Speakers [edit]\n{TABLE_LINES}\n{section.text}" in model.texts


@pytest.mark.parametrize("whole_page_words", [400, 0])
async def test_row_13_reaches_the_extractor_with_its_header(settings, whole_page_words):
    """2904 with today's defaults: the section with row 13, the header shown above it, is among
    the passages sent, whether or not small pages are kept whole."""
    settings.whole_page_words, settings.embedding_model = whole_page_words, ""
    settings.passages_per_subquestion, settings.max_passages_per_source = 3, 3
    question = "Who was the 13th Deputy Speaker of the National Assembly of Pakistan?"
    chosen = await select_passages(question, [DEPUTY], settings)
    holder = [p for p in chosen if "| 13 | Mohammad Nawaz Khokhar" in p.text]
    assert holder and "| Order | Deputy Speaker | Time Duration | Party |" in holder[0].header


def test_the_model_reads_the_header_above_the_rows_but_cannot_quote_it():
    from retriever.rounds import passages_text, quote_found

    section = next(p for p in split_passages(DEPUTY, target_words=120, tables=RULER) if p.header)
    section.id = "P1"
    shown = passages_text([section])
    assert shown.startswith("[P1] (from Deputy Speaker; List of Deputy Speakers [edit])\n" + TABLE_LINES + "\n| 1 |")
    assert quote_found("| 13 | Mohammad Nawaz Khokhar |", section.text)
    assert not quote_found("| Order | Deputy Speaker |", section.text)


KYOTO_COUNTRIES = ["Australia", "Austria", "Belarus[5]*", "Belgium", "Bulgaria*", "Croatia*", "Cyprus", "Czech Republic*",
                   "Denmark", "Estonia*", "European Union", "Finland", "France", "Germany", "Greece", "Hungary*", "Iceland",
                   "Ireland", "Italy", "Kazakhstan*", "Latvia*", "Liechtenstein", "Lithuania*", "Luxembourg", "Malta",
                   "Monaco", "Netherlands", "Norway", "Poland*", "Portugal", "Romania*", "Slovakia*", "Slovenia*", "Spain",
                   "Sweden", "Switzerland", "Ukraine*", "United Kingdom", "Canada[13]", "Japan[14]", "New Zealand[15]"]
KYOTO_HEADER = ("| Party | Quantified emission limitation or reduction commitment (2008–2012) (percentage of base year or "
                "period) | Quantified emission limitation or reduction commitment (2013–2020) (percentage of base year or "
                "period) | Reference year[1] | Quantified emission limitation or reduction commitment (2013–2020) "
                "(expressed as percentage of reference year)[1] | Pledges for the reduction of greenhouse gas emissions "
                "by 2020 (percentage of reference year)[2] |\n|---|---|---|---|---|---|")


def test_gen_066_japans_row_is_read_with_the_header_that_names_its_value():
    """gen-066 (2026-12-17): the Doha amendment's Annex B table, whole up to 400 words, ran to 820
    tokens; Japan's row sat at token 866 of the pair and the cross-encoder, reading 512, never saw it."""
    rows = "\n".join(f"| {c} | {94 if c.startswith(('Japan', 'Canada', 'Hungary')) else 92} | 80[4] | NA | NA |  |"
                      for c in KYOTO_COUNTRIES)
    doc = Document(url="https://en.wikisource.org/doha", title="Doha Amendment",
                   text=f"A. Annex B to the Kyoto Protocol\n{KYOTO_HEADER}\n{rows}\nB. Annex A to the Kyoto Protocol")
    holder = [p for p in split_passages(doc, target_words=120, tables=RULER) if "| Japan[14] | 94 |" in p.text]
    assert holder and all(RULER.count(passage_text(p)) <= ROOM for p in holder)
    assert holder[0].header == KYOTO_HEADER and holder[0].context == "A. Annex B to the Kyoto Protocol"


# --- the page title in front of a table section (simpleqa-4223, 2026-12-17) ----------------------

CODD = Document(
    url="https://en.wikipedia.org/wiki/SIGMOD_Edgar_F._Codd_Innovations_Award",
    title="SIGMOD Edgar F. Codd Innovations Award",
    text="The ACM SIGMOD Edgar F. Codd Innovations Award is a lifetime research achievement award given by the ACM "
    "Special Interest Group on Management of Data at its yearly conference.\nRecipients\n| Year | Name |\n|---|---|\n"
    + "\n".join(f"| {y} | Recipient {y} |" for y in range(2020, 1994, -1)) + "\n| 1995 | David DeWitt |\n"
    "See also\nList of computer science awards",
)


def test_simpleqa_4223_a_table_section_is_scored_with_its_page_title_in_front():
    """simpleqa-4223 (2026-12-17): the section holding "1995 | David DeWitt" read "Recipients",
    the header and rows of years and names; nothing named the award, and the cross-encoder scored it
    -1.67 (rank 14 to 17 of 19). With the page title in front, 2.50."""
    section = next(p for p in split_passages(CODD, target_words=120, tables=RULER, titles=True) if p.header)
    assert "| 1995 | David DeWitt |" in section.text
    assert section.scored_title == CODD.title
    assert scored_text(section) == f"{CODD.title}\nRecipients\n| Year | Name |\n|---|---|\n{section.text}"
    assert passage_text(section) == f"Recipients\n| Year | Name |\n|---|---|\n{section.text}"  # BM25 and meaning
    assert shown_text(section) == f"| Year | Name |\n|---|---|\n{section.text}"  # the model: the label names the page
    assert CODD.title not in section.text  # never quotable
    prose = [p for p in split_passages(CODD, target_words=120, tables=RULER, titles=True) if not p.header]
    assert prose and all(p.scored_title == "" and scored_text(p) == passage_text(p) for p in prose)
    off = next(p for p in split_passages(CODD, target_words=120, tables=RULER) if p.header)
    assert off.scored_title == "" and scored_text(off) == passage_text(off)


def test_the_title_is_counted_when_a_table_is_sized_so_its_rows_still_fit():
    long_title = Document(url="https://a.org/officers", title=" ".join(["Officers"] * 150), text=big_table(120).text)
    plain = [p for p in split_passages(big_table(120), target_words=40, tables=RULER, titles=True) if p.header]
    titled = [p for p in split_passages(long_title, target_words=40, tables=RULER, titles=True) if p.header]
    assert len(titled) > len(plain)  # the title takes room the rows had
    assert all(RULER.count(scored_text(p)) <= ROOM for p in plain + titled)
    assert all(p.scored_title == long_title.title for p in titled)


# --- headings with their tables, ordinals as numbers (simpleqa-2904, 2026-12-15) -----------------


def test_a_short_heading_goes_with_the_table_below_it_and_is_never_a_passage_alone():
    """2904: the pending text above a table was flushed on its own, so a heading of a few words
    became a passage and took the top ranks above the table it named."""
    prose = "The assembly elects its officers at the first sitting after a general election is held. " * 3
    table = "| Order | Name |\n|---|---|\n" + "".join(f"| {i} | Officer {i} |\n" for i in range(1, 6))
    text = f"{prose}\nDeputy Speakers\n{table}Former officers\n{table}Notes\nThe list ends here after five officers."
    doc = Document(url="https://a.org", title="A", text=text)
    passages = split_passages(doc, target_words=40, tables=RULER)
    assert not any(p.text in ("Deputy Speakers", "Former officers") for p in passages)  # no heading alone
    sections = [p for p in passages if p.header]
    assert [p.context for p in sections] == ["Deputy Speakers", "Former officers"]
    assert all(p.text.startswith("| 1 | Officer 1 |") and p.header == "| Order | Name |\n|---|---|" for p in sections)
    assert passages[0].text.startswith("The assembly") and "Deputy Speakers" not in passages[0].text
    for p in passages:
        assert text[p.start : p.start + len(p.text)] == p.text
    # a page that opens with its heading and table: the heading still goes with the table
    top = split_passages(Document(url="u", text=f"Deputy Speakers\n{table}"), target_words=40, tables=RULER)
    assert len(top) == 1 and top[0].context == "Deputy Speakers" and top[0].text.startswith("| 1 |")


def test_a_long_line_above_a_table_stays_with_the_prose():
    sentence = "This long introduction explains in many words how the officers below were chosen by vote."
    table = "| Order | Name |\n|---|---|\n" + "".join(f"| {i} | Officer {i} |\n" for i in range(1, 6))
    text = f"{sentence} {sentence}\n{table}"
    passages = split_passages(Document(url="u", text=text), target_words=40, tables=RULER)
    assert passages[0].text == f"{sentence} {sentence}" and passages[1].text.startswith("| 1 | Officer 1 |")
    assert passages[1].context == "" and passages[1].header == "| Order | Name |\n|---|---|"


def test_a_heading_ending_in_a_colon_stays_with_the_prose():
    """Only a heading line (short, no sentence end) or a line of brackets goes with the table; a
    lead-in such as "The officers were:" is prose, and no text but the header is ever dropped."""
    table = "| Order | Name |\n|---|---|\n| 1 | Ada |\n| 2 | Bo |"
    text = f"{PARAS[0]}\nThe officers were:\n{table}"
    passages = split_passages(Document(url="u", text=text), target_words=40, tables=RULER)
    assert passages[0].text == f"{PARAS[0]}\nThe officers were:" and passages[1].text == "| 1 | Ada |\n| 2 | Bo |"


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


async def test_select_passages_keeps_the_per_page_cap_when_few_pages_were_read(settings):
    """Two pages, 3 passages each at most: 6 of 8 slots. The refill past the cap was removed
    (2026-12-16): on the fixtures it gained no answer and added words."""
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
    assert len(chosen) == 6 and [p.url for p in chosen].count("https://a.org") == 3


def _three_pages():
    """Page a and b hold the query's words; page c only mentions one of them, once."""
    text = {"a": ["cycle life energy density lfp nmc", "cycle life lfp nmc chemistry"],
            "b": ["energy density lfp nmc cells", "cycle life energy density compared"],
            "c": ["a table of chemistries: lfp 4000 cycles", "unrelated words here entirely"]}
    return [Passage(url=f"https://{site}.org", text=t, start=i * 100) for site, ts in text.items()
            for i, t in enumerate(ts)]


def test_every_page_read_sends_its_best_passage_to_the_cross_encoder(settings):
    from retriever.evidence import hybrid_rank

    s = settings.model_copy(update={"bm25_candidates": 3, "embedding_model": ""})
    passages = _three_pages()
    heard = hybrid_rank("cycle life energy density lfp nmc", passages, s)
    assert {p.url for p in heard[:3]} <= {"https://a.org", "https://b.org"}  # the BM25 top 3
    assert "https://c.org" in {p.url for p in heard}
    assert heard[-1].text == "a table of chemistries: lfp 4000 cycles"  # c's best, after the candidates
    assert len({(p.url, p.start) for p in heard}) == len(heard)  # each passage once
    off = hybrid_rank("cycle life energy density lfp nmc", passages, s.model_copy(update={"rerank_every_page": False}))
    assert "https://c.org" not in {p.url for p in off} and len(off) == 3


class _Embedder:
    """A stand-in for the static embedding model: deterministic vectors from the words of a text."""

    def encode(self, texts):
        import numpy as np

        rows = [[sum(w in t.lower() for w in ("cat", "sleep", "hour")), len(t) % 7 + 1, t.count(" ") % 5 + 1] for t in texts]
        m = np.array(rows, dtype=np.float32)
        return m / np.linalg.norm(m, axis=1, keepdims=True)


class _CrossEncoder:
    def __init__(self):
        self.pairs = 0

    def score(self, pairs):
        self.pairs += len(pairs)
        return [sum(t.lower().count(w) for w in ("cat", "sleep", "hour")) + len(t) / 1e4 for _, t in pairs]


def _pages():
    return [Document(url=f"https://{name}.org/x", title=name, text="\n".join(PARAS[i:] + PARAS[:i]) * 2)
            for i, name in enumerate(["a", "b", "c", "d"])]


@pytest.mark.parametrize("per_page", [0, 1, 3, 50])
async def test_passages_scored_as_pages_arrive_are_the_ones_chosen_at_the_end(settings, monkeypatch, per_page):
    """Scoring early changes how much is left for the end, never what is chosen."""
    from retriever import evidence

    model = _CrossEncoder()
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: model)
    monkeypatch.setattr(evidence, "load_embedder", lambda name: _Embedder())
    settings.rerank, settings.embedding_model, settings.whole_page_words = "onnx", "fake", 0
    settings.bm25_candidates = 4
    docs = _pages()
    query, question = "cats sleep hours domestic cats", "How long do cats sleep?"
    today = await select_passages(query, docs, settings, rerank_query=question)
    today_pairs, model.pairs = model.pairs, 0

    settings.early_rerank_per_page = per_page
    scores = evidence.PassageScores(query, question, settings)
    for doc in docs:
        scores.add(doc)
    chosen = await select_passages(query, docs, settings, rerank_query=question, scores=scores)
    assert [(p.url, p.start, p.score) for p in chosen] == [(p.url, p.start, p.score) for p in today]
    assert scores.counts["late"] + scores.counts["early"] == model.pairs
    assert scores.counts["early"] == (0 if per_page == 0 else model.pairs - scores.counts["late"])
    if per_page == 0:
        assert scores.counts["late"] == today_pairs
    if per_page == 50:  # every passage scored early: nothing is left for the end
        assert scores.counts["late"] == 0


async def test_a_page_whose_early_scoring_failed_is_still_read_at_the_end(settings, monkeypatch):
    from retriever import evidence

    monkeypatch.setattr(evidence, "load_embedder", lambda name: _Embedder())
    settings.embedding_model, settings.whole_page_words = "fake", 0
    docs = _pages()
    today = await select_passages("cats sleep", docs, settings)

    real, calls = evidence.similarities, []

    def broken_once(*args):  # the page's early work fails; the end works as before
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("no model here")
        return real(*args)

    monkeypatch.setattr(evidence, "similarities", broken_once)
    scores = evidence.PassageScores("cats sleep", "", settings)
    scores.add(docs[0])
    chosen = await select_passages("cats sleep", docs, settings, scores=scores)
    assert [(p.url, p.start) for p in chosen] == [(p.url, p.start) for p in today]


async def test_passages_excluded_at_the_end_are_left_out(settings):
    """Another unit can show passages while this one reads: what is excluded is decided at the end."""
    from retriever import evidence

    settings.whole_page_words = 0
    docs = _pages()
    scores = evidence.PassageScores("cats sleep", "", settings)
    for doc in docs:
        scores.add(doc)
    first = await select_passages("cats sleep", docs, settings)
    shown = {(first[0].url, first[0].start)}
    chosen = await select_passages("cats sleep", docs, settings, exclude=shown, scores=scores)
    assert shown.isdisjoint({(p.url, p.start) for p in chosen})
    assert [(p.url, p.start) for p in chosen] == [(p.url, p.start) for p in
                                                  await select_passages("cats sleep", docs, settings, exclude=shown)]


def _page_with_sections():
    from retriever.models import Document

    text = ("David DeWitt\nDavid DeWitt is a computer scientist known for databases and much else besides that.\n"
            "Early life\nHe was born in 1948 in a small town and studied at a college nearby for years.\n"
            "Awards\nHe received the Codd Innovations Award in 1995 for his work on parallel database systems.\n"
            "References\n[edit]\n- ↑ Smith, J. (2001). Retrieved 5 May 2020.\n- ↑ \"DeWitt\". Archived from the original on 3 March 2016.\n")
    return Document(url="https://en.wikipedia.org/wiki/David_DeWitt", title="David DeWitt", text=text)


def test_passage_titles_give_the_reranker_the_page_and_section():
    from retriever import evidence as ev

    passages = ev.split_passages(_page_with_sections(), 30, prose_titles=True, heading_splits=True)
    awards = next(p for p in passages if "Codd" in p.text)
    assert awards.text.startswith("Awards") and awards.scored_title == "David DeWitt"  # its own heading is in its text
    early = next(p for p in passages if "born in 1948" in p.text)
    assert ev.scored_text(early).startswith("David DeWitt")
    plain = ev.split_passages(_page_with_sections(), 30)
    assert all(not p.scored_title for p in plain)  # off by default


def test_heading_splits_start_a_passage_at_each_section():
    from retriever import evidence as ev

    passages = ev.split_passages(_page_with_sections(), 30, heading_splits=True)
    assert any(p.text.startswith("Awards") for p in passages)
    assert not any("Early life" in p.text and "Awards" in p.text for p in passages)


def test_reference_lists_are_found_and_kept_out_of_the_first_places():
    from retriever import evidence as ev
    from retriever.models import Passage

    passages = ev.split_passages(_page_with_sections(), 30, heading_splits=True)
    refs = [p for p in passages if ev.is_reference_list(p)]
    assert len(refs) == 1 and "Retrieved" in refs[0].text
    assert not any(ev.is_reference_list(p) for p in passages if "Codd" in p.text)
    ranked = [refs[0]] + [Passage(url="b", text=f"text {i}", start=i) for i in range(5)]
    assert [p.text for p in ev.place_reference_lists(ranked, "below3")][3] == refs[0].text
    assert ev.place_reference_lists(ranked, "keep") == ranked
    assert refs[0] not in ev.place_reference_lists(ranked, "drop")
    late = [Passage(url="b", text=f"text {i}", start=i) for i in range(5)] + [refs[0]]
    assert ev.place_reference_lists(late, "below3") == late  # one ranked lower keeps its place


async def test_a_second_reranker_reorders_only_the_first_ones_best(monkeypatch):
    from retriever import evidence as ev
    from retriever.config import Settings
    from retriever.models import Passage

    class Reverse:
        def score(self, pairs):
            return [float(i) for i in range(len(pairs))]  # the last of the top scores highest

    monkeypatch.setattr(ev, "load_cross_encoder", lambda *a: Reverse())
    ranked = [Passage(url="u", text=f"p{i}", start=i) for i in range(6)]
    s = Settings(second_rerank="onnx", second_rerank_top=3)
    out = await ev.second_rerank("q", ranked, s)
    assert [p.text for p in out] == ["p2", "p1", "p0", "p3", "p4", "p5"]
    assert await ev.second_rerank("q", ranked, Settings()) == ranked  # off by default

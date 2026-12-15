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
    chosen = diversify(a + [dup, other], limit=10, per_source=2)
    urls = [p.url for p in chosen]
    assert urls.count("https://a.org") == 2
    assert "https://b.org" not in urls
    assert "https://c.org" in urls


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
    assert table.text.startswith("| Deputy Speakers of the National Assembly") and "| 20 | Zahid Akram Durrani" in table.text
    assert "Role and responsibilities" not in table.text and "See also" not in table.text  # no prose merged in
    for p in passages:
        assert DEPUTY.text[p.start : p.start + len(p.text)] == p.text


def test_a_big_table_comes_in_windows_of_whole_rows_each_with_the_real_header():
    passages = split_passages(DEPUTY, target_words=120, table_words=60)
    windows = [p for p in passages if p.text.lstrip().startswith("|")]
    assert len(windows) > 2
    rows_seen = []
    for w in windows:
        assert all(line.startswith("|") and line.endswith("|") for line in w.text.splitlines())  # never cut in a row
        rows_seen += w.text.splitlines()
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

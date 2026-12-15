import pytest

from retriever.models import Document, ExtractedClaim, Passage, VerifiedClaim
from retriever.verify import check_quotes, check_support, locate_quote, normalize_with_map, page_for_offset

TEXT = "The Eiffel Tower was completed in March 1889.\nIt is 330  metres tall — the tallest in Paris."


def test_normalize_maps_back_to_original_indices():
    norm, index = normalize_with_map("A’s  “big”\n\nday")
    assert norm == "a's \"big\" day"
    assert len(norm) == len(index)
    assert index[0] == 0 and index[-1] == len("A’s  “big”\n\nday") - 1


def test_exact_quote_found():
    start, end, score = locate_quote("completed in March 1889", TEXT, 90)
    assert TEXT[start:end] == "completed in March 1889"
    assert score == 100.0


def test_quote_with_different_dashes_and_spacing_is_found():
    start, end, _ = locate_quote("It is 330 metres tall - the tallest", TEXT, 90)
    assert TEXT[start:end].startswith("It is 330")
    assert TEXT[start:end].endswith("tallest")


def test_small_typo_is_tolerated_but_span_comes_from_source():
    start, end, score = locate_quote("was completed in Marhc 1889", TEXT, 85)
    assert 85 <= score < 100
    assert "March 1889" in TEXT[start:end]


def test_fabricated_quote_is_rejected():
    assert locate_quote("The tower was demolished in 1925 after a storm", TEXT, 90) is None


def test_match_is_expanded_to_whole_words():
    start, end, _ = locate_quote("ompleted in March", TEXT, 80)
    assert TEXT[start:end].startswith("completed")


def _doc_and_passages():
    doc = Document(url="https://example.org/tower", title="Tower", text=TEXT)
    p1 = Passage(id="P1", url=doc.url, title="Tower", text=TEXT.split("\n")[0], start=0)
    second = TEXT.split("\n")[1]
    p2 = Passage(id="P2", url=doc.url, title="Tower", text=second, start=TEXT.index(second))
    return doc, [p1, p2]


def test_check_quotes_keeps_real_and_drops_fabricated(ctx):
    doc, passages = _doc_and_passages()
    extracted = [
        ExtractedClaim(claim="The tower was finished in 1889.", quote="was completed in March 1889", passage_id="P1"),
        # wrong passage id, but the quote exists in P2: still verified
        ExtractedClaim(claim="It is 330 m tall.", quote="It is 330 metres tall", passage_id="P1"),
        ExtractedClaim(claim="It was painted gold.", quote="the tower was painted bright gold in 2001", passage_id="P2"),
        ExtractedClaim(claim="Too short.", quote="1889", passage_id="P1"),
    ]
    results = check_quotes(ctx, extracted, passages, {doc.url: doc}, "S1")
    claims = [c for c, _ in results]
    assert [c.claim for c in claims] == ["The tower was finished in 1889.", "It is 330 m tall."]
    assert claims[0].quote == "was completed in March 1889"
    assert claims[1].quote == "It is 330 metres tall"
    assert claims[0].domain == "example.org"
    assert ctx.stats.claims_quote_not_found == 2



def test_a_verified_claim_keeps_the_passage_its_quote_was_found_in_for_the_answer_check(ctx):
    from retriever.grounding import quote_found

    doc, passages = _doc_and_passages()
    spanning = TEXT.split("\n")[0][-20:] + " " + TEXT.split("\n")[1][:20]  # runs over both passages
    extracted = [
        ExtractedClaim(claim="It is 330 m tall.", quote="It is 330 metres tall", passage_id="P2"),
        ExtractedClaim(claim="Both.", quote=spanning, passage_id="P1"),
    ]
    tall, both = (c for c, _ in check_quotes(ctx, extracted, passages, {doc.url: doc}, "S1"))
    assert tall.passage == passages[1].text
    assert both.passage == TEXT[: TEXT.index("tall") + 4]  # from the cited passage's start to the quote's end (whole words)
    assert quote_found(tall.quote, tall.passage) and quote_found(both.quote, both.passage)
    assert "passage" not in tall.model_dump()


def test_pdf_page_numbers():
    doc = Document(url="u", text="page one\n\npage two\n\npage three", kind="pdf", page_offsets=[0, 10, 20])
    assert page_for_offset(doc, 0) == 1
    assert page_for_offset(doc, 12) == 2
    assert page_for_offset(doc, 25) == 3
    assert page_for_offset(Document(url="u", text="x"), 5) is None


@pytest.mark.asyncio
async def test_support_check_off_keeps_everything(ctx):
    claim = VerifiedClaim(claim="c", quote="q", url="u")
    assert await check_support(ctx, None, [(claim, "context")]) == [claim]


@pytest.mark.asyncio
async def test_llm_support_check_drops_unsupported(ctx):
    from tests.conftest import FakeLLM

    ctx.settings.support_check = "llm"
    a = VerifiedClaim(claim="supported", quote="q1", url="u")
    b = VerifiedClaim(claim="not supported", quote="q2", url="u")
    llm = FakeLLM({"SupportJudgement": lambda _u: {"items": [{"claim_id": "0", "supported": True}, {"claim_id": "[1]", "supported": False}]}})
    kept = await check_support(ctx, llm, [(a, "ctx a"), (b, "ctx b")])
    assert kept == [a]
    assert ctx.stats.claims_unsupported == 1
    assert b.support_score == 0.0


ROW_PAGE = ("List\n| Deputy Speakers of the National Assembly |  |  |\n|---|---|---|\n"
            "| Order | Deputy Speaker | Time Duration |\n"
            "| 12 | Hamid Nasir Chattha | 1990–1990 |\n| 13 | Mohammad Nawaz Khokhar | 1990–1993 |\n")


@pytest.mark.parametrize("quote", ["13 Mohammad Nawaz Khokhar 1990–1993", "| 13 | Mohammad Nawaz Khokhar | 1990–1993 |",
                                   "13|Mohammad Nawaz Khokhar|1990–1993", "13 |  Mohammad   Nawaz Khokhar"])
def test_a_quote_of_a_table_row_is_found_with_or_without_the_pipes(quote):
    """simpleqa-2904 (2026-12-15): the extracted row was "0 of 1 claims verified"."""
    hit = locate_quote(quote, ROW_PAGE, 90)
    assert hit is not None and hit[2] == 100.0
    assert ROW_PAGE[hit[0] : hit[1]].startswith("13 | Mohammad Nawaz Khokhar")


def test_a_verified_table_row_carries_its_sentence_and_prose_carries_none(ctx):
    doc = Document(url="https://en.wikipedia.org/wiki/DS", title="Deputy Speaker", text=ROW_PAGE)
    passage = Passage(id="P1", url=doc.url, title=doc.title, text=ROW_PAGE.strip(), start=0)
    extracted = [ExtractedClaim(claim="The 13th was Khokhar.", quote="13 Mohammad Nawaz Khokhar 1990–1993", passage_id="P1")]
    (claim, _), = check_quotes(ctx, extracted, [passage], {doc.url: doc}, "S1")
    assert claim.quote == "13 | Mohammad Nawaz Khokhar | 1990–1993"  # the page's own text, as shown to the reader
    assert claim.row_sentence == ("List; Deputy Speakers of the National Assembly. Order: 13; "
                                  "Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1990–1993.")
    # a second site stating the same fact keeps its own row sentence
    ctx.add_claim(claim)
    other = claim.model_copy(update={"url": "https://na.gov.pk/list", "row_sentence": "S/No: 13; Name: Haji M. Nawaz Khokhar."})
    ctx.add_claim(other)
    assert claim.also[0].row_sentence == "S/No: 13; Name: Haji M. Nawaz Khokhar."
    doc2, passages = _doc_and_passages()
    prose = [ExtractedClaim(claim="Done in 1889.", quote="was completed in March 1889", passage_id="P1")]
    assert check_quotes(ctx, prose, passages, {doc2.url: doc2}, "S1")[0][0].row_sentence == ""

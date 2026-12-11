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

"""Token savings: merged facts, skipped passages, sentence citations, light calls, search cache."""

import httpx
import pytest
import respx

from retriever.context import RunContext, same_fact
from retriever.evidence import numbered_sentences, sentence_spans
from retriever.models import AnswerDraft, Document, Passage, RunStats, SentenceClaim, VerifiedClaim
from retriever.pipeline import ResearchPipeline
from retriever.render import render_html, render_markdown
from retriever.search import web_search
from retriever.verify import claims_from_sentences
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_pipeline import PAGES, RESULTS, handlers, plan_handler


def vc(claim, url, quote="some quote words here"):
    domain = url.split("/")[2]
    return VerifiedClaim(claim=claim, quote=quote, url=url, domain=domain, title=domain)


# --- merging repeated facts ---------------------------------------------------


def test_same_fact_is_conservative():
    assert same_fact("Alpha Engine was released in March 2019.", "The Alpha Engine was released in March 2019.")
    assert not same_fact("NMC holds 150-220 Wh/kg.", "NMC holds 160-270 Wh/kg.")  # numbers differ
    assert not same_fact("The drug is approved in the EU.", "The drug is not approved in the EU.")
    assert not same_fact("Alpha is written in Rust.", "Beta is licensed permissively.")


def test_repeated_fact_from_another_site_becomes_an_extra_source(ctx):
    first = ctx.add_claim(vc("Alpha Engine was released in March 2019.", "https://a.org/x"))
    again = ctx.add_claim(vc("The Alpha Engine was released in March 2019.", "https://b.org/y"))
    same_site_again = ctx.add_claim(vc("Alpha Engine was released in March 2019", "https://b.org/y", "other words"))
    assert again is first and same_site_again is first
    assert list(ctx.claims) == ["C1"]
    assert [r.domain for r in first.also] == ["b.org"]
    assert first.domains == ["a.org", "b.org"]
    assert ctx.stats.claims_merged == 2  # both repeats were verified; neither is lost from the counts


def test_two_claims_from_one_quote_count_as_verified_not_lost(ctx):
    quote = "The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams."
    first = ctx.add_claim(vc("The Falcon's wingspan is 3.2 metres.", "file:///f.md", quote))
    second = ctx.add_claim(vc("The Falcon weighs 640 grams.", "file:///f.md", quote))
    assert second is first  # the quote, which holds both, is shown once
    assert ctx.stats.claims_merged == 1  # so the eval's verified ratio is 2 of 2, not 1 of 2


def test_merged_sources_render_without_the_single_source_mark(ctx):
    c = ctx.add_claim(vc("Alpha Engine was released in March 2019.", "https://a.org/x"))
    ctx.add_claim(vc("The Alpha Engine was released in March 2019.", "https://b.org/y"))
    d = AnswerDraft.model_validate({"title": "T", "tldr": {"text": "2019.", "claims": [c.id]}, "sections": []})
    md = render_markdown("q", d, ctx.claims, [], RunStats())
    assert "(1 source)" not in md
    assert "also: [b.org](https://b.org/y#:~:text=" in md
    assert "Evidence: 2 quotes from 2 sources" in md
    page = render_html("q", d, ctx.claims, [], RunStats())
    assert "1 source" not in page and "also: " in page


# --- follow-ups skip passages read for a similar question --------------------


def extract_once(user):
    if "SUB-QUESTION: What language" in user:
        return {"claims": [{"claim": "Alpha Engine is written mostly in Rust.",
                            "quote": "It is written mostly in Rust", "passage_id": "P1"}]}
    return {"claims": [{"claim": "Alpha Engine was released in March 2019.",
                        "quote": "first released in March 2019 by the Northwind group", "passage_id": "P1"}]}


def run_with_follow_up(settings, follow_up_question):
    reviews = iter([
        {"done": False, "missing": "more", "follow_ups": [
            {"id": "f", "question": follow_up_question, "search_queries": ["alpha engine release"]}]},
        {"done": True, "missing": "", "follow_ups": []},
    ])

    def plan(user):
        p = plan_handler(user)
        p["sub_questions"] = p["sub_questions"][:1]
        return p

    llm = FakeLLM(handlers(Plan=plan, Review=lambda u: next(reviews), ClaimExtraction=extract_once))
    return llm, ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES))


@pytest.mark.asyncio
async def test_rephrased_follow_up_does_not_pay_for_the_same_passages_again(settings):
    llm, pipeline = run_with_follow_up(settings, "When was the Alpha Engine first released?")
    report = await pipeline.run("When was Alpha released?")
    assert [name for name, _ in llm.calls].count("ClaimExtraction") == 1
    follow_up = report.findings[-1]
    assert follow_up.status == "no_evidence" and "similar question" in follow_up.note


@pytest.mark.asyncio
async def test_follow_up_with_a_different_question_rereads_the_passage(settings):
    llm, pipeline = run_with_follow_up(settings, "What language is the Alpha Engine written in?")
    report = await pipeline.run("When was Alpha released?")
    assert [name for name, _ in llm.calls].count("ClaimExtraction") == 2
    assert any("Rust" in c.claim for c in report.claims)


@pytest.mark.asyncio
async def test_reviewer_sees_which_queries_were_tried(settings):
    llm, pipeline = run_with_follow_up(settings, "What language is the Alpha Engine written in?")
    await pipeline.run("When was Alpha released?")
    review_prompt = next(user for name, user in llm.calls if name == "Review")
    assert "(searched: alpha engine release)" in review_prompt


@pytest.mark.asyncio
async def test_mechanical_steps_are_marked_light(settings):
    llm = FakeLLM(handlers())
    await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert set(llm.light) == {"ClaimExtraction", "QueryRewrite"}  # plan, review and writing keep reasoning


# --- citing sentence ids instead of copying quotes -----------------------------

TEXT = "Intro line here. The Alpha Engine was first released in March 2019. It is written mostly in Rust! Studios use it."


def passage():
    return Passage(id="P1", url="https://a.org/alpha", title="Alpha", text=TEXT, start=0)


def test_sentences_are_numbered_with_exact_spans():
    spans = sentence_spans(TEXT)
    assert [TEXT[a:b] for a, b in spans][1] == "The Alpha Engine was first released in March 2019."
    assert numbered_sentences(passage()).startswith("[P1.1] Intro line here. [P1.2] The Alpha Engine")


def test_quotes_are_built_from_cited_sentences(ctx):
    docs = {"https://a.org/alpha": Document(url="https://a.org/alpha", title="Alpha", text=TEXT)}
    items = [
        SentenceClaim(claim="Alpha was released in March 2019.", sentences=["P1.2"]),
        SentenceClaim(claim="Released 2019, written in Rust.", sentences=["[p1-2]", "P1.3"]),
        SentenceClaim(claim="Far apart sentences.", sentences=["P1.1", "P1.4"]),  # gap too large: first only
        SentenceClaim(claim="Made-up sentence id.", sentences=["P1.9"]),
        SentenceClaim(claim="Unknown passage.", sentences=["P7.1"]),
    ]
    results = claims_from_sentences(ctx, items, [passage()], docs, "S1")
    quotes = [c.quote for c, _ in results]
    assert quotes[0] == "The Alpha Engine was first released in March 2019."
    assert quotes[1] == "The Alpha Engine was first released in March 2019. It is written mostly in Rust!"
    assert len(results) == 2  # "Intro line here." alone is shorter than the minimum quote length
    assert ctx.stats.claims_quote_not_found == 3
    assert results[0][0].start == TEXT.index("The Alpha")


@pytest.mark.asyncio
async def test_pipeline_in_sentence_mode(settings):
    settings.extraction_citations = "sentence"

    def extract(user):
        assert "[P1.2]" in user
        return {"claims": [{"claim": "Alpha Engine was released in March 2019.", "sentences": ["P1.2"]}]}

    llm = FakeLLM(handlers(SentenceExtraction=extract))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert any("March 2019" in c.quote for c in report.claims)


# --- search cache ---------------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_queries_differing_only_in_case_or_punctuation_search_once(settings):
    settings.search_providers = ["tavily"]
    settings.tavily_api_key = "k"
    route = respx.post("https://api.tavily.com/search").mock(
        return_value=httpx.Response(200, json={"results": [{"title": "T", "url": "https://t.org/x", "content": "s"}]})
    )
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        await web_search(ctx, "Alpha engine release?")
        await web_search(ctx, "alpha  engine release")
    assert route.call_count == 1


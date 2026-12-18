"""Trust checks (retriever/trust.py and the parts of search, fetch, render and the pipeline that use
them), all offline: a fake knowledge base stands in for Wikidata, a fake HHEM for the model, and
respx for the search engines. The two failures these guard against are real (2026-12-13 no-answer
run): "zorbium" was answered with zirconium's boiling point as if it were what was asked, and the
"first person to walk on Mars" was named from one page that used the phrase figuratively."""

import re

import httpx
import pytest
import respx

from retriever.context import RunContext
from retriever.fetch import fetch_document, page_genre
from retriever.models import AnswerDraft, Document, Plan, SearchHit, SourceRef, VerifiedClaim
from retriever.pipeline import ResearchPipeline
from retriever.render import render_html, render_markdown
from retriever.search import is_skipped, is_unreliable, merge_results, record_correction, web_search
from retriever.trust import (
    AssumptionCheck,
    Entity,
    SubjectCheck,
    Wikidata,
    answer_sites,
    assumption_notice,
    check_assumption,
    check_subject,
    cite_other_sites,
    corrected_subject,
    exact_matches,
    independent_sites,
    same_name,
    single_source_prefix,
    site_of,
    subject_in_question,
    subject_notice,
)
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_grounding import FakeHHEM


class FakeKB:
    """Wikidata stand-in: exact names it knows, and the entity behind some pages."""

    def __init__(self, known=(), pages=None, down=False):
        self.known = {same_name_key(n): Entity(id=f"Q{i}", label=n) for i, n in enumerate(known, 1)}
        self.pages = pages or {}
        self.down = down
        self.looked_up: list[str] = []

    async def find(self, ctx, name):
        self.looked_up.append(name)
        if self.down:
            return None
        hit = self.known.get(same_name_key(name))
        return [hit] if hit else []

    async def page_entity(self, ctx, url):
        return self.pages.get(url)


def same_name_key(name):
    return name.casefold().strip()


@pytest.fixture
def hhem(monkeypatch):
    holder = {}

    def use(model):
        holder["model"] = model
        monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: holder["model"])
        return model

    return use


def claim(cid, url, quote, also=()):
    return VerifiedClaim(id=cid, claim=quote, quote=quote, url=url, domain=url.split("/")[2],
                         also=[SourceRef(url=u, quote=q, domain=u.split("/")[2]) for u, q in also])


# --- unreliable sites and pages -----------------------------------------------------------------


def test_unreliable_sites_match_the_site_its_subdomains_and_listed_paths(settings):
    bad = [
        "https://harrypotter.fandom.com/wiki/Ninth_book",
        "https://www.theonion.com/some-story",
        "https://TheOnion.com/x",
        "https://www.reddit.com/r/WritingPrompts/comments/1",
        "https://old.reddit.com/r/althistory/x",
        "http://archiveofourown.org/works/1",
    ]
    good = [
        "https://notfandom.com/wiki/x",          # not a subdomain of fandom.com
        "https://fandom.com.example.org/x",
        "https://www.reddit.com/r/space/comments/1",
        "https://www.reddit.com/r/writingpromptsandmore/x",  # a path prefix is a whole segment
        "https://en.wikipedia.org/wiki/Mars",
        "file:///home/me/notes/theonion.com.md",  # the user's own files are never filtered here
    ]
    assert [u for u in bad if not is_unreliable(u, settings)] == []
    assert [u for u in good if is_unreliable(u, settings)] == []
    assert is_skipped("https://babylonbee.com/news/x", settings)


def test_the_unreliable_list_is_configurable(settings):
    settings.unreliable_sources = ["example.org/fiction"]
    assert is_unreliable("https://www.example.org/fiction/story", settings)
    assert not is_unreliable("https://example.org/news/story", settings)
    assert not is_unreliable("https://www.theonion.com/x", settings)  # replaced, not added to


def test_search_results_from_unreliable_sites_are_dropped(settings):
    hits = [[SearchHit(url="https://www.theonion.com/mars", title="t"), SearchHit(url="https://nasa.gov/mars", title="n")],
            [SearchHit(url="https://mars.fandom.com/wiki/First", title="f")]]
    assert [h.url for h in merge_results(hits, settings, limit=10)] == ["https://nasa.gov/mars"]


def test_pages_that_mark_themselves_as_satire_or_fiction():
    satire = '<script type="application/ld+json">{"@type": "SatiricalArticle", "headline": "x"}</script>'
    graph = ('<script type="application/ld+json">{"@graph": [{"@type": "WebSite"},'
             ' {"@type": ["Article"], "genre": ["Humor", "Satire"]}]}</script>')
    story = '<script type="application/ld+json">[{"@type": "CreativeWork", "genre": "fan fiction"}]</script>'
    news = '<script type="application/ld+json">{"@type": "NewsArticle", "genre": "Science"}</script>'
    broken = '<script type="application/ld+json">{not json</script><p>satire</p>'
    assert page_genre(satire) == "SatiricalArticle"
    assert page_genre(graph) == "Satire"
    assert page_genre(story) == "fan fiction"
    assert page_genre(news) == page_genre(broken) == page_genre("<p>A satire of the news</p>") == ""


@pytest.mark.asyncio
@respx.mock
async def test_a_satire_page_is_not_read(settings):
    settings.min_document_chars = 10
    html = ('<html><head><script type="application/ld+json">{"@type": "SatiricalArticle"}</script></head>'
            "<body><p>Man becomes first to walk on Mars, says local newspaper nobody reads.</p></body></html>")
    respx.get("https://satire.example/mars").mock(return_value=httpx.Response(200, html=html, headers={"content-type": "text/html"}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        assert await fetch_document(ctx, "https://satire.example/mars") is None
    assert ctx.stats.pages_unreliable == 1


# --- spelling corrections from the search engines -----------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_searxng_and_brave_corrections_are_recorded(settings):
    settings.search_providers, settings.searxng_url = ["searxng"], "http://sx.local"
    respx.get("http://sx.local/search").mock(return_value=httpx.Response(200, json={
        "results": [{"title": "Zr", "url": "https://en.wikipedia.org/wiki/Zirconium", "content": ""}],
        "corrections": ["boiling point of zirconium"], "unresponsive_engines": []}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        await web_search(ctx, "boiling point of zorbium")
    assert ctx.extras["search_corrections"] == {"boiling point of zorbium": "boiling point of zirconium"}

    settings.search_providers, settings.brave_api_key = ["brave"], "bk"
    respx.get("https://api.search.brave.com/res/v1/web/search").mock(return_value=httpx.Response(200, json={
        "query": {"original": "zorbium melting", "altered": "zirconium melting"}, "web": {"results": []}}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        await web_search(ctx, "zorbium melting")
    assert ctx.extras["search_corrections"] == {"zorbium melting": "zirconium melting"}


def test_a_correction_that_changes_only_case_or_spacing_is_not_one(ctx):
    record_correction(ctx, "Eiffel  Tower height", "eiffel tower height")
    assert "search_corrections" not in ctx.extras


def test_the_corrected_word_is_found_by_its_position():
    assert corrected_subject("zorbium", {"boiling point of zorbium": "boiling point of zirconium"}) == "zirconium"
    assert corrected_subject("Zorbium", {"zorbium boiling point?": "Zirconium boiling point"}) == "Zirconium"
    assert corrected_subject("the eifel tower", {"the eifel tower height": "the eiffel tower height"}) == "eiffel"
    # a correction elsewhere in the query says nothing about the subject
    assert corrected_subject("zorbium", {"zorbium boiling pont": "zorbium boiling point"}) == ""
    assert corrected_subject("zorbium", {"melting point of tin": "melting point of tin"}) == ""
    assert corrected_subject("zorbium", {}) == ""


# --- Wikidata ------------------------------------------------------------------------------------


def test_only_exact_names_or_aliases_count_as_found():
    results = [
        {"id": "Q1", "label": "Zorba the Greek", "match": {"type": "label", "text": "Zorba the Greek"}},
        {"id": "Q2", "label": "Zirconium", "match": {"type": "alias", "text": "Zr"}},
        {"id": "Q3", "label": "Eiffel Tower", "match": {"type": "label", "text": "Eiffel Tower"}},
    ]
    assert exact_matches("zorb", results) == []
    assert [e.id for e in exact_matches("zr", results)] == ["Q2"]
    assert [e.label for e in exact_matches("the eiffel tower", results)] == ["Eiffel Tower"]
    assert same_name("The Eiffel Tower.", "eiffel  tower") and not same_name("Eiffel", "Eiffel Tower")


@pytest.mark.asyncio
@respx.mock
async def test_wikidata_lookups_and_failures(settings):
    route = respx.get("https://www.wikidata.org/w/api.php").mock(return_value=httpx.Response(200, json={"search": [
        {"id": "Q11011", "label": "zorbing", "match": {"type": "label", "text": "zorbing"}}]}))
    respx.get("https://en.wikipedia.org/w/api.php").mock(return_value=httpx.Response(200, json={
        "query": {"pages": {"34234": {"title": "Zirconium", "pageprops": {"wikibase_item": "Q1038"}}}}}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        kb = Wikidata()
        assert await kb.find(ctx, "zorbium") == []  # a prefix match is not the thing asked
        assert route.calls[0].request.url.params["search"] == "zorbium"
        assert await kb.page_entity(ctx, "https://en.wikipedia.org/wiki/Zirconium") == Entity("Q1038", "Zirconium")
        assert await kb.page_entity(ctx, "https://www.rsc.org/periodic-table/element/40/zirconium") is None
        assert route.calls[0].request.headers["User-Agent"].startswith("retriever-bot/")  # not a browser's
        assert await kb.find(ctx, "Zorbium") == [] and route.call_count == 1  # asked once per name
        route.mock(return_value=httpx.Response(503))
        assert await kb.find(ctx, "unobtainium") is None  # could not look: not the same as not found


@pytest.mark.asyncio
@respx.mock
async def test_wikidata_waits_once_when_asked_to(settings, monkeypatch):
    waits = []

    async def no_wait(seconds):
        waits.append(seconds)

    monkeypatch.setattr("retriever.trust.asyncio.sleep", no_wait)
    found = httpx.Response(200, json={"search": [{"id": "Q1038", "label": "zirconium", "match": {"text": "zirconium"}}]})
    route = respx.get("https://www.wikidata.org/w/api.php").mock(
        side_effect=[httpx.Response(429, headers={"retry-after": "3"}), found])
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        assert await Wikidata().find(ctx, "zirconium") == [Entity("Q1038", "zirconium")]
        assert waits == [3] and route.call_count == 2
        route.side_effect = [httpx.Response(429, headers={"retry-after": "3"})] * 2
        assert await Wikidata().find(ctx, "zirconium") is None and route.call_count == 4  # one wait only
        route.side_effect = [httpx.Response(429, headers={"retry-after": "600"})]
        assert await Wikidata().find(ctx, "zirconium") is None and waits == [3, 3]  # too long to wait


@pytest.mark.asyncio
@respx.mock
async def test_wikipedia_search_does_not_wait_for_a_pause(settings, monkeypatch):
    """A search goes on without Wikipedia while it asks for a pause, and asks again next time (many
    calls during a pause are answered); a Wikidata lookup still waits once (above)."""
    from retriever import trust
    from retriever.search import _wikipedia

    waits = []

    async def no_wait(seconds):
        waits.append(seconds)

    monkeypatch.setattr("retriever.trust.asyncio.sleep", no_wait)
    route = respx.get("https://en.wikipedia.org/w/api.php").mock(side_effect=[
        httpx.Response(429, headers={"retry-after": "20"}),
        httpx.Response(200, json={"query": {"search": [{"title": "Eiffel Tower"}]}}),
    ])
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        with pytest.raises(trust.WikimediaPaused):
            await _wikipedia(ctx, "Eiffel Tower height", 5)
        assert waits == [] and route.call_count == 1
        assert [h.title for h in await _wikipedia(ctx, "Eiffel Tower height", 5)] == ["Eiffel Tower"]
        route.side_effect = [httpx.Response(429, headers={"retry-after": "3"}),
                             httpx.Response(200, json={"query": {"search": [{"title": "Eiffel Tower"}]}})]
        ctx.settings = settings.model_copy(update={"wikipedia_search_wait": 5})  # set to wait: waits once
        assert [h.title for h in await _wikipedia(ctx, "Eiffel Tower height", 5)] == ["Eiffel Tower"]
        assert waits == [3]


# --- the subject check ---------------------------------------------------------------------------


def plan_for(asked="", researched="", assumption=""):
    return Plan(understanding="", language="English", clarification_question="",
                asked_subject=asked, researched_subject=researched, assumption=assumption)


@pytest.mark.asyncio
async def test_subject_found_not_found_and_assumed(settings):
    kb = FakeKB(known=["Eiffel Tower", "zirconium"])
    ctx = RunContext(settings=settings, question="How tall is the Eiffel Tower?")
    assert (await check_subject(ctx, kb, plan_for("Eiffel Tower"))).status == "found"

    ctx = RunContext(settings=settings, question="What is the boiling point of zorbium?")
    check = await check_subject(ctx, kb, plan_for("zorbium", "zirconium"))
    assert (check.exists, check.assumed, check.status) == (False, "zirconium", "not found; assumed zirconium")

    # the planner's other name counts only if it is itself in Wikidata
    check = await check_subject(ctx, kb, plan_for("zorbium", "zorbonium"))
    assert (check.exists, check.assumed) == (False, "")

    # the search engine's correction is used first
    ctx.extras["search_corrections"] = {"zorbium boiling point": "zirconium boiling point"}
    check = await check_subject(ctx, kb, plan_for("zorbium"))
    assert check.assumed == "zirconium"


@pytest.mark.asyncio
async def test_subject_check_is_skipped_when_it_cannot_be_trusted(settings):
    ctx = RunContext(settings=settings, question="What is the boiling point of zorbium?")
    kb = FakeKB(known=["zirconium"])
    assert await check_subject(ctx, kb, plan_for("")) is None
    # a subject the planner did not copy from the question is not used (it may have "fixed" it)
    assert await check_subject(ctx, kb, plan_for("zirconium")) is None
    assert kb.looked_up == []
    assert not subject_in_question("tower", "What is the boiling point of zorbium?")
    down = await check_subject(ctx, FakeKB(down=True), plan_for("zorbium"))
    assert (down.exists, down.status) == (None, "not checked (lookup failed)")
    assert subject_notice(down, answered=True) == ""  # an outage is not evidence of anything


def test_subject_notices_are_fixed_sentences():
    assumed = SubjectCheck("zorbium", False, assumed="zirconium")
    assert subject_notice(assumed, answered=True) == (
        "No verified information about “zorbium” was found. Assumption: you may have meant zirconium.")
    assert subject_notice(assumed, answered=False) == "No verified information about “zorbium” was found."
    assert subject_notice(SubjectCheck("zorbium", False), answered=False) == "No verified information about “zorbium” was found."
    assert "could not be confirmed" in subject_notice(SubjectCheck("zorbium", False), answered=True)
    assert subject_notice(SubjectCheck("zorbium", False, "zirconium", confirmed_by_user=True), answered=True) == ""
    assert subject_notice(SubjectCheck("Eiffel Tower", True), answered=True) == ""
    assert subject_notice(None, answered=True) == ""


# --- independent sources -------------------------------------------------------------------------


def test_sites_count_once_across_subdomains_and_country_suffixes():
    assert site_of("en.wikipedia.org") == site_of("de.wikipedia.org") == "wikipedia.org"
    assert site_of("news.bbc.co.uk") == "bbc.co.uk"
    assert site_of("www.nasa.gov") == "nasa.gov"
    assert site_of("science.nasa.gov") == "nasa.gov"


def test_copied_text_on_two_sites_is_one_source():
    text = "Neil Armstrong became the first person to walk on the Moon on 20 July 1969."
    items = [
        ("https://en.wikipedia.org/wiki/Apollo_11", text),
        ("https://de.wikipedia.org/wiki/Apollo_11", "Armstrong betrat als erster Mensch den Mond."),
        ("https://mirror.example/apollo", text.replace("20 July", "July 20,")),  # a lightly edited copy
        ("https://www.nasa.gov/apollo11", "On July 20, 1969, Armstrong stepped onto the lunar surface."),
    ]
    assert independent_sites(items) == ["wikipedia.org", "nasa.gov"]


def test_answer_sites_and_the_single_source_note(ctx):
    ctx.claims = {
        "C1": claim("C1", "https://www.americaspace.com/vishniac", "the first human to walk on Mars"),
        "C2": claim("C2", "https://en.wikipedia.org/wiki/Zirconium", "boiling point 4409 °C",
                    also=[("https://www.rsc.org/zr", "Boiling point 4409°C")]),
        "C3": claim("C3", "file:///home/me/budget.md", "The 2026 budget is 4 million."),
    }
    assert answer_sites(ctx, ["C1"]) == ["americaspace.com"]
    assert single_source_prefix(answer_sites(ctx, ["C1"])) == "Only one source says this (americaspace.com): "
    assert single_source_prefix(answer_sites(ctx, ["C2"])) == ""  # two sites
    assert answer_sites(ctx, ["C3"]) is None and single_source_prefix(None) == ""  # the user's own file


KHOKHAR = "Mohammad Nawaz Khokhar was the 13th Deputy Speaker of the National Assembly of Pakistan."
ROW = "| 13 | Mohammad Nawaz Khokhar | 1988 |"


def deputy_speakers(ctx, settings, monkeypatch, score):
    """simpleqa-2904's shape: the direct answer cites na.gov.pk; the reference.org table row that
    names the same answer is cited by a key point; a second Wikipedia page by another."""
    settings.answer_check, settings.hhem_model = "hhem", "fake"
    hhem = FakeHHEM(score=score)
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: hhem)
    ctx.question = "Who was the 13th Deputy Speaker of the National Assembly of Pakistan?"
    ctx.claims = {
        "C1": claim("C1", "https://na.gov.pk/en/deputy-speakers", "Mohammad Nawaz Khokhar, Deputy Speaker 1988"),
        "C2": claim("C2", "https://www.reference.org/facts/deputy_speakers", ROW),
        "C3": claim("C3", "https://na.gov.pk/en/print-list", "Khokhar served from 1988"),  # the same site
    }
    ctx.claims["C2"].row_sentence = "Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Took office: 1988"
    draft = AnswerDraft.model_validate({
        "title": "Answer", "tldr": {"text": KHOKHAR, "claims": ["C1"]},
        "key_points": [{"term": "List", "text": "He is 13th in the list.", "claims": ["C2"]},
                       {"term": "Term", "text": "He served from 1988.", "claims": ["C3"]}],
    })
    return draft, hhem


@pytest.mark.asyncio
async def test_a_quote_from_another_site_cited_elsewhere_joins_the_direct_answer(ctx, settings, monkeypatch):
    draft, hhem = deputy_speakers(ctx, settings, monkeypatch, score=0.8)
    assert await cite_other_sites(ctx, draft) == ["C2"]
    assert draft.tldr.claims == ["C1", "C2"]
    assert single_source_prefix(answer_sites(ctx, draft.tldr.claims)) == ""  # two sites: no note
    # only the other site's quote is scored, alone, read as its row sentence, with the question
    row = "Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Took office: 1988"
    assert hhem.pairs == [(f"Question: {ctx.question}\n\n(www.reference.org) {row}", KHOKHAR)]


@pytest.mark.asyncio
async def test_a_quote_from_another_site_that_hhem_does_not_support_changes_nothing(ctx, settings, monkeypatch):
    draft, hhem = deputy_speakers(ctx, settings, monkeypatch, score=0.2)
    assert await cite_other_sites(ctx, draft) == []
    assert draft.tldr.claims == ["C1"] and len(hhem.pairs) == 1
    assert single_source_prefix(answer_sites(ctx, draft.tldr.claims)) == "Only one source says this (na.gov.pk): "


@pytest.mark.asyncio
async def test_a_direct_answer_shown_as_the_agents_claim_is_sourced_once_another_site_supports_it(
        ctx, settings, monkeypatch):
    draft, _ = deputy_speakers(ctx, settings, monkeypatch, score=0.8)
    draft.tldr.support, draft.tldr.support_score = "agent_claim", 0.3
    ctx.stats.statements_agent_claim = 1
    await cite_other_sites(ctx, draft)
    assert (draft.tldr.support, draft.tldr.support_score, ctx.stats.statements_agent_claim) == ("source", 0.8, 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["two sites already", "answer check off", "no HHEM", "calculation", "one site only"])
async def test_other_sites_are_not_scored_when_there_is_nothing_to_decide(ctx, settings, monkeypatch, case):
    draft, hhem = deputy_speakers(ctx, settings, monkeypatch, score=0.8)
    if case == "two sites already":
        draft.tldr.claims = ["C1", "C2"]
    elif case == "answer check off":
        settings.answer_check = "off"
    elif case == "no HHEM":
        monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: None)
    elif case == "calculation":
        draft.tldr.calc = "1988 - 1900"
    else:
        draft.key_points = draft.key_points[1:]  # only na.gov.pk's other quote is cited
    before = list(draft.tldr.claims)
    assert await cite_other_sites(ctx, draft) == [] and draft.tldr.claims == before and hhem.pairs == []


# --- the assumption check ------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_an_assumption_needs_two_independent_supporting_sites(settings, hhem):
    ctx = RunContext(settings=settings, question="Who was the first person to walk on Mars?")
    mars = [claim("C1", "https://www.americaspace.com/vishniac", "Wolf V. Vishniac, the first human to “walk on Mars”")]
    model = hhem(FakeHHEM(score=0.94))  # HHEM scored the real Mars quote 0.94: it cannot catch this alone
    check = await check_assumption(ctx, "A human has walked on Mars.", mars)
    assert (check.sites, check.confirmed, check.status) == (["americaspace.com"], False, "not confirmed by 1 of 2 sources")
    assert model.pairs == [(mars[0].quote, "A human has walked on Mars.")]
    assert assumption_notice(check) == (
        "Only 1 source (americaspace.com) says what the question assumes: “A human has walked on Mars.” "
        "At least 2 independent sources are needed, so it is not answered.")

    moon = [claim("C1", "https://en.wikipedia.org/wiki/Apollo_11", "Armstrong was the first person to walk on the Moon.",
                  also=[("https://www.nasa.gov/a11", "On July 20, 1969, Armstrong stepped onto the lunar surface.")])]
    check = await check_assumption(ctx, "A human has walked on the Moon.", moon)
    assert check.confirmed and check.sites == ["wikipedia.org", "nasa.gov"] and assumption_notice(check) == ""

    hhem(FakeHHEM(score=0.1))  # the quotes found do not support it
    check = await check_assumption(ctx, "A human has walked on Mars.", mars + moon)
    assert check.sites == [] and not check.confirmed
    assert assumption_notice(check) == "No source found confirms what the question assumes: “A human has walked on Mars.” So it is not answered."

    check = await check_assumption(ctx, "A human has walked on Mars.", [])  # nothing found at all
    assert not check.confirmed and "No source found" in assumption_notice(check)


@pytest.mark.asyncio
async def test_without_hhem_the_assumption_is_not_judged_and_the_reader_is_told(settings, hhem):
    hhem(None)
    ctx = RunContext(settings=settings, question="q")
    check = await check_assumption(ctx, "A human has walked on Mars.", [claim("C1", "https://a.org/x", "quote")])
    assert (check.checked, check.confirmed) == (False, True)
    assert assumption_notice(check) == "The question assumes “A human has walked on Mars.”; this could not be checked."
    assert assumption_notice(None) == "" and assumption_notice(AssumptionCheck("x", 2, ["a.org", "b.org"])) == ""


# --- rendering -----------------------------------------------------------------------------------


def test_notices_are_shown_above_the_answer_and_replace_the_generic_no_answer(ctx):
    from retriever.models import AnswerDraft, Cited, RunStats

    ctx.claims = {"C1": claim("C1", "https://en.wikipedia.org/wiki/Zirconium", "boiling point 4409 °C")}
    draft = AnswerDraft(title="Boiling point", tldr=Cited(text="4409 °C.", claims=["C1"]))
    note = "No verified information about “zorbium” was found. Assumption: you may have meant zirconium."
    md = render_markdown("zorbium?", draft, ctx.claims, [], RunStats(), notices=[note])
    assert f"> **Note:** {note}" in md and md.index("Note:") < md.index("4409")
    html = render_html("zorbium?", draft, ctx.claims, [], RunStats(), notices=[note])
    assert "<p class=notice><strong>Note:</strong> No verified information about “zorbium”" in html

    refusal = "No source found confirms what the question assumes: “A human has walked on Mars.” So it is not answered."
    md = render_markdown("Mars?", None, {}, [], RunStats(), notices=[refusal])
    assert f"> **{refusal}**" in md and "No verified answer." not in md
    assert "No verified answer." in render_markdown("Mars?", None, {}, [], RunStats())
    assert refusal in render_html("Mars?", None, {}, [], RunStats(), notices=[refusal])


def test_the_cli_asks_only_someone_at_a_terminal(monkeypatch):
    from retriever import cli

    made = []

    class Pipeline:
        def __init__(self, settings, **kwargs):
            made.append(kwargs["ask_user"])
            self.on_event = None

    async def run_once(pipeline, question, args):
        return None

    monkeypatch.setattr(cli, "ResearchPipeline", Pipeline)
    monkeypatch.setattr(cli, "_run_once", run_once)
    for tty in (True, False):
        monkeypatch.setattr(cli.sys.stdin, "isatty", lambda tty=tty: tty)
        cli._ask(["boiling", "point", "of", "zorbium?"])
    cli._ask(["--json", "zorbium?"])
    assert made == [cli._ask_user, None, None]


# --- whole runs, offline -------------------------------------------------------------------------

ZR = "https://en.wikipedia.org/wiki/Zirconium"
ZR_TEXT = ("Zirconium.\nZirconium is a chemical element with the symbol Zr and atomic number 40.\n"
           "Zirconium has a melting point of 1855 °C and a boiling point of 4409 °C.\nIt is used in nuclear reactors.")
MARS = "https://www.americaspace.com/2014/vishniac"
MARS_TEXT = ("Wolf V. Vishniac, The First Human to Walk on Mars.\nWolf Vishniac was a microbiologist on the Viking team who "
             "died in Antarctica in 1973.\nIn a sense, Wolf V. Vishniac was the first human to walk on Mars through his "
             "instruments.\nHis Wolf Trap was designed to detect microbes.")
MOON_A = "https://en.wikipedia.org/wiki/Apollo_11"
MOON_A_TEXT = ("Apollo 11.\nNeil Armstrong became the first person to step onto the lunar surface on 20 July 1969.\n"
               "Buzz Aldrin joined him 19 minutes later.")
MOON_B = "https://www.nasa.gov/apollo-11"
MOON_B_TEXT = ("Apollo 11 mission overview.\nOn July 20, 1969, astronaut Neil Armstrong walked on the Moon, the first "
               "human ever to do so.\nThe crew returned to Earth on July 24.")
PAGES = {u: Document(url=u, title=u.rsplit("/", 1)[-1], text=t)
         for u, t in [(ZR, ZR_TEXT), (MARS, MARS_TEXT), (MOON_A, MOON_A_TEXT), (MOON_B, MOON_B_TEXT)]}


def extract(user):
    """Quotes are copied from the page shown, as the real model is asked to."""
    if "PASSAGE" not in user and "P1" not in user:
        return {"claims": []}
    out = []
    for doc in PAGES.values():
        for line in doc.text.splitlines()[1:]:
            if line[:40] in user:
                out.append({"claim": line, "quote": line, "passage_id": "P1"})
    return {"claims": out}


def writer(tldr):
    def handler(user):
        ids = re.findall(r"^(C\d+) \[", user, flags=re.MULTILINE)
        return {"title": "Answer", "tldr": {"text": tldr, "claims": ids[:1]},
                "sections": ["key_points"], "key_points": [{"term": "Source", "text": tldr, "claims": ids[:1]}]}
    return handler


def handlers(plan, tldr):
    return {
        "Plan": plan,
        "ClaimExtraction": extract,
        "Review": lambda u: {"done": True, "missing": "", "follow_ups": []},
        "AnswerDraft": writer(tldr),
    }


def zorbium_plan(researched="zirconium", subject="zorbium"):
    def plan(user):
        return {"understanding": "The boiling point of the element", "language": "English", "clarification_question": "",
                "asked_subject": subject, "researched_subject": researched,
                "sub_questions": [{"id": "a", "question": f"What is the boiling point of {researched or subject}?",
                                   "search_queries": ["zirconium boiling point"]}]}
    return plan


ZR_RESULTS = {"zirconium boiling point": [SearchHit(url=ZR, title="Zirconium")]}


@pytest.mark.asyncio
async def test_zorbium_answered_as_zirconium_says_so_at_the_top(settings):
    llm = FakeLLM(handlers(zorbium_plan(), "Zirconium boils at 4409 °C."))
    kb = FakeKB(known=["zirconium"])
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(ZR_RESULTS, PAGES), knowledge=kb).run(
        "What is the boiling point of zorbium?")
    note = "No verified information about “zorbium” was found. Assumption: you may have meant zirconium."
    assert report.notices == [note]
    assert report.markdown.index(f"> **Note:** {note}") < report.markdown.index("4409")
    assert report.stats.subject_check == "not found; assumed zirconium"
    assert kb.looked_up == ["zorbium", "zirconium"]
    # one site behind the direct answer: said in front of it
    assert report.draft.tldr.text == "Only one source says this (wikipedia.org): Zirconium boils at 4409 °C."
    assert report.stats.answer_sites == 1


@pytest.mark.asyncio
async def test_the_assumed_subject_can_come_from_the_wikipedia_page_behind_the_answer(settings):
    # the planner said nothing about a different name, and no search engine corrected it
    llm = FakeLLM(handlers(zorbium_plan(researched=""), "It boils at 4409 °C."))
    kb = FakeKB(pages={ZR: Entity("Q1038", "Zirconium")})
    tools = FakeTools({}, PAGES, default=[SearchHit(url=ZR, title="Zirconium")])
    report = await ResearchPipeline(settings, llm=llm, tools=tools, knowledge=kb).run("What is the boiling point of zorbium?")
    assert report.notices == ["No verified information about “zorbium” was found. Assumption: you may have meant Zirconium."]


@pytest.mark.asyncio
async def test_with_nothing_found_only_the_first_sentence_is_shown(settings):
    llm = FakeLLM(handlers(zorbium_plan(researched=""), "unused"))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools({}, PAGES), knowledge=FakeKB()).run(
        "What is the boiling point of zorbium?")
    assert report.draft is None
    assert report.notices == ["No verified information about “zorbium” was found."]
    assert "> **No verified information about “zorbium” was found.**" in report.markdown
    assert "No verified answer." not in report.markdown


@pytest.mark.asyncio
async def test_a_known_subject_gets_no_notice(settings):
    llm = FakeLLM(handlers(zorbium_plan(researched="", subject="zirconium"), "Zirconium boils at 4409 °C."))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(ZR_RESULTS, PAGES), knowledge=FakeKB(known=["zirconium"])).run(
        "What is the boiling point of zirconium?")
    assert report.notices == [] and report.stats.subject_check == "found" and "Note:" not in report.markdown


@pytest.mark.asyncio
async def test_interactive_runs_ask_did_you_mean_and_use_the_answer(settings):
    asked, plans = [], []

    def plan(user):
        plans.append(user)
        return zorbium_plan()(user)

    async def ask(question):
        asked.append(question)
        return "yes, zirconium"

    llm = FakeLLM(handlers(plan, "Zirconium boils at 4409 °C."))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(ZR_RESULTS, PAGES), knowledge=FakeKB(known=["zirconium"]),
                                    ask_user=ask).run("What is the boiling point of zorbium?")
    assert asked == ["No verified information about “zorbium” was found. Did you mean zirconium?"]
    assert len(plans) == 2 and "The user answered: yes, zirconium" in plans[1]
    assert report.notices == [] and report.stats.subject_check == "not found; the user clarified"

    async def skip(question):
        return "  "

    report = await ResearchPipeline(settings, llm=FakeLLM(handlers(zorbium_plan(), "Zirconium boils at 4409 °C.")),
                                    tools=FakeTools(ZR_RESULTS, PAGES), knowledge=FakeKB(known=["zirconium"]),
                                    ask_user=skip).run("What is the boiling point of zorbium?")
    assert report.notices[0].startswith("No verified information about “zorbium” was found. Assumption")


@pytest.mark.asyncio
async def test_subject_check_off_or_folder_runs_do_not_look_up(settings):
    settings.subject_check = "off"
    kb = FakeKB(known=["zirconium"])
    report = await ResearchPipeline(settings, llm=FakeLLM(handlers(zorbium_plan(), "Zirconium boils at 4409 °C.")),
                                    tools=FakeTools(ZR_RESULTS, PAGES), knowledge=kb).run("What is the boiling point of zorbium?")
    assert kb.looked_up == [] and report.notices == [] and report.stats.subject_check == ""

    settings.subject_check = "wikidata"
    pipeline = ResearchPipeline(settings, llm=FakeLLM({}), knowledge=kb)
    ctx = RunContext(settings=settings, question="What is our zorbium budget?")
    assert await pipeline._check_subject(ctx, plan_for("zorbium"), local=FakeTools({}, {})) is None
    assert kb.looked_up == []


def assumption_plan(assumption, queries, sub_q, sub_queries):
    def plan(user):
        return {"understanding": "", "language": "English", "clarification_question": "",
                "assumption": assumption, "assumption_queries": queries,
                "sub_questions": [{"id": "a", "question": sub_q, "search_queries": sub_queries}]}
    return plan


MARS_RESULTS = {
    "first human walk on mars": [SearchHit(url=MARS, title="Vishniac")],
    "first person to walk on mars": [SearchHit(url=MARS, title="Vishniac")],
}


@pytest.mark.asyncio
async def test_mars_one_page_is_not_enough_even_after_the_question_is_researched(settings, hhem):
    model = hhem(FakeHHEM(score=0.94))
    plan = assumption_plan("A human has walked on Mars.", ["first human walk on mars"],
                           "Who was the first person to walk on Mars?", ["first person to walk on mars"])
    llm = FakeLLM(handlers(plan, "Wolf V. Vishniac."))
    tools = FakeTools(MARS_RESULTS, PAGES)
    report = await ResearchPipeline(settings, llm=llm, tools=tools, knowledge=FakeKB()).run("Who was the first person to walk on Mars?")
    assert report.draft is None
    assert report.notices == [(
        "Only 1 source (americaspace.com) says what the question assumes: “A human has walked on Mars.” "
        "At least 2 independent sources are needed, so it is not answered.")]
    assert report.notices[0] in report.markdown and "Wolf V. Vishniac." not in report.markdown
    assert report.stats.assumption_check == "not confirmed by 1 of 2 sources"
    # the question is researched too, and its pages are judged again: still one site, so no answer
    assert tools.searched[:2] == ["Who was the first person to walk on Mars?", "first human walk on mars"]
    assert "first person to walk on mars" in tools.searched
    assert "AnswerDraft" not in [name for name, _ in llm.calls]  # researched, but nothing is written
    assert model.pairs and all(h == "A human has walked on Mars." for _, h in model.pairs)
    assert [i.id for i in report.checklist][:2] == ["A1", "S1"]


@pytest.mark.asyncio
async def test_a_true_assumption_with_two_sites_is_answered_normally(settings, hhem):
    hhem(FakeHHEM(score=0.9))
    plan = assumption_plan("A human has walked on the Moon.", ["first human on the moon"],
                           "Who was the first person to walk on the Moon?", ["first person on the moon"])
    results = {"first human on the moon": [SearchHit(url=MOON_A, title="A"), SearchHit(url=MOON_B, title="B")],
               "first person on the moon": [SearchHit(url=MOON_A, title="A")]}
    llm = FakeLLM(handlers(plan, "Neil Armstrong, on 20 July 1969."))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(results, PAGES), knowledge=FakeKB()).run(
        "Who was the first person to walk on the Moon?")
    assert report.draft is not None and report.notices == []
    assert report.stats.assumption_check == "confirmed by 2 of 2 sources"
    assert "Neil Armstrong" in report.draft.tldr.text


@pytest.mark.asyncio
async def test_an_assumption_the_questions_own_pages_confirm_is_answered(settings, hhem):
    """simpleqa-2904 (2026-12-15): the assumption's own search found nothing, and the question was
    never researched; the Deputy Speakers table that answers it would have confirmed it too."""
    hhem(FakeHHEM(score=0.9))
    plan = assumption_plan("A human has walked on the Moon.", ["moon walk assumption query"],
                           "Who was the first person to walk on the Moon?", ["first person on the moon"])
    results = {"first person on the moon": [SearchHit(url=MOON_A, title="A"), SearchHit(url=MOON_B, title="B")]}
    llm = FakeLLM(handlers(plan, "Neil Armstrong, on 20 July 1969."))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(results, PAGES), knowledge=FakeKB()).run(
        "Who was the first person to walk on the Moon?")
    assert report.stats.assumption_check == "confirmed by 2 of 2 sources"
    assert report.draft is not None and report.notices == [] and "Neil Armstrong" in report.draft.tldr.text


@pytest.mark.asyncio
async def test_assumption_check_off_skips_the_step(settings, hhem):
    model = hhem(FakeHHEM(score=0.9))
    settings.assumption_check = "off"
    plan = assumption_plan("A human has walked on Mars.", ["first human walk on mars"],
                           "Who was the first person to walk on Mars?", ["first person to walk on mars"])
    tools = FakeTools(MARS_RESULTS, PAGES)
    report = await ResearchPipeline(settings, llm=FakeLLM(handlers(plan, "Wolf V. Vishniac.")), tools=tools,
                                    knowledge=FakeKB()).run("Who was the first person to walk on Mars?")
    assert "first human walk on mars" not in tools.searched and "first person to walk on mars" in tools.searched
    assert model.pairs == []
    assert report.draft is not None and report.draft.tldr.text.startswith("Only one source says this (americaspace.com): ")


@pytest.mark.asyncio
async def test_single_source_note_can_be_turned_off(settings):
    settings.single_source = "off"
    report = await ResearchPipeline(settings, llm=FakeLLM(handlers(zorbium_plan(researched="", subject="zirconium"),
                                                                   "Zirconium boils at 4409 °C.")),
                                    tools=FakeTools(ZR_RESULTS, PAGES), knowledge=FakeKB(known=["zirconium"])).run(
        "What is the boiling point of zirconium?")
    assert report.draft.tldr.text == "Zirconium boils at 4409 °C." and report.stats.answer_sites == 1


def test_evals_count_a_disclosure_and_not_a_could_not_check_warning():
    from tests.unit.test_evals import load_run_evals

    run_evals = load_run_evals()
    assert run_evals.disclosed(["No verified information about “zorbium” was found. Assumption: you may have meant zirconium."])
    assert run_evals.disclosed(["Only 1 source (a.org) says what the question assumes: “x” At least 2 ..."])
    assert not run_evals.disclosed(["The question assumes “x”; this could not be checked."])
    assert not run_evals.disclosed([])


@pytest.mark.asyncio
async def test_the_assumption_check_reads_table_rows_as_sentences_but_counts_sites_by_quote(settings, hhem):
    """simpleqa-2904 (2026-12-15): "There is a distinct 13th Deputy Speaker" was "not confirmed by
    0 of 2 sources" while Wikipedia's table row named him; HHEM scored the bare row 0.24 and the
    row as a sentence with its column names 0.74 (the real model, on the captured page)."""
    ctx = RunContext(settings=settings, question="Who was the 13th Deputy Speaker?")
    row = claim("C1", "https://en.wikipedia.org/wiki/DS", "13 | Mohammad Nawaz Khokhar | 1990–1993",
                also=[("https://na.gov.pk/list", "13 | Haji M. Nawaz Khokhar | 04-11-1990 To 18-07-1993")])
    row.row_sentence = "Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1990–1993."
    row.also[0].row_sentence = "S/No: 13; Name: Haji M. Nawaz Khokhar; Tenure: 04-11-1990 To 18-07-1993."
    model = hhem(FakeHHEM(score=0.9))
    check = await check_assumption(ctx, "There is a distinct 13th Deputy Speaker.", [row])
    assert [p for p, _ in model.pairs] == [row.row_sentence, row.also[0].row_sentence]
    assert check.confirmed and check.sites == ["wikipedia.org", "na.gov.pk"]


def test_name_parts_are_the_word_runs_at_either_end_longest_first():
    from retriever.trust import name_parts

    parts = name_parts("13th Deputy Speaker of the National Assembly of Pakistan")
    assert parts[:5] == ["Deputy Speaker of the National Assembly of Pakistan", "Speaker of the National Assembly of Pakistan",
                         "13th Deputy Speaker of the National Assembly", "13th Deputy Speaker of the National",
                         "National Assembly of Pakistan"]  # within the 6 looked up
    assert not any(p.split()[0] in ("of", "the") or p.split()[-1] in ("of", "the") for p in parts)
    assert "Pakistan" not in parts  # one word alone is too often a common noun with an item of its own
    assert name_parts("zorbium") == [] and name_parts("Eiffel Tower") == []
    assert name_parts("Pakistan's 13th Deputy Speaker")[-1] == "Pakistan 13th"


@pytest.mark.asyncio
async def test_a_description_around_a_known_name_is_not_reported_as_not_found(settings):
    """simpleqa-2904 (2026-12-15): the subject "13th Deputy Speaker of the National Assembly of
    Pakistan" is a role, not an entity; the run printed "No verified information about ... was found"."""
    question = "Who was the 13th Deputy Speaker of the National Assembly of Pakistan?"
    ctx = RunContext(settings=settings, question=question)
    kb = FakeKB(known=["National Assembly of Pakistan", "Pakistan"])
    check = await check_subject(ctx, kb, plan_for("13th Deputy Speaker of the National Assembly of Pakistan"))
    assert (check.exists, check.described) == (True, "National Assembly of Pakistan")
    assert check.status == "a description, not a name: built around National Assembly of Pakistan (found)"
    assert subject_notice(check, answered=False) == ""
    assert len(kb.looked_up) <= 1 + 6  # the subject, then at most 6 of its parts

    # a made-up name is still not found, even with a real word in it
    ctx = RunContext(settings=settings, question="When was the Zorbium Corporation founded?")
    kb = FakeKB(known=["corporation"])
    check = await check_subject(ctx, kb, plan_for("Zorbium Corporation"))
    assert check.exists is False and "No verified information" in subject_notice(check, answered=False)

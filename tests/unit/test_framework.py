"""Framework mode: templates, slot searches built by code, the reader, and the fallbacks."""

from __future__ import annotations

import pytest

from retriever import framework
from retriever.framework import QuestionFrame, slots_for
from retriever.models import Document, SearchHit
from retriever.pipeline import ResearchPipeline
from retriever.reader import Span, sentence_around
from tests.conftest import FakeLLM, FakeTools

FALCON = (
    "Falcon kite\n\nThe Falcon is our largest sport kite. The Falcon kite has a wingspan of 3.2 metres and weighs "
    "640 grams. It flies best in moderate wind."
)
HISTORY = "Company history\n\nHalvorsen Kite Works was founded in Bergen in 2011 by Ingrid Halvorsen, a kite maker."
BERGEN = "Bergen\n\nBergen is a city on the west coast of Norway, known for its harbour and its rainy weather."
PAGES = {
    "https://kites.example/falcon": Document(url="https://kites.example/falcon", title="Falcon", text=FALCON),
    "https://kites.example/history": Document(url="https://kites.example/history", title="History", text=HISTORY),
    "https://city.example/bergen": Document(url="https://city.example/bergen", title="Bergen", text=BERGEN),
}


def hits(*urls):
    return [SearchHit(url=u, title=u.rsplit("/", 1)[-1]) for u in urls]


class FakeReader:
    """Returns the first of `answers` found in a passage, as a real reader's span would be."""

    def __init__(self, answers):
        self.answers = answers
        self.questions = []

    def read(self, question, passages, min_score=0.0, batch=8):
        self.questions.append(question)
        for i, text in enumerate(passages):
            for answer in self.answers:
                at = text.find(answer)
                if at >= 0:
                    return [Span(text=answer, passage=i, start=at, end=at + len(answer), score=5.0)]
        return []


@pytest.fixture
def framework_settings(settings):
    return settings.model_copy(update={"mode": "framework", "sources": "web"})


def writer(user):
    import re

    ids = re.findall(r"^(C\d+) \[", user, flags=re.MULTILINE)
    return {"title": "Answer", "tldr": {"text": "See the facts.", "claims": ids[:1]}, "sections": []}


def frame(**slots):
    return lambda user: {"type": "quantity", "language": "English", **slots}


# --- templates -------------------------------------------------------------------------------


def test_each_template_becomes_slot_questions_and_searches_by_code():
    q = slots_for(QuestionFrame(type="quantity", entity="the Falcon kite", attribute="wingspan", unit="feet"))
    assert [(s.question, s.queries) for s in q] == [("What is the wingspan of the Falcon kite?", ["the Falcon kite wingspan"])]
    d = slots_for(QuestionFrame(type="date", entity="Halvorsen Kite Works", event="founding"))
    assert d[0].question == "When was the founding of Halvorsen Kite Works?"
    c = slots_for(QuestionFrame(type="comparison", items=["NMC", "LFP"], attributes=["energy density", "cycle life"]))
    assert [s.question for s in c] == [
        "What is the energy density of NMC?", "What is the cycle life of NMC?",
        "What is the energy density of LFP?", "What is the cycle life of LFP?",
    ]
    b = slots_for(QuestionFrame(type="bridge", first="Where was Halvorsen Kite Works founded?", then="Which country is {X} in?"))
    assert [s.question for s in b] == ["Where was Halvorsen Kite Works founded?", "Which country is {X} in?"]
    assert slots_for(QuestionFrame(type="how_to", topic="tie a bowline knot"))[0].question == "How to tie a bowline knot?"


def test_a_frame_missing_its_slots_or_of_type_other_goes_to_the_planner():
    assert slots_for(QuestionFrame(type="other")) is None
    assert slots_for(QuestionFrame(type="quantity", entity="the Falcon kite")) is None  # no attribute
    assert slots_for(QuestionFrame(type="comparison", items=["NMC"], attributes=["cost"])) is None  # one item


def test_the_quote_is_the_sentence_around_the_span():
    a, b = sentence_around(FALCON, FALCON.find("3.2 metres"), FALCON.find("3.2 metres") + 10)
    assert FALCON[a:b] == "The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams."


# --- the pipeline ----------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_a_quantity_is_filled_by_the_reader_with_two_model_calls(framework_settings, monkeypatch):
    reader = FakeReader(["3.2 metres"])
    monkeypatch.setattr(framework, "load_reader", lambda *a: reader)
    llm = FakeLLM({"QuestionFrame": frame(entity="the Falcon kite", attribute="wingspan"), "ShortAnswer": writer})
    tools = FakeTools({"the Falcon kite wingspan": hits("https://kites.example/falcon")}, PAGES)
    report = await ResearchPipeline(framework_settings, llm=llm, tools=tools).run("How wide is the Falcon kite?")
    assert [name for name, _ in llm.calls] == ["QuestionFrame", "ShortAnswer"]  # no plan, extract or review call
    claim = report.claims[0]
    assert claim.quote == "The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams."
    assert claim.claim.endswith("3.2 metres") and claim.url == "https://kites.example/falcon"
    assert report.stats.frame == "quantity" and report.stats.reader_calls == 1
    assert reader.questions == ["What is the wingspan of the Falcon kite?"]


@pytest.mark.asyncio
async def test_what_the_reader_cannot_fill_goes_to_one_extraction_call(framework_settings, monkeypatch):
    monkeypatch.setattr(framework, "load_reader", lambda *a: FakeReader([]))  # finds nothing
    extract = {"claims": [{"claim": "The Falcon weighs 640 grams.", "quote": "and weighs 640 grams", "passage_id": "P1"}]}
    llm = FakeLLM({
        "QuestionFrame": frame(entity="the Falcon kite", attribute="weight"),
        "ClaimExtraction": lambda user: extract,
        "ShortAnswer": writer,
    })
    tools = FakeTools({"the Falcon kite weight": hits("https://kites.example/falcon")}, PAGES)
    report = await ResearchPipeline(framework_settings, llm=llm, tools=tools).run("How heavy is the Falcon kite?")
    assert [name for name, _ in llm.calls] == ["QuestionFrame", "ClaimExtraction", "ShortAnswer"]
    assert [c.claim for c in report.claims] == ["The Falcon weighs 640 grams."]


@pytest.mark.asyncio
async def test_a_bridge_question_asks_about_the_middle_fact_the_reader_found(framework_settings, monkeypatch):
    reader = FakeReader(["Bergen", "Norway"])
    monkeypatch.setattr(framework, "load_reader", lambda *a: reader)
    llm = FakeLLM({
        "QuestionFrame": lambda user: {
            "type": "bridge", "first": "Where was Halvorsen Kite Works founded?", "then": "Which country is {X} in?",
        },
        "ShortAnswer": writer,
    })
    tools = FakeTools({
        "Where was Halvorsen Kite Works founded?": hits("https://kites.example/history"),
        "Which country is Bergen in?": hits("https://city.example/bergen"),
    }, PAGES)
    report = await ResearchPipeline(framework_settings, llm=llm, tools=tools).run(
        "In which country is the city where Halvorsen Kite Works was founded?"
    )
    assert reader.questions == ["Where was Halvorsen Kite Works founded?", "Which country is Bergen in?"]
    assert [c.url for c in report.claims] == ["https://kites.example/history", "https://city.example/bergen"]
    assert [name for name, _ in llm.calls] == ["QuestionFrame", "ShortAnswer"]


@pytest.mark.asyncio
async def test_a_fact_answer_uses_the_short_writer_and_keeps_calculations_and_checks(framework_settings, monkeypatch):
    monkeypatch.setattr(framework, "load_reader", lambda *a: FakeReader(["3.2 metres"]))
    short = {
        "title": "Falcon wingspan",
        "tldr": {"text": "The Falcon's wingspan is {result} feet.", "claims": ["C1"], "calc": "3.2 m to ft"},
        "key_points": [{"term": "Invented", "text": "It won a prize.", "claims": ["C9"]}],  # cites no real fact
    }
    llm = FakeLLM({"QuestionFrame": frame(entity="the Falcon kite", attribute="wingspan", unit="feet"),
                   "ShortAnswer": lambda user: short})
    tools = FakeTools({"the Falcon kite wingspan": hits("https://kites.example/falcon")}, PAGES)
    report = await ResearchPipeline(framework_settings, llm=llm, tools=tools).run("Falcon kite wingspan in feet?")
    assert "10.5 feet" in report.draft.tldr.text and "calculated: 3.2 m = 10.5 ft" in report.draft.tldr.text
    assert report.draft.key_points == []  # code still drops what cites no verified fact
    assert report.stats.calculations == 1


@pytest.mark.asyncio
async def test_a_comparison_keeps_the_full_writer(framework_settings, monkeypatch):
    monkeypatch.setattr(framework, "load_reader", lambda *a: FakeReader(["3.2 metres", "2011"]))
    llm = FakeLLM({
        "QuestionFrame": lambda user: {"type": "comparison", "items": ["Falcon kite", "Halvorsen Kite Works"],
                                       "attributes": ["wingspan"]},
        "AnswerDraft": writer,
    })
    tools = FakeTools({}, PAGES, default=hits("https://kites.example/falcon"))
    await ResearchPipeline(framework_settings, llm=llm, tools=tools).run("Compare them")
    assert [name for name, _ in llm.calls] == ["QuestionFrame", "AnswerDraft"]


@pytest.mark.asyncio
async def test_a_question_no_template_fits_is_planned_as_now(framework_settings, monkeypatch):
    from tests.unit.test_pipeline import PAGES as P
    from tests.unit.test_pipeline import RESULTS, handlers

    monkeypatch.setattr(framework, "load_reader", lambda *a: FakeReader([]))
    llm = FakeLLM(handlers(QuestionFrame=lambda user: {"type": "other"}))
    report = await ResearchPipeline(framework_settings, llm=llm, tools=FakeTools(RESULTS, P)).run(
        "Which came first, Alpha or Beta engine?"
    )
    assert [name for name, _ in llm.calls][:2] == ["QuestionFrame", "Plan"]
    assert report.stats.frame == "other" and report.claims


@pytest.mark.asyncio
async def test_the_default_mode_never_classifies(settings):
    from tests.unit.test_pipeline import PAGES as P
    from tests.unit.test_pipeline import RESULTS, handlers

    llm = FakeLLM(handlers())
    await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, P)).run("Which came first, Alpha or Beta engine?")
    assert "QuestionFrame" not in [name for name, _ in llm.calls]


# --- the real reader -------------------------------------------------------------------------


@pytest.mark.slow
def test_the_real_reader_finds_the_span_and_says_when_a_passage_does_not_answer(settings):
    from retriever.reader import load_reader

    reader = load_reader(settings.reader_model, settings.reader_file)
    if reader is None:
        pytest.skip("the reader could not be loaded (retriever[framework] and a network are needed)")
    spans = reader.read("What is the wingspan of the Falcon kite?", [BERGEN, FALCON])
    assert spans and spans[0].text == "3.2 metres" and spans[0].passage == 1
    assert FALCON[spans[0].start : spans[0].end] == "3.2 metres"
    assert reader.read("What is the wingspan of the Falcon kite?", [BERGEN]) == []  # no answer, no span

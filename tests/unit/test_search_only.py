"""Search only (`mock_llm`): discovery and extraction run, and no model is looked for or called."""

import pytest

from retriever.pipeline import ResearchPipeline
from tests.conftest import FakeTools
from tests.unit.test_rounds import PAGES, hits


class NoModel:
    """A model that fails the test if anything calls it."""

    async def structured(self, *args, **kwargs):
        raise AssertionError("the model was called with mock_llm on")


@pytest.mark.asyncio
async def test_search_only_finds_passages_and_calls_no_model(settings, monkeypatch):
    settings.mock_llm = True

    async def no_endpoint(*args, **kwargs):
        raise AssertionError("a model server was looked for with mock_llm on")

    monkeypatch.setattr("retriever.pipeline.resolve_endpoint", no_endpoint)
    question = "When was the Alpha Engine released?"
    tools = FakeTools({}, PAGES, default=hits("https://a.org/alpha", "https://n.org/northwind"))
    events = []
    report = await ResearchPipeline(settings, llm=NoModel(), tools=tools,
                                    on_event=lambda k, m: events.append((k, m))).run(question)
    assert report.draft is None and report.stats.llm_calls == 0
    assert report.passages and any("March 2019" in p.text for p in report.passages)
    assert "Search only" in report.markdown and "## Passages found" in report.markdown
    assert "https://a.org/alpha" in report.markdown
    assert report.checklist[0].state == "done" and "no model called" in report.checklist[0].note
    assert any(k == "stage" and "mock_llm" in m for k, m in events)


@pytest.mark.asyncio
async def test_search_only_with_nothing_found_says_so(settings):
    settings.mock_llm = True
    report = await ResearchPipeline(settings, llm=NoModel(), tools=FakeTools({}, PAGES)).run("Anything at all?")
    assert report.passages == [] and "No passage was found." in report.markdown
    assert report.checklist[0].state == "nothing"


@pytest.mark.asyncio
async def test_search_only_never_needs_a_model_server(settings):
    """With no model given and none configured, a search-only run still works: no server is looked for."""
    settings.mock_llm = True
    settings.llm_base_url = "http://127.0.0.1:9/v1"  # nothing listens here
    tools = FakeTools({}, PAGES, default=hits("https://b.org/beta"))
    report = await ResearchPipeline(settings, tools=tools).run("When did Beta Engine 1.0 ship?")
    assert any("2021" in p.text for p in report.passages)

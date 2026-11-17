import pytest
from hydrator import hydrate_citations


def test_hydrate_citations_single():
    sources = [
        {"index": 1, "domain": "nature.com", "title": "SOEC Study", "url": "https://nature.com/articles/123"},
    ]
    text = "The electrical efficiency was measured at 37 kWh/kg [1]."
    hydrated, table = hydrate_citations(text, sources)

    assert "[[nature.com]](https://nature.com/articles/123)" in hydrated
    assert "[1]" not in hydrated
    assert "| [1] | [nature.com](https://nature.com/articles/123) | SOEC Study |" in table
    assert "https://s2.googleusercontent.com/s2/favicons?domain_url=nature.com&sz=16" in table


def test_hydrate_citations_multiple_grouped():
    sources = [
        {"index": 1, "domain": "energy.gov", "title": "Energy DOE", "url": "https://energy.gov/doc1"},
        {"index": 2, "domain": "epri.com", "title": "EPRI Cost Study", "url": "https://epri.com/doc2"},
        {"index": 3, "domain": "sciencedirect.com", "title": "Electrolyzer Review", "url": "https://sciencedirect.com/doc3"},
    ]
    text = "Electrolyzer metrics vary across cell and stack architectures [1, 2, 3]."
    hydrated, table = hydrate_citations(text, sources)

    assert "[[energy.gov]](https://energy.gov/doc1) [[+2]](https://epri.com/doc2)" in hydrated
    assert "| [1] | [energy.gov]" in table
    assert "| [2] | [epri.com]" in table
    assert "| [3] | [sciencedirect.com]" in table


def test_hydrate_citations_adjacent_brackets():
    sources = [
        {"index": 1, "domain": "nature.com", "title": "Nature 1", "url": "https://nature.com/1"},
        {"index": 2, "domain": "science.org", "title": "Science 2", "url": "https://science.org/2"},
    ]
    text = "Adjacent citation formats occur in small models [1][2]."
    hydrated, table = hydrate_citations(text, sources)

    assert "[[nature.com]](https://nature.com/1)" in hydrated
    assert "[[science.org]](https://science.org/2)" in hydrated


def test_hydrate_citations_source_prefix():
    sources = [
        {"index": 1, "domain": "arxiv.org", "title": "Arxiv Paper", "url": "https://arxiv.org/abs/1"},
    ]
    text = "Some models emit source prefix [Source 1] in text."
    hydrated, table = hydrate_citations(text, sources)

    assert "[[arxiv.org]](https://arxiv.org/abs/1)" in hydrated


def test_hydrate_citations_empty_or_invalid():
    # Empty sources
    hydrated, table = hydrate_citations("Some text [1]", [])
    assert hydrated == "Some text [1]"
    assert table == ""

    # Unknown source index
    sources = [{"index": 5, "domain": "example.com", "title": "Ex", "url": "https://example.com"}]
    hydrated, table = hydrate_citations("Unmatched citation [99].", sources)
    assert hydrated == "Unmatched citation [99]."
    # Active sources should still build table if cited_indices is empty
    assert "| [5] | [example.com]" in table


def test_hydrate_citations_missing_url_or_domain():
    sources = [
        {"index": 1, "domain": "", "title": "No Domain", "url": ""},
    ]
    hydrated, table = hydrate_citations("Text with empty source [1].", sources)
    # When source has no url, it is filtered out of source_map
    assert hydrated == "Text with empty source [1]."
    assert table == ""

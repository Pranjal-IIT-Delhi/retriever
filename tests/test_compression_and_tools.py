from unittest.mock import MagicMock, patch
import pytest

from tools import (
    compress_ranked_sources,
    extract_dense_sentences,
    extract_relevant_snippets,
    is_scrapable_url,
    jaccard_similarity,
    search,
)


def test_jaccard_similarity_cases():
    # Identical
    assert jaccard_similarity("hello world", "hello world") == 1.0

    # Completely disjoint
    assert jaccard_similarity("apple banana", "cat dog") == 0.0

    # Partial overlap
    assert 0.0 < jaccard_similarity("Metric 1: 100 Wh/kg", "Metric 2: 100 Wh/kg") < 1.0

    # Empty inputs
    assert jaccard_similarity("", "test") == 0.0
    assert jaccard_similarity("", "") == 0.0


def test_extract_dense_sentences_prioritization():
    raw_text = """
    Welcome to our website! Please accept our cookie policy and newsletter terms.
    The primary cell stack operates with an electrical consumption of 42 kWh/kg at 750C.
    General background comments without numbers or units are included here.
    | Metric | Alkaline | PEM | SOEC |
    | Efficiency | 52 kWh/kg | 54 kWh/kg | 37 kWh/kg |
    """
    dense = extract_dense_sentences(raw_text, query="SOEC efficiency", max_words=60)

    # Must contain the high-signal units and numbers
    assert "42 kWh/kg" in dense or "37 kWh/kg" in dense
    # Must filter out cookie policy boilerplate
    assert "cookie policy" not in dense.lower()


def test_compress_ranked_sources_word_budget_and_rank():
    mock_results = [
        {
            "title": "EPRI Study",
            "url": "https://epri.com/report1",
            "snippet": "SOEC operates at 80% LHV electrical efficiency consuming 40 kWh/kg H2 with steam heat integration.",
        },
        {
            "title": "DOE Report",
            "url": "https://energy.gov/report2",
            "snippet": "Commercial PEM stacks operate at 54 kWh/kg H2 without thermal integration at 70C.",
        },
        {
            "title": "JRC Analysis",
            "url": "https://europa.eu/report3",
            "snippet": "Capital expenditure for electrolyzers ranges from $800 to $1400 per kW depending on stack chemistry.",
        },
    ]

    compressed = compress_ranked_sources(mock_results, query="SOEC vs PEM", target_total_words=250)

    assert len(compressed) == 3
    # Check ranking preservation
    assert compressed[0]["rank"] == 1
    assert compressed[0]["domain"] == "epri.com"
    assert compressed[1]["rank"] == 2
    assert compressed[1]["domain"] == "energy.gov"
    assert compressed[2]["rank"] == 3
    assert compressed[2]["domain"] == "europa.eu"

    total_words = sum(int(c["word_count"]) for c in compressed)
    assert 30 <= total_words <= 260


def test_compress_ranked_sources_deduplication():
    # Duplicate snippets from two syndicated sources
    mock_results = [
        {
            "title": "Wire Release 1",
            "url": "https://wire1.com/story",
            "snippet": "Company X launched a 10 MW solid oxide electrolyzer with 99 percent uptime.",
        },
        {
            "title": "Wire Release 2",
            "url": "https://wire2.com/story",
            "snippet": "Company X launched a 10 MW solid oxide electrolyzer with 99 percent uptime.",
        },
    ]

    compressed = compress_ranked_sources(mock_results, query="solid oxide", target_total_words=250)
    # The duplicate should be rejected
    assert len(compressed) == 1
    assert compressed[0]["domain"] == "wire1.com"


def test_is_scrapable_url_filtering():
    assert is_scrapable_url("https://nature.com/articles/s41586") is True
    assert is_scrapable_url("https://www.youtube.com/watch?v=123") is False
    assert is_scrapable_url("https://twitter.com/user/status/123") is False
    assert is_scrapable_url("not a valid url") is True or False  # Should not raise exception


def test_search_cache_mechanism():
    with patch("tools._exa_search", return_value=[{"title": "Cached", "url": "https://cached.org", "snippet": "Data"}]):
        res1 = search("cached unique query 99")
        assert len(res1) == 1
        # Second call should return from cache
        res2 = search("cached unique query 99")
        assert res1 == res2


def test_jina_search_and_tavily_search_mock():
    from tools import _jina_search, _tavily_search

    # Mock jina search
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {
        "data": [{"url": "https://jina-result.com", "title": "Jina", "content": "Content"}]
    }
    with patch("httpx.get", return_value=mock_resp):
        res = _jina_search("query", 5)
        assert len(res) == 1
        assert res[0]["url"] == "https://jina-result.com"

    # Mock tavily search
    mock_tavily_resp = MagicMock(status_code=200)
    mock_tavily_resp.json.return_value = {
        "results": [{"url": "https://tavily-result.com", "title": "Tavily", "content": "Tavily Content"}]
    }
    with patch("config.settings.tavily_api_key", "mock-key"), \
         patch("httpx.post", return_value=mock_tavily_resp):
        res = _tavily_search("query", 5)
        assert len(res) == 1
        assert res[0]["url"] == "https://tavily-result.com"


def test_ddgs_search_mock():
    from tools import _ddgs_search

    mock_ddgs_obj = MagicMock()
    mock_ddgs_obj.text.return_value = [
        {"href": "https://ddg-res.com", "title": "DDG", "body": "DDG Snippet"}
    ]
    with patch("tools.DDGS", return_value=mock_ddgs_obj):
        res = _ddgs_search("query", 5)
        assert len(res) == 1
        assert res[0]["url"] == "https://ddg-res.com"


def test_fetch_methods_mock():
    from tools import fetch, _jina_fetch

    # Jina fetch success
    mock_resp = MagicMock(status_code=200, text="# Clean Markdown Content")
    with patch("httpx.get", return_value=mock_resp):
        md = _jina_fetch("https://example.com/test-url")
        assert md == "# Clean Markdown Content"

    # Trafilatura fallback when jina returns None
    with patch("tools._jina_fetch", return_value=None), \
         patch("httpx.Client") as mock_client:
        mock_http_resp = MagicMock(status_code=200, text="<html><body>Fallback text</body></html>")
        mock_client.return_value.__enter__.return_value.get.return_value = mock_http_resp
        with patch("trafilatura.extract", return_value="Extracted body paragraph."):
            res = fetch("https://example.com/fallback-page")
            assert "Extracted body paragraph" in res

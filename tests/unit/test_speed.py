"""Where a search-only question's seconds went (retriever/speed.py), from its timings."""

from retriever.speed import speed_line, stages, waited_on


def e(step, start, seconds, url="", outcome=""):
    out = {"step": step, "start": start, "seconds": seconds}
    if url:
        out["url"] = url
    if outcome:
        out["outcome"] = outcome
    return out


SEARCH = [e("search", 0.0, 1.2), e("search", 0.0, 1.8), e("page_rerank", 1.8, 0.2)]


def test_stages_are_spans_on_the_runs_clock():
    timings = [*SEARCH, e("download", 2.0, 1.0, "https://a.org/x"), e("passages", 5.0, 2.5)]
    assert stages(timings) == {"search": 1.8, "pick": 0.2, "read": 3.0, "passages": 2.5}
    assert stages([]) == {}


def test_canberra_reading_waited_on_the_extraction_that_ended_last():
    """fact-canberra, 2026-12-18 on the user's PC: reading stopped at 5.88 s, right after the
    Canberra page's extraction (3.88 to 5.83 s); the Australia page was still downloading."""
    timings = [*SEARCH,
               e("download", 2.06, 1.80, "https://en.wikipedia.org/wiki/Canberra"),
               e("extract", 3.88, 1.95, "https://en.wikipedia.org/wiki/Canberra"),
               e("fetch_wait", 2.08, 3.75, "https://en.wikipedia.org/wiki/Australia"),
               e("download", 5.84, 0.91, "https://en.wikipedia.org/wiki/Australia"),
               e("passages", 5.88, 2.15)]
    assert waited_on(timings, 10) == ("last", [("extraction", "en.wikipedia.org")])
    assert speed_line(timings, 10) == "search 1.8 s · read 3.9 s · passages 2.1 s · read waited on extraction en.wikipedia.org"


def test_reading_that_used_up_its_budget_names_what_was_still_running():
    """fact-bones: two brainly.com pages were still on archive.org when the 10 s ran out."""
    timings = [*SEARCH,
               e("download", 2.0, 0.3, "https://www.brainly.com/question/1"),
               e("reader", 2.3, 0.4, "https://www.brainly.com/question/1"),
               e("fallback_archive", 2.7, 9.5, "https://www.brainly.com/question/1"),
               e("download", 2.0, 11.0, "https://askfilo.com/q"),
               e("download", 2.0, 0.5, "https://en.wikipedia.org/wiki/Bone"),
               e("passages", 12.0, 1.0)]
    assert waited_on(timings, 10) == ("budget", [("archive", "brainly.com"), ("download", "askfilo.com")])
    assert speed_line(timings, 10).endswith("read hit its 10 s limit, still waiting on archive brainly.com, download askfilo.com")


def test_a_queue_for_wikipedia_is_named_as_such_and_nothing_is_said_without_pages():
    timings = [*SEARCH, e("fetch_wait", 2.0, 12.0, "https://en.wikipedia.org/wiki/A"), e("passages", 12.0, 1.0)]
    assert waited_on(timings, 10) == ("budget", [("Wikipedia queue", "en.wikipedia.org")])
    assert waited_on([*SEARCH, e("passages", 2.0, 1.0)], 10) == ("none", [])
    assert speed_line([*SEARCH, e("passages", 2.0, 1.0)], 10) == "search 1.8 s · read 0.0 s · passages 1.0 s"


def test_a_page_stopped_when_reading_ended_is_not_what_reading_waited_on():
    """Pages nobody waits for are cancelled when reading ends, and their steps end there too."""
    timings = [*SEARCH,
               e("download", 2.0, 0.6, "https://a.org/x"),
               e("extract", 2.6, 0.4, "https://a.org/x"),
               e("download", 2.0, 1.02, "https://slow.org/y", "CancelledError"),
               e("passages", 3.0, 0.8)]
    assert waited_on(timings, 10) == ("last", [("extraction", "a.org")])


def test_a_page_stopped_at_the_limit_was_still_running_there():
    timings = [*SEARCH,
               e("download", 2.0, 0.5, "https://a.org/x"),
               e("download", 2.0, 10.0, "https://slow.org/y", "CancelledError"),
               e("passages", 12.0, 1.0)]
    assert waited_on(timings, 10) == ("budget", [("download", "slow.org")])

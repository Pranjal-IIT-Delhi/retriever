"""Each question's box in the terminal (retriever.boxes): the question, the sites, the passage
picked, the expected answer, and the model's answer; and a live box that never wraps a line."""

import io
import json
import re

from rich.console import Console

from retriever.boxes import excerpt, live_box, page_title, passages_box, result_box, site_of
from retriever.cli import Board, step_lines
from retriever.models import Passage

CARDS = [{"site": "history.html", "state": "used", "note": "", "via": "", "chars": 274},
         {"site": "jstor.org", "state": "blocked", "note": "HTTP 403", "via": "", "chars": 0},
         {"site": "en.wikipedia.org", "state": "read", "note": "", "via": "", "chars": 25000}]
GRIDS = {"R1": {"grid": "R1", "title": "q", "cards": CARDS}}
TEXT = ("Company history Halvorsen Kite Works was founded in Bergen in 2011 by Ingrid Halvorsen, who started by "
        "repairing kites for local festivals in a small workshop near the harbour.")


def draw(renderable, width=110) -> str:
    out = io.StringIO()
    Console(file=out, width=width, legacy_windows=False).print(renderable)
    return out.getvalue()


def search_row(**changes):
    row = {"id": "local-founded", "question": "When was Halvorsen Kite Works founded?", "expected": ["2011"],
           "search_only": True, "passages": 4, "pages_read": 2, "searches": 2, "found": True, "found_in": 1,
           "seconds": 1.5, "top_passages": [{"n": 1, "url": "file:///evals/folder/company/history.html",
                                             "title": "Company history (company/history.html)", "text": TEXT}]}
    return {**row, **changes}


def test_a_found_question_shows_the_question_the_sites_the_top_passage_and_the_expected_value():
    shown = draw(result_box(search_row(), GRIDS, label="1/5 · local-founded", outcome="found"))
    assert "1/5 · local-founded" in shown and "Question   When was Halvorsen Kite Works founded?" in shown
    assert "2 pages read (1 used), 1 blocked" in shown and "jstor.org  HTTP 403" in shown and "25k" in shown
    assert "Top pick   passage 1 of 4 · history.html  Company history" in shown
    assert "(company/history.html)" not in shown  # the title without the path the site already names
    assert "founded in Bergen in 2011" in shown
    assert re.search(r"Expected   2011 +✓ found in passage 1", shown)
    assert "4 passages · 2 pages · 2 searches · ✓ found · 1.5 s" in shown


def test_a_passage_lower_down_that_states_the_value_is_shown_under_the_top_pick():
    row = search_row(found_in=3, top_passages=[{"n": 1, "url": "https://a.org/x", "title": "", "text": "Nothing here."},
                                               {"n": 3, "url": "https://b.org/y", "title": "", "text": TEXT}])
    shown = draw(result_box(row, {}, outcome="found"))
    assert "passage 1 of 4 · a.org" in shown and re.search(r"States it +passage 3 of 4 · b\.org", shown)


def test_a_question_not_found_says_so_with_a_red_box():
    row = search_row(found=False, found_in=None, expected=["10.5"])
    box = result_box(row, GRIDS, outcome="not found")
    assert box.border_style == "red"
    shown = draw(box)
    assert re.search(r"Expected   10\.5 +✗ not in any of the 4 passages", shown) and "✗ not found" in shown


def test_no_passages_and_failed_runs_say_what_happened():
    shown = draw(result_box(search_row(passages=0, top_passages=[], found=False, found_in=None), {}, outcome="no passages"))
    assert "Top pick   nothing relevant was found" in shown
    shown = draw(result_box({"id": "q", "question": "Who?", "error": "R1: ConnectError"}, {}, outcome="failed"))
    assert "Error      R1: ConnectError" in shown and "Expected" not in shown and "! failed" in shown


def test_with_the_model_on_the_box_shows_its_answer_and_the_quote_it_cites():
    row = {"id": "q", "question": "Which colour?", "expected": ["Yellow"], "answered": True, "correct": True,
           "short_answer": "Yellow, with blue.", "tokens": 6210, "llm_calls": 3, "seconds": 21.3,
           "answer_quotes": [{"quote": "The flag is blue and yellow.", "url": "https://en.wikipedia.org/wiki/Flag",
                              "title": "Flag"}]}
    shown = draw(result_box(row, GRIDS, outcome="correct"))
    assert "Answer     Yellow, with blue." in shown and "From       en.wikipedia.org" in shown
    assert "“The flag is blue and yellow.”" in shown and re.search(r"Expected   Yellow +✓ correct", shown)
    assert "6,210 tokens · 3 model calls · ✓ correct" in shown
    ungraded = draw(result_box({**row, "expected": [], "correct": None}, {}, outcome="not graded"))
    assert "none in this set: a person reads the answer" in ungraded and "· · not graded" not in ungraded


def test_a_long_passage_is_cut_around_the_expected_value_and_marks_it():
    text = "Lead words. " * 60 + "The wingspan is 3.2 metres. " + "Tail words. " * 60
    shown = excerpt(text, ["3.2"])
    assert shown.plain.startswith("“…") and shown.plain.endswith("…”") and "3.2 metres" in shown.plain
    assert len(shown.plain) < 340
    assert any("yellow" in str(span.style) and shown.plain[span.start:span.end] == "3.2" for span in shown.spans)
    assert excerpt("Short.", []).plain == "“Short.”"


def test_sites_and_titles():
    assert site_of("https://www.example.org/a/b") == "example.org"
    assert site_of("file:///C:/notes/products/falcon-kite.md") == "falcon-kite.md"
    assert page_title("Falcon kite (products/falcon-kite.md)", "file:///x/products/falcon-kite.md") == "Falcon kite"
    assert page_title("travel/november-trade-fair.txt", "file:///x/travel/november-trade-fair.txt") == ""
    assert page_title("Flag of Otago - Wikipedia", "https://en.wikipedia.org/wiki/Flag") == "Flag of Otago - Wikipedia"


def test_the_live_box_keeps_one_line_a_step_however_long_the_question():
    """A redraw must cover the last one exactly: no line of the live box may wrap, so its height
    stays the same while a long question's search terms grow."""
    question = "What was the earliest known media use of the theme song used by the show The Last Leg? " * 3
    heights = set()
    for searches in ([question], [question, "earliest known media use theme song The Last Leg " * 4]):
        items = [{"id": "R1", "text": question, "kind": "planned", "state": "searching", "searches": searches}]
        lines = draw(live_box(question, step_lines(items, question), {}, label="5/5 · frames-739", seconds=3),
                     width=100).splitlines()
        assert all(len(line) <= 100 for line in lines)
        heights.add(len(lines))
    assert heights == {4}  # top, question, step, bottom
    assert "◔ R1  searching: earliest known media use" in "\n".join(lines)  # the question itself is not repeated


def test_the_board_prints_the_result_box_when_given_the_row():
    out = io.StringIO()
    board = Board(Console(file=out, force_terminal=True, width=120, legacy_windows=False), total=1)
    show = board.start("local-founded", "When was Halvorsen Kite Works founded?")
    show("pages", json.dumps(GRIDS["R1"]))
    board.finish("local-founded", "found (passage 1): ...", row=search_row())
    board.close()
    kept = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", out.getvalue())
    assert "Top pick   passage 1 of 4 · history.html" in kept and "✓ found in passage 1" in kept


def test_a_single_search_only_question_shows_the_top_passage_and_the_rest_one_line_each():
    passages = [Passage(url="file:///x/history.html", title="Company history", text=TEXT, start=0),
                Passage(url="https://b.org/y", text="Second passage " * 30, start=0)]
    shown = draw(passages_box("When was it founded?", passages, GRIDS, seconds=2, searches=2))
    assert "Top pick   passage 1 of 2 · history.html" in shown and "founded in Bergen in 2011" in shown
    assert "Next       2. b.org  Second passage" in shown and "search only, no model called" in shown
    assert all(len(line) <= 110 for line in shown.splitlines())


def test_tokens_show_input_and_output_apart_in_the_box_and_the_report():
    from retriever.suites import report_view

    row = {"id": "q1", "question": "Who?", "expected": ["Ada"], "short_answer": "Ada.", "tokens": 1086,
           "input_tokens": 1026, "instruction_tokens": 1348, "server_input_tokens": 2374, "output_tokens": 384,
           "reasoning_tokens": 324, "cached_tokens": 1024, "llm_calls": 1, "seconds": 16.4, "outcome": "correct"}
    shown = draw(result_box(row, GRIDS, outcome="correct"), width=140)
    assert "1,026 in (+1,348 cached) · 60 out (+324 reasoning) · 1 model calls" in shown
    other = {**row, "id": "q2", "input_tokens": 974, "output_tokens": 140, "reasoning_tokens": 0}
    assert "974 in (+1,348 cached) · 140 out · 1 model calls" in draw(result_box(other, GRIDS), width=140)
    report = draw(report_view([row, other], title="folder"), width=140)
    assert "per question: 16 s · 1,000 in (+1,348 cached) · 100 out (+162 reasoning)" in report
    assert "total: 2,000 in (+2,696 cached) · 200 out (+324 reasoning) (2 questions, every model call)" in report


def test_the_console_box_splits_tokens_the_same_way():
    from retriever.boxes import stats_tokens, token_split
    from retriever.models import RunStats

    stats = RunStats(prompt_tokens=2374, instruction_tokens=1348, completion_tokens=384, reasoning_tokens=324)
    assert token_split(*stats_tokens(stats)) == "1,026 in (+1,348 cached) · 60 out (+324 reasoning)"


def test_a_box_shows_no_speed_line_it_stays_in_the_results_file():
    timings = [{"step": "search", "start": 0.0, "seconds": 1.8},
               {"step": "download", "start": 2.0, "seconds": 1.0, "url": "https://www.example.org/a"},
               {"step": "passages", "start": 3.5, "seconds": 0.7}]
    shown = draw(result_box(search_row(timings=timings, speed="search 1.8 s · read 1.5 s"), GRIDS, outcome="found"))
    assert "Speed" not in shown and "search 1.8 s" not in shown


def _engine_row(*timings: dict) -> dict:
    return {"id": "q", "search_only": True, "passages": 1, "found": True, "timings": list(timings)}


def test_the_report_ends_with_each_search_engine_over_the_whole_run():
    from retriever.suites import engine_counts, report_view

    rows = [_engine_row({"step": "search", "provider": "ddgs", "outcome": "results"},
                        {"step": "search_engine", "engine": "brave", "outcome": "EngineBlocked",
                         "error": "brave: HTTP 429"},
                        {"step": "search_engine", "engine": "bing", "outcome": "empty", "results": 0},
                        {"step": "search", "provider": "wikipedia", "outcome": "results", "results": 5}),
            _engine_row({"step": "search_engine", "engine": "brave", "outcome": "results", "results": 20},
                        {"step": "search_engine", "engine": "brave", "outcome": "EngineBlocked",
                         "error": "brave: HTTP 429"},
                        {"step": "search_engine", "engine": "bing", "outcome": "ReadTimeout", "error": ""},
                        {"step": "download", "url": "https://a.org"})]
    counts = engine_counts(rows)
    assert set(counts) == {"brave", "bing", "wikipedia"}  # the merged ddgs search is not counted again
    assert counts["brave"]["searches"] == 3 and counts["brave"]["results"] == 1
    assert dict(counts["brave"]["failed"]) == {"HTTP 429": 2}
    assert counts["bing"]["empty"] == 1 and dict(counts["bing"]["failed"]) == {"ReadTimeout": 1}
    report = draw(report_view(rows, title="older48"), width=140)
    lines = report.splitlines()
    assert "search engines, over the whole run:" in report
    brave = next(line for line in lines if line.startswith("brave"))
    assert "3 searches" in brave and "1 answered" in brave and "2 failed" in brave and "HTTP 429 ×2" in brave
    assert lines.index(brave) > next(i for i, line in enumerate(lines) if line.startswith("per question"))


def test_an_engine_with_many_failure_reasons_shows_the_commonest_and_counts_the_rest():
    from retriever.suites import report_view

    fails = [{"step": "search_engine", "engine": "mojeek", "outcome": kind, "error": f"mojeek: {why}"}
             for kind, why in [("Blocked", "HTTP 403")] * 3 + [("ServerError", "HTTP 500")] * 2
             + [("ReadTimeout", "timed out"), ("ConnectError", "reset")]]
    report = draw(report_view([_engine_row(*fails)], title="t"), width=140)
    assert "HTTP 403 ×3, HTTP 500 ×2, other ×2" in report


def test_failures_of_one_kind_that_differ_only_in_a_number_are_one_reason():
    from retriever.suites import engine_counts

    pauses = [{"step": "search", "provider": "wikipedia", "outcome": "WikimediaPaused",
               "error": f"en.wikipedia.org asked for a pause of {s}s"} for s in (23, 17, 17, 4)]
    odd = [{"step": "search", "provider": "wikipedia", "outcome": "ReadTimeout", "error": ""},
           {"step": "search", "provider": "wikipedia", "outcome": "ReadTimeout", "error": ""}]
    failed = engine_counts([_engine_row(*pauses, *odd)])["wikipedia"]["failed"]
    assert dict(failed) == {"en.wikipedia.org asked for a pause of …": 4, "ReadTimeout": 2}


def test_the_engine_lines_keep_their_counts_whole_in_a_narrow_console():
    from retriever.suites import report_view

    fails = [{"step": "search", "provider": "wikipedia", "outcome": "WikimediaPaused",
              "error": f"en.wikipedia.org asked for a pause of {s}s"} for s in range(1, 90)]
    report = draw(report_view([_engine_row(*fails)], title="t"), width=80)
    line = next(line for line in report.splitlines() if line.startswith("wikipedia"))
    assert "89 searches" in line and "0 answered" in line and "89 failed" in line
    assert "×89" in report


def test_a_report_with_no_searches_has_no_engine_lines():
    from retriever.suites import report_view

    assert "search engines" not in draw(report_view([_engine_row()], title="t"), width=140)

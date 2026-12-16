from urllib.parse import unquote

from retriever.models import AnswerDraft, Finding, RunStats, VerifiedClaim
from retriever.render import fragment_url, render_markdown


def claim(cid, quote, url="https://example.org/page", domain="example.org", page=None):
    return VerifiedClaim(id=cid, claim=f"claim {cid}", quote=quote, url=url, title="Page", domain=domain, page=page)


def test_short_quote_fragment_escapes_special_characters():
    url = fragment_url(claim("C1", "well-known, cheap & fast"))
    assert url.startswith("https://example.org/page#:~:text=")
    directive = url.split("#:~:text=")[1]
    assert "-" not in directive and "," not in directive and "&" not in directive
    assert unquote(directive) == "well-known, cheap & fast"


def test_long_quote_uses_start_and_end():
    q = "one two three four five six seven eight nine ten eleven"
    directive = fragment_url(claim("C1", q)).split("#:~:text=")[1]
    start, end = directive.split(",")
    assert unquote(start) == "one two three four"
    assert unquote(end) == "eight nine ten eleven"


def test_existing_fragment_and_pdf_page():
    assert fragment_url(claim("C1", "a b c", url="https://x.org/doc#intro")).startswith("https://x.org/doc#intro:~:text=")
    assert fragment_url(claim("C1", "a b c", url="https://x.org/f.pdf", page=4)) == "https://x.org/f.pdf#page=4"


def test_render_numbers_citations_in_order_of_use_and_marks_single_source():
    claims = {
        "C1": claim("C1", "first quote here"),
        "C2": claim("C2", "second quote here", url="https://other.net/a", domain="other.net"),
    }
    d = AnswerDraft.model_validate({
        "title": "Title",
        "tldr": {"text": "Short answer.", "claims": ["C2", "C1"]},
        "sections": ["key_points"],
        "key_points": [{"term": "Point", "text": "Detail.", "claims": ["C1"]}],
    })
    md = render_markdown("q", d, claims, [], RunStats(claims_verified=2))
    assert md.startswith("# Title")
    assert "> **Short answer.** [[1]](https://other.net/a#:~:text=" in md
    assert "- **Point**: Detail. [[2]](https://example.org/page#:~:text=" in md
    assert "_(1 source)_" in md  # the key point rests on one site
    assert "Evidence: 2 quotes from 2 sources" in md
    assert "“second quote here”" in md


def test_no_answer_page_lists_what_was_tried():
    f = Finding(subquestion_id="S1", question="What?", queries=["what query"], status="no_pages")
    md = render_markdown("What?", None, {}, [f], RunStats())
    assert "No verified answer" in md
    assert "what query" in md


def test_terminal_mode_has_no_html():
    d = AnswerDraft.model_validate({
        "title": "T", "tldr": {"text": "A.", "claims": ["C1"]}, "sections": ["details"],
        "details": [{"text": "More.", "claims": ["C1"]}],
    })
    md = render_markdown("q", d, {"C1": claim("C1", "quote text here")}, [], RunStats(), collapsible=False)
    assert "<details>" not in md
    assert "## More detail" in md


def test_html_escapes_everything_and_links_citations():
    from retriever.render import render_html

    claims = {"C1": claim("C1", 'quote with <b>tags</b> & "marks"')}
    d = AnswerDraft.model_validate({
        "title": "<script>alert(1)</script>",
        "tldr": {"text": "Use <img src=x onerror=alert(1)>.", "claims": ["C1"]},
        "sections": ["key_points"],
        "key_points": [{"term": "A&B", "text": "Detail.", "claims": ["C1", "C9"]}],
    })
    page = render_html("q", d, claims, [], RunStats(claims_verified=1))
    assert "<script>" not in page and "<img" not in page and "<b>tags" not in page
    assert "&lt;script&gt;" in page and "A&amp;B" in page
    assert page.count('class="cite" href="https://example.org/page#:~:text=') == 2
    assert 'rel="noopener noreferrer"' in page
    assert "Evidence: 1 quote from 1 source" in page


def test_html_no_answer_page():
    from retriever.render import render_html

    f = Finding(subquestion_id="S1", question="<What>", queries=["q1"], status="no_pages")
    page = render_html("<What>", None, {}, [f], RunStats())
    assert "No verified answer" in page and "&lt;What&gt;" in page and "q1" in page


def test_the_footer_says_first_that_it_assumes_caching_then_the_tokens_used_and_the_fixed_part_apart():
    from retriever.render import _stats_line

    stats = RunStats(prompt_tokens=4500, instruction_tokens=2000, completion_tokens=900, reasoning_tokens=600,
                     cached_tokens=1800, llm_calls=1)
    line = _stats_line(stats)
    note = ("tokens assume you cache the prompt and schema where you host the model: 3,400 used (2,500 input + 900 "
            "output, 600 of them reasoning); fixed prompt and schema, not in that total: 2,000 input (1,800 input "
            "read from the server's cache)")
    assert note in line
    plain = _stats_line(RunStats(prompt_tokens=2500, completion_tokens=900, instruction_tokens=1000))
    assert "1,500 input + 900 output); fixed prompt and schema, not in that total: 1,000 input ·" in plain

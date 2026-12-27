"""When a page says it was published (retriever/dates.py), and that the model and the answer check see it."""

from __future__ import annotations

import pytest

from retriever.dates import page_date, text_date
from retriever.evidence import source_label, split_passages
from retriever.fetch import html_to_page
from retriever.grounding import _source_text
from retriever.models import Document, RoundSentenceFact, VerifiedClaim
from retriever.rounds import Shown, facts_text, keep_facts

# as pib.gov.in serves it: no metadata, the date in the block above the headline
PIB = """<html><head><title>
	New Hostels Inaugurated at IIT Delhi
</title></head><body><div>Close</div>
<div id="thd1">Press Information Bureau <br />Government of India<br />Ministry of Housing & Urban Affairs<br />
<span style='float:right'>08-June-2012 20:45 IST </span></div>
<div id="condiv"><div style='font-weight: bold;'>New Hostels Inaugurated at IIT Delhi</div><div>
Two new boys' hostels namely Girnar and Udaigiri were inaugurated at IIT Delhi today. <br><br>
These hostels with a capacity of 1017 beds shall increase hostel capacity from 3552 seats to a total of 4569 boy
students against the requirement of 5396 boy students. These hostels give relief to the acute shortage. <br><br>
The project, executed by CPWD at a cost Rs. 88.62 crores comprises of eight 5 to 9 storeyed blocks.</div></div>
</body></html>"""


def article(head: str = "", beside: str = "") -> str:
    return (f"<html><head><title>Ten hikers are lost on the peak | The Paper</title>{head}</head><body>"
            f"<h1>Ten hikers are lost on the peak</h1>{beside}<p>Ten people died on Tuesday, said officials.</p></body></html>")


def ld(text: str) -> str:
    return f'<script type="application/ld+json">{text}</script>'


@pytest.mark.parametrize(("page", "says"), [
    (PIB, "dated 8 June 2012, 20:45 IST"),
    (article(ld('{"@type": "NewsArticle", "datePublished": "2022-10-05T09:30:00+05:30"}')), "published 5 October 2022, 09:30 UTC+05:30"),
    (article(ld('{"@graph": [{"@type": "Organization"}, {"@type": ["WebPage"], "datePublished": "2022-10-05T04:00:00Z"}]}')),
     "published 5 October 2022, 04:00 UTC"),
    (article('<meta content="2022-10-05T00:00:00+00:00" property="article:published_time">'), "published 5 October 2022"),
    (article("<meta name='citation_publication_date' content='2022/10/05'>"), "published 5 October 2022"),
    (article(beside='<time itemprop="datePublished" datetime="2022-10-05 18:20">5 Oct</time>'), "published 5 October 2022, 18:20"),
    (article(beside="<div>By A. Writer</div><div>Wednesday, Oct. 5th, 2022 at 6:05 p.m. EST | 3 min read</div>"),
     "dated 5 October 2022, 6:05 pm EST"),
    (article('<meta name="date.issued" content="1987-04-20">'), "published 20 April 1987"),  # a newspaper's archive
    (article(beside="<span>Published on: October 5, 2022</span>"), "published 5 October 2022"),
])
def test_a_date_the_page_states_is_read_with_its_time(page, says):
    assert page_date(page, "https://paper.org/hikers") == says


@pytest.mark.parametrize("page", [
    article(),
    article(beside="<p>Copyright 2022 The Paper. The peak was first climbed on 5 October 1961.</p>"),  # dates in text
    article(beside="<div>05/06/2012</div>"),  # 5 June or May 6
    article(beside="<div>Updated 5 October 2022</div>"),
    article(beside="<div>Last updated</div><div>5 October 2022</div>"),
    article(beside="<div>31 February 2022</div>"),
    article(beside="<div>Published January 28, 1913</div>"),  # the novel the page is about
    article('<meta property="article:published_time" content="2999-01-01T10:00:00Z">'),
    article('<meta property="article:modified_time" content="2022-10-05T10:00:00Z">'),
    article(ld('{"@type": "WebPage", "comment": [{"@type": "Comment", "datePublished": "2022-10-05"}]}')),
    article(ld('{"@type": "VideoObject", "datePublished": "2022-10-05"}') + ld("{broken")),
    "<title>News</title><h1>News</h1><div>5 October 2022</div><p>One item</p>",  # a list: the date of its first item
    "",
])
def test_nothing_is_guessed(page):
    assert page_date(page, "https://paper.org/2022/10/05/hikers") == ""


def test_wikipedia_gives_the_day_an_article_was_first_made_which_says_nothing():
    page = article(ld('{"@type": "Article", "datePublished": "2001-11-14T10:00:00Z"}'))
    assert page_date(page, "https://en.wikipedia.org/wiki/Peak") == "" != page_date(page, "https://paper.org/peak")


def test_a_plain_text_copy_is_read_the_same_way():
    text = "Press Information Bureau\n08-June-2012 20:45 IST\n\nNew Hostels Inaugurated at IIT Delhi\nTwo new hostels ..."
    assert text_date(text, "New Hostels Inaugurated at IIT Delhi") == "dated 8 June 2012, 20:45 IST"
    assert text_date("New hostels opened today.", "New Hostels Inaugurated at IIT Delhi") == ""


def test_the_date_goes_with_the_passage_and_its_facts_to_the_model_and_the_answer_check(ctx):
    """The press release says "today" and its cleaned text has no date: the label is the only place left."""
    url = "https://www.pib.gov.in/newsite/PrintRelease.aspx?relid=84795"
    text, title, dated = html_to_page(PIB, url)
    assert "2012" not in text and dated == "dated 8 June 2012, 20:45 IST"
    doc = Document(url=url, title=title, text=text, dated=dated)
    passages = split_passages(doc, 60)
    assert {p.dated for p in passages} == {dated} and all("2012" not in p.text for p in passages)
    assert source_label(passages[0]) == "(from New Hostels Inaugurated at IIT Delhi; dated 8 June 2012, 20:45 IST)"

    passages[0].id = "P1"
    shown = Shown()
    shown.passages["P1"], shown.docs[url], shown.unit["P1"] = passages[0], doc, "R1"
    n = next(i for i in range(1, 6) if "today" in passages[0].text.split(".")[i - 1])
    keep_facts(ctx, [RoundSentenceFact(id="F1", sentences=[f"P1.{n}"])], shown, {})
    [claim] = ctx.claims.values()
    assert claim.dated == dated and "2012" not in claim.quote  # the quote stays the page's own words
    assert f"{claim.domain}; {dated}]" in facts_text(ctx)  # the next round
    assert dated in _source_text(claim)  # HHEM: 0.91 for "inaugurated on 8 June 2012" with it, 0.04 without


def test_a_page_without_a_date_is_labelled_as_before():
    [passage] = split_passages(Document(url="https://a.org", title="A", text="One line of text."), 60)
    assert source_label(passage) == "(from A)"
    assert _source_text(VerifiedClaim(claim="q", quote="q", url="https://a.org", title="A")) == "(A) q"

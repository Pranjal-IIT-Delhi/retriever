"""Why cleaning lost an answer the raw HTML holds (evals/cleaning_loss.py), offline on small pages."""

import importlib.util
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parents[2] / "evals"


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("cleaning_loss", EVALS / "cleaning_loss.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROSE = " ".join(f"Sentence {i} of the article is about the goalkeeper and her long career in the game." for i in range(12))


def page(body: str, head: str = "") -> str:
    return f"<html><head><title>Profile</title>{head}</head><body><article><p>{PROSE}</p>{body}</article></body></html>"


def test_the_holder_is_the_smallest_element_stating_the_answer():
    cl = load()
    tree = cl.parse(page('<p>They married on <time datetime="2018-06-01">June 1, 2018</time> in Hawaii.</p>'))
    [el] = cl.holders(tree, ["June 1, 2018"])
    assert el.tag == "time"
    assert [d["tag"] for d in map(cl.describe, cl.chain(el))][:3] == ["time", "p", "article"]


def test_an_answer_split_over_tags_is_held_by_their_parent():
    cl = load()
    [el] = cl.holders(cl.parse(page("<p>Born <b>7</b> January 1978.</p>")), ["7 January"])
    assert el.tag == "p"


def test_flags_name_what_trafilatura_removes():
    cl = load()
    tree = cl.parse(page('<p>They married on <time>June 1, 2018</time>.</p>'))
    [el] = cl.holders(tree, ["June 1, 2018"])
    f = cl.flags(el, cl.discard_matches(tree))
    assert f["removed_tags"] == ["time"] and not f["hidden"] and not f["in_head_or_title"]


def test_flags_mark_hidden_head_and_option_text_as_the_audit_sees_it():
    cl = load()
    hidden = cl.parse(page('<div style="display: none"><p>Raúl Borrás was minister.</p></div>'))
    [el] = cl.holders(hidden, ["Raúl Borrás"])
    assert cl.flags(el, {})["hidden"]
    titled = cl.parse(page("", head='<meta name="x"><title>Emilio Palma, born 7 January 1978</title>'))
    [el] = cl.holders(titled, ["7 January"])
    assert cl.flags(el, {})["in_head_or_title"]
    option = cl.parse(page("<select><option>Vince, episode seven</option></select>"))
    [el] = cl.holders(option, ["Vince"])
    assert cl.flags(el, {})["in_option"]


def test_flags_see_a_caption_class_a_discard_class_and_link_text():
    cl = load()
    tree = cl.parse(page('<div class="photo-caption">Raúl Borrás in 1984.</div>'
                         '<div class="sidebar"><a href="/a">Raúl Alfonsín</a></div>'))
    [cap] = cl.holders(tree, ["Raúl Borrás"])
    matches = cl.discard_matches(tree)
    assert cl.flags(cap, matches)["caption_class"]
    assert "DISCARD_IMAGE_ELEMENTS" in cl.flags(cap, matches)["discard_xpaths"]
    [linked] = cl.holders(tree, ["Raúl Alfonsín"])
    f = cl.flags(linked, matches)
    assert f["link_share"] == 1.0 and "OVERALL_DISCARD_XPATH" in f["discard_xpaths"]


def test_re_extraction_reports_each_variant():
    cl = load()
    kept = cl.survival(page("<p>Briana Scurry married Chryssa Zizos on June 1, 2018, in a small ceremony.</p>"),
                       "https://example.org/p", ["June 1, 2018"])
    assert set(kept) == {"today", "include_images", "favor_recall", "both", "fast"}
    assert all(v["states"] and v["chars"] > 0 for v in kept.values())
    lost = cl.survival(page("<p>Briana Scurry married Chryssa Zizos on <time>June 1, 2018</time>, in a small ceremony.</p>"),
                       "https://example.org/p", ["June 1, 2018"])
    assert not lost["today"]["states"] and lost["today"]["chars"] > 0  # <time> deleted with its text


def test_lost_pages_reads_the_raw_html_beside_a_fixture(tmp_path):
    import gzip
    import json

    cl = load()
    url = "https://example.org/p"
    fixture = {"id": "q1", "question": "When?", "expected": ["June 1, 2018"], "searches": {},
               "pages": {url: {"url": url, "title": "P", "text": PROSE}}}
    (tmp_path / "q1.json").write_text(json.dumps(fixture))
    with gzip.open(tmp_path / "q1.raw.json.gz", "wt", encoding="utf-8") as fh:
        json.dump({url: page("<p>On <time>June 1, 2018</time>.</p>")}, fh)
    [(f, u, html)] = cl.lost_pages(tmp_path)
    assert f["id"] == "q1" and u == url and "<time>" in html
    row = cl.examine(f, u, html)
    assert row["holders"][0]["flags"]["removed_tags"] == ["time"]
    assert "q1: https://example.org/p" in cl.report([row])

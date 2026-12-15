"""Why cleaning lost an answer that a saved page's HTML holds (offline, on saved discovery fixtures).

    uv run python evals/cleaning_loss.py evals/fixtures/simpleqa-cloud

For every page that `discovery_fixtures.py audit` lists under "answer lost in cleaning" (the raw
HTML states the answer, the text kept does not), it prints:

- the smallest elements whose text states the answer (none of their children does), each with its
  ancestors: tag, class, id, style, aria-hidden and hidden;
- what in that chain trafilatura removes (read from trafilatura's own lists, so they cannot drift):
  a tag it deletes with its text (`time`, `figure`, `aside`, ...), a match of its discard XPaths
  (boilerplate class or id tokens, hidden styles, teasers, "caption" classes), the share of link
  text in the nearest block, and whether the element sits in `<head>` or `<title>`, a hidden
  element or a `<select>` option, where the audit's `visible_text` finds it and a browser shows
  nothing (an audit artefact);
- whether the answer survives re-extraction with: today's options (retriever/fetch.py), images on,
  favor_recall, both, and fast (no comparison with readability and jusText).

The holders are found with the grader's own match (evals/answer_match.py), as the audit finds the
pages. Nothing here changes how pages are read.
"""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states

DROPPED = ("script", "style", "noscript", "template")  # what the audit's visible_text drops
HIDDEN_STYLES = ("display:none", "visibility:hidden")
BLOCKS = ("p", "li", "ul", "ol", "dl", "table", "div", "section", "article", "td", "tr")
# keyword arguments to trafilatura.extract on top of retriever/fetch.py's
VARIANTS = {
    "today": {},
    "include_images": {"include_images": True},
    "favor_recall": {"favor_recall": True},
    "both": {"include_images": True, "favor_recall": True},
    "fast": {"fast": True},
}


def parse(html: str):
    import lxml.html

    try:
        tree = lxml.html.fromstring(html)
    except Exception:  # empty or broken markup
        return None
    for bad in tree.xpath("|".join(f"//{t}" for t in DROPPED)):
        bad.drop_tree()
    return tree


def holders(tree, expected: list[str], aliases=None) -> list:
    """The smallest elements whose text states the answer: none of their child elements does."""
    import lxml.html

    out = []
    for el in tree.iter():
        if not isinstance(el.tag, str) or not states(el.text_content(), expected, aliases):
            continue
        if not any(isinstance(c.tag, str) and states(c.text_content(), expected, aliases) for c in el):
            out.append(el)
    return [el for el in out if isinstance(el, lxml.html.HtmlElement)]


def describe(el) -> dict:
    attrs = el.attrib
    return {"tag": el.tag, "class": attrs.get("class", ""), "id": attrs.get("id", ""), "style": attrs.get("style", ""),
            "aria_hidden": attrs.get("aria-hidden", ""), "hidden": "hidden" in attrs}


def chain(el) -> list:
    """The element and its ancestors, innermost first."""
    out = []
    while el is not None:
        out.append(el)
        el = el.getparent()
    return out


def is_hidden(el) -> bool:
    attrs = el.attrib
    style = attrs.get("style", "").replace(" ", "").lower()
    classes = attrs.get("class", "").lower().split()
    return ("hidden" in attrs or attrs.get("aria-hidden", "").lower() == "true"
            or any(s in style for s in HIDDEN_STYLES) or "hidden" in classes or "hide" in classes)


def link_share(el) -> float:
    """The share of the nearest block's text that is link text."""
    block = next((e for e in chain(el) if e.tag in BLOCKS), el)
    text = len(" ".join(block.text_content().split()))
    links = sum(len(" ".join(a.text_content().split())) for a in block.iter("a"))
    return links / text if text else 0.0


def discard_matches(tree) -> dict[str, set]:
    """The elements trafilatura's discard XPaths match, by list, on the page as parsed here (trafilatura
    renames some tags before it runs them: li to item, ul to list; the class and id tests are the same)."""
    from trafilatura import xpaths

    lists = {"OVERALL_DISCARD_XPATH": xpaths.OVERALL_DISCARD_XPATH, "TEASER_DISCARD_XPATH": xpaths.TEASER_DISCARD_XPATH,
             "DISCARD_IMAGE_ELEMENTS": xpaths.DISCARD_IMAGE_ELEMENTS, "PRECISION_DISCARD_XPATH": xpaths.PRECISION_DISCARD_XPATH}
    out = {}
    for name, exprs in lists.items():
        found = set()
        for expr in exprs:
            try:
                found.update(expr(tree))
            except Exception as exc:  # an expression that needs trafilatura's own tree: say so, check the rest
                print(f"{name} did not run on this page: {exc}", file=sys.stderr)
        out[name] = found
    return out


def flags(el, matches: dict[str, set]) -> dict:
    """What in the element's chain trafilatura removes, or makes the audit see what a browser hides."""
    from trafilatura.settings import MANUALLY_CLEANED

    elements = chain(el)
    tags = [e.tag for e in elements]
    return {
        "removed_tags": sorted({t for t in tags if t in MANUALLY_CLEANED}),
        "discard_xpaths": sorted(name for name, found in matches.items() if any(e in found for e in elements)),
        "caption_class": any("caption" in (e.attrib.get("class", "") + e.attrib.get("id", "")).lower() for e in elements),
        "link_share": round(link_share(el), 2),
        "in_head_or_title": "head" in tags or "title" in tags,
        "hidden": any(is_hidden(e) for e in elements),
        "in_option": "option" in tags or "select" in tags,
    }


def extract(html: str, url: str, **options) -> str:
    """retriever/fetch.py's extraction, with `options` on top."""
    import trafilatura

    base = {"include_tables": True, "include_comments": False, "include_links": False, "output_format": "txt"}
    return trafilatura.extract(html, url=url, **(base | options)) or ""


def survival(html: str, url: str, expected: list[str], aliases=None) -> dict[str, dict]:
    out = {}
    for name, options in VARIANTS.items():
        text = extract(html, url, **options)
        out[name] = {"states": states(text, expected, aliases), "chars": len(text)}
    return out


def lost_pages(folder: Path) -> list[tuple[dict, str, str]]:
    """(fixture, url, raw HTML) for each page whose HTML states the answer and whose text kept does not."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from discovery_fixtures import load_fixtures, visible_text

    out = []
    for f in load_fixtures(folder):
        raw_path = folder / f"{f['id']}.raw.json.gz"
        if not raw_path.exists():
            continue
        with gzip.open(raw_path, "rt", encoding="utf-8") as fh:
            raw = json.load(fh)
        for url, html in raw.items():
            text = (f["pages"].get(url) or {}).get("text", "")
            if states(visible_text(html), f["expected"], f.get("aliases")) and not states(text, f["expected"], f.get("aliases")):
                out.append((f, url, html))
    return out


def examine(fixture: dict, url: str, html: str, limit: int = 5) -> dict:
    expected, aliases = fixture["expected"], fixture.get("aliases")
    tree = parse(html)
    found = holders(tree, expected, aliases) if tree is not None else []
    matches = discard_matches(tree) if tree is not None else {}
    return {
        "id": fixture["id"], "url": url, "expected": expected, "holders_total": len(found),
        "holders": [{"text": " ".join(el.text_content().split())[:200], "chain": [describe(e) for e in chain(el)],
                     "flags": flags(el, matches)} for el in found[:limit]],
        "extraction": survival(html, url, expected, aliases),
    }


def _attrs(d: dict) -> str:
    parts = [d["tag"]] + [f"{k}={d[k]!r}" for k in ("class", "id", "style", "aria_hidden") if d[k]]
    return " ".join(parts + (["hidden"] if d["hidden"] else []))


def report(rows: list[dict]) -> str:
    lines = []
    for r in rows:
        lines.append(f"{r['id']}: {r['url']} (expected {r['expected']}; {r['holders_total']} elements state it)")
        for h in r["holders"]:
            lines.append(f"  text: {h['text']}")
            lines.append("  chain: " + " < ".join(_attrs(d) for d in h["chain"]))
            lines.append(f"  flags: {h['flags']}")
        ext = ", ".join(f"{k} {'kept' if v['states'] else 'lost'} ({v['chars']} chars)" for k, v in r["extraction"].items())
        lines.append(f"  re-extraction: {ext}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(report([examine(f, url, html) for f, url, html in lost_pages(args.folder)]))


if __name__ == "__main__":
    main()

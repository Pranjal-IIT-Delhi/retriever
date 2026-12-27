"""When a page says it was published, with the time when it gives one.

A page's text often says "today" or "on Friday" and leaves the day to a line beside its headline or to
its metadata, both of which cleaning drops: a press release on two hostels "inaugurated at IIT Delhi
today" reached the model without its "08-June-2012 20:45 IST" (2026-12-27; of 114 dated pages sampled
that day, the text kept the date of 11). Only a date the page states is taken, in this order:

- its schema.org metadata (JSON-LD): `datePublished` of the article or page itself;
- a <meta> tag that means the same (`article:published_time`, `citation_publication_date`, ...), or a
  <time> marked as the publication date;
- a line beside its headline that is a date and nothing more ("08-June-2012 20:45 IST").

The first two read "published 8 June 2012", the last "dated 8 June 2012" unless the line itself says
published. Nothing is guessed from the address, a copyright line or dates in the text (as htmldate does
when a page states none), a day and month that could be swapped (05/06/2012) is left out, and so is a
date a page says it was changed on. Wikipedia's is left out too: the day an article was first made.
"""

from __future__ import annotations

import html as html_lib
import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from .context import is_wikimedia

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
_MONTH = r"(?P<{0}>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|" \
         r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
_DATE = (r"(?:(?P<y1>\d{4})[-/.](?P<m1>\d{1,2})[-/.](?P<d1>\d{1,2})"
         r"|(?P<d2>\d{1,2})(?:st|nd|rd|th)?[\s./-]+" + _MONTH.format("m2") + r",?[\s./-]+(?P<y2>\d{4})"
         r"|" + _MONTH.format("m3") + r"\s+(?P<d3>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y3>\d{4}))")
_TIME = (r"(?P<h>\d{1,2})[:.](?P<min>\d{2})(?:[:.]\d{2})?\s*(?P<half>[ap]\.?m\.?)?"
         r"\s*\(?(?P<zone>(?:UTC|GMT)\s*[+-]\s*\d{1,2}(?::?\d{2})?|[A-Z]{2,4}T|UTC|GMT)?\)?")
_SAYS_PUBLISHED = r"(?:first\s+)?(?:published|posted|released|release\s+date|publication\s+date|date\s+published)"
_LINE = re.compile(
    rf"(?:(?P<says>{_SAYS_PUBLISHED})\s*(?:on|at)?\s*:?\s*|date\s*:\s*|on\s+)?"
    r"(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\.?,?\s+)?"
    rf"{_DATE}(?:\s*(?:,|\||at|-|–|—|·|•)?\s*{_TIME})?(?:\s*(?:\||·|•|by\b).{{0,60}})?", re.IGNORECASE)
_CHANGED = re.compile(r"\b(?:updated?|modified|revised|edited|reviewed|accessed|expires?|deadline)\b", re.IGNORECASE)

_JSON_LD = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL)
_PAGE_TYPES = re.compile(r"(?:Article|BlogPosting|Posting|Report|WebPage)$")
_META = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_TIME_TAG = re.compile(r"<time\b[^>]*>", re.IGNORECASE)
_ATTR = re.compile(r"([\w:.-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')")
_META_NAMES = {
    "article:published_time", "og:published_time", "og:article:published_time", "article:published", "datepublished",
    "publishdate", "publish-date", "publish_date", "published_time", "publication_date", "pubdate", "parsely-pub-date",
    "sailthru.date", "cxenseparse:recs:publishtime", "citation_publication_date", "citation_online_date",
    "dc.date.issued", "dcterms.issued", "dc.date.published", "article.published", "date.issued",
}
_NOT_TEXT = re.compile(r"<!--.*?-->|<(script|style|noscript|template|svg)\b.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
_INLINE_TAG = re.compile(r"</?(?:a|b|i|em|strong|small|sup|sub|font|u|abbr|mark|wbr)\b[^>]*>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")
_H1 = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
LINES_ABOVE, LINES_BELOW = 4, 8  # how near its headline a page's date line stands
FIRST_WEB_YEAR = 1990  # an older line beside a headline dates what the page is about ("Published January 28, 1813")


def _shown(year: int, month: int, day: int, time: str = "") -> str:
    """"8 June 2012, 20:45 IST"; "" for a day that does not exist or is still to come."""
    try:
        when = datetime(year, month, day, tzinfo=UTC)
    except ValueError:
        return ""
    if year < 1850 or when > datetime.now(UTC) + timedelta(days=1):
        return ""
    return f"{day} {MONTHS[month - 1]} {year}" + (f", {time}" if time else "")


def _from_line(line: str) -> tuple[str, bool]:
    """(the date, whether the line says "published") of a line that is a date and nothing more."""
    m = _LINE.fullmatch(" ".join(line.split()))
    if m is None:
        return "", False
    g = m.groupdict()
    year = int(g["y1"] or g["y2"] or g["y3"])
    name = g["m2"] or g["m3"]
    month = int(g["m1"]) if g["m1"] else next(i for i, full in enumerate(MONTHS, 1) if full[:3].lower() == name[:3].lower())
    time = ""
    if g["h"] and int(g["h"]) < 24 and int(g["min"]) < 60:
        half = f" {g['half'][0].lower()}m" if g["half"] else ""
        time = f"{int(g['h']) if half else g['h'].zfill(2)}:{g['min']}{half}" + (f" {g['zone'].upper()}" if g["zone"] else "")
    return _shown(year, month, int(g["d1"] or g["d2"] or g["d3"]), time), bool(g["says"])


def _from_value(value: Any) -> str:
    """The date of a metadata value: "2012-06-08T20:45:00+05:30", "2012/06/08", "June 8, 2012". A time of
    exactly midnight is a date written as a time, and is left out."""
    text = str(value or "").strip()
    try:
        when = datetime.fromisoformat(text)
    except ValueError:
        return _from_line(text)[0]
    time = ""
    if len(text) > 10 and (when.hour or when.minute or when.second):
        time = f"{when:%H:%M}"
        if when.tzinfo is not None:
            offset = when.strftime("%z")
            time += " UTC" + ("" if offset[1:5] == "0000" else f"{offset[:3]}:{offset[3:5]}")
    return _shown(when.year, when.month, when.day, time)


def _from_json_ld(page: str) -> str:
    for block in _JSON_LD.findall(page):
        try:
            queue = [json.loads(block.strip(), strict=False)]
        except ValueError:
            continue
        while queue:
            item = queue.pop(0)
            if isinstance(item, list):
                queue += item
            elif isinstance(item, dict):
                types = item.get("@type", [])
                if any(isinstance(t, str) and _PAGE_TYPES.search(t) for t in (types if isinstance(types, list) else [types])):
                    found = _from_value(item.get("datePublished"))
                    if found:
                        return found
                # not into the rest: comments, videos and lists of other articles have dates of their own
                queue += [item[k] for k in ("@graph", "mainEntity", "mainEntityOfPage") if k in item]
    return ""


def _attributes(tag: str) -> dict[str, str]:
    return {name.lower(): html_lib.unescape(a or b) for name, a, b in _ATTR.findall(tag)}


def _from_tags(page: str) -> str:
    for tag in _META.findall(page):
        a = _attributes(tag)
        if any(a.get(k, "").lower() in _META_NAMES for k in ("property", "name", "itemprop")):
            found = _from_value(a.get("content"))
            if found:
                return found
    for tag in _TIME_TAG.findall(page):
        if "datepublished" in _attributes(tag).get("itemprop", "").lower() or re.search(r"\spubdate\b", tag, re.IGNORECASE):
            found = _from_value(_attributes(tag).get("datetime"))
            if found:
                return found
    return ""


def _plain(fragment: str) -> str:
    return " ".join(html_lib.unescape(_TAG.sub(" ", fragment)).split())


def _words(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def beside_headline(lines: list[str], headlines: list[str]) -> str:
    """"dated 8 June 2012, 20:45 IST" from the line nearest a headline that is a date and nothing more.
    A headline has at least 3 words: "News" heads a list, whose dates are its items'."""
    lines = [" ".join(line.split()) for line in lines]
    lines = [line for line in lines if line]
    names = [w for w in map(_words, headlines) if len(w.split()) >= 3]
    for i, line in enumerate(lines):
        here = _words(line)
        if len(here.split()) < 3 or not any(name == here or name.startswith(here + " ") for name in names):
            continue
        near = sorted(range(max(0, i - LINES_ABOVE), min(len(lines), i + LINES_BELOW + 1)), key=lambda n: abs(n - i))
        for n in near:
            found, says = _from_line(lines[n])
            if found and int(re.search(r"\d{4}", found)[0]) >= FIRST_WEB_YEAR and not (n and _CHANGED.search(lines[n - 1]) and len(lines[n - 1].split()) <= 4):
                return f"{'published' if says else 'dated'} {found}"
    return ""


def page_date(page: str, url: str = "") -> str:
    """When an HTML page says it was published: "published 18 March 2024, 09:30 UTC+05:30",
    "dated 8 June 2012, 20:45 IST", or "" when it does not say."""
    if is_wikimedia(url):
        return ""
    found = _from_json_ld(page) or _from_tags(page)
    if found:
        return f"published {found}"
    body = _INLINE_TAG.sub("", _NOT_TEXT.sub("\n", page[:1_000_000]))
    title = _TITLE.search(body)
    headlines = [_plain(h) for h in _H1.findall(body)] + ([_plain(title.group(1))] if title else [])
    return beside_headline(html_lib.unescape(_TAG.sub("\n", body)).split("\n"), headlines)


def text_date(text: str, title: str, url: str = "") -> str:
    """The same for a page that came as plain text (a search provider's or a reader's copy)."""
    return "" if is_wikimedia(url) else beside_headline(text[:20_000].split("\n"), [title])

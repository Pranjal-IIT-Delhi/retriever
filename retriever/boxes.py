"""Each question's box in the terminal: the question, the sites tried, what was picked, and the result.

Two kinds of box, drawn the same way:

* the live box, while a question runs: the question on one line, each step on one line, and the
  sites as they are tried. Every line is cut to the box's width (never wrapped), so the box keeps
  the same number of lines however long the question or the search terms are, and the terminal
  never has to wrap a line the live view did not count.
* the result box, once it ends (`result_box`): the question in full, the sites (one line each), the
  passage the ranker put first with its site, the expected answer with found or not, and the model's
  answer when the model is on, then one speed line from its timings (speed.py): search · read ·
  passages · what reading waited on. Its border and the mark in its foot say the outcome at a glance.

Nothing here changes what is searched, read or ranked: it shows the row evals/run_evals.py made
from the run, or the search-only report of a single question.
"""

from __future__ import annotations

import re
from urllib.parse import unquote, urlparse

from rich.columns import Columns
from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .pages import FINAL_STATES, grid_summary

BOX_WIDTH = 118  # at most: readable on a default 120-column Windows terminal, tidy on a wide one
LABEL = 10  # the left column: Question, Sources, Top pick, Expected, Answer
EXCERPT = 320  # characters of the picked passage shown

CARD_STYLES = {"read": "green", "used": "bold green", "blocked": "red", "downloading": "cyan", "reading": "cyan",
               "fallback": "cyan", "waiting": "dim", "duplicate": "dim", "short": "dim", "failed": "dim",
               "skipped": "dim", "not needed": "dim"}
CARD_ICONS = {"waiting": "○", "downloading": "↓", "reading": "◑", "fallback": "↻", "read": "✓", "used": "★",
              "blocked": "⛔", "duplicate": "=", "short": "…", "failed": "✗", "skipped": "·", "not needed": "·"}
SITE_CHARS = 30  # a longer site or file name is cut with …

# outcome -> (mark, style): the same marks as the report under the run (retriever.suites)
OUTCOME_MARKS = {"found": ("✓", "green"), "correct": ("✓", "green"), "not found": ("✗", "red"),
                 "incorrect": ("✗", "red"), "needs review": ("?", "yellow"), "no passages": ("–", "yellow"),
                 "no answer": ("–", "yellow"), "not graded": ("·", "cyan"), "failed": ("!", "bold red")}


def box_width(console_width: int) -> int:
    return max(40, min(console_width, BOX_WIDTH))


def chars_label(chars: int) -> str:
    """60k chars, but 286 chars: a tiny page must not look like a real one rounded down to 0k."""
    return f"{chars // 1000}k chars" if chars >= 1000 else f"{chars} chars"


def site_of(url: str) -> str:
    """en.wikipedia.org for a web page, the file's name for a file of the user's folders."""
    parsed = urlparse(url)
    if parsed.scheme == "file":
        return unquote(parsed.path).rstrip("/").rsplit("/", 1)[-1] or url
    return parsed.netloc.removeprefix("www.") or url


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def card_line(card: dict) -> Text:
    """One site on one line: mark, site, and its size or what stopped it ("⛔ jstor.org  HTTP 403")."""
    state = card["state"]
    if state in ("blocked", "duplicate", "short", "failed", "fallback", "skipped"):
        detail = card.get("note") or state
    elif card.get("chars"):
        detail = chars_label(card["chars"]).removesuffix(" chars") if card["chars"] >= 1000 else chars_label(card["chars"])
    else:
        detail = state
    detail = _cut(" ".join(str(detail).split()), 26)
    return Text.assemble((f"{CARD_ICONS.get(state, ' ')} {_cut(card['site'], SITE_CHARS)}", CARD_STYLES.get(state, "")),
                         ("  " + detail, "dim"), no_wrap=True, overflow="ellipsis")


def site_cards(cards: list[dict]) -> Columns:
    """The sites in columns, as many as fit the width, one line each."""
    return Columns([card_line(c) for c in cards], padding=(0, 3), column_first=False)


LEGEND = (("used", "★ gave a passage"), ("read", "✓ read"), ("blocked", "⛔ blocked"), ("not needed", "· not needed"),
          ("short", "… too short"), ("duplicate", "= same page"), ("failed", "✗ failed"))


def legend(cards: list[dict]) -> str:
    seen = {c["state"] for c in cards}
    return "   ".join(words for state, words in LEGEND if state in seen)


def sources_part(grids: dict[str, dict]) -> list[RenderableType]:
    """Each grid of sites: a line that sums it up, then its sites. A run of one search (search only,
    or one round) shows no round name."""
    parts: list[RenderableType] = []
    for name, grid in grids.items():
        cards = grid["cards"]
        done = all(c["state"] in FINAL_STATES for c in cards)
        head = grid_summary(cards) if done else f"reading pages ({sum(c['state'] in FINAL_STATES for c in cards)} of {len(cards)} done)"
        if len(grids) > 1:
            head = f"{name} · {head}"
        line = Text(head, style="bold" if done else "cyan")
        if done and (key := legend(cards)):
            line.append(f"    {key}", style="dim")
        parts += [line, site_cards(cards)]
    return parts


def _labelled(rows: list[tuple[str, RenderableType | None]]) -> Table:
    """Label on the left (dim), content on the right; a None row is a blank line between sections."""
    table = Table.grid(padding=(0, 1))
    table.add_column(width=LABEL, no_wrap=True, style="dim")
    table.add_column(ratio=1)
    for label, content in rows:
        if content is None:
            table.add_row("", "")
        else:
            table.add_row(label, content)
    return table


def _box(body: RenderableType, *, title: str, foot: Text | str = "", style: str = "cyan", width: int = BOX_WIDTH) -> Panel:
    return Panel(body, title=Text(title, style="dim") if title else None, title_align="left",
                 subtitle=foot if isinstance(foot, Text) else (Text(foot, style="dim") if foot else None),
                 subtitle_align="right", border_style=style, padding=(0, 1), width=width)


# --- while a question runs ----------------------------------------------------------------------


def step_line(icon: str, label: str, detail: str, state: str) -> Text:
    """One step of the plan on one line, cut to the width: never wrapped, so a long question or a
    long list of search terms cannot change how many lines the live box takes."""
    styles = {"done": "green", "nothing": "yellow", "error": "red", "skipped": "dim", "waiting": "dim"}
    return Text.assemble((icon + " ", styles.get(state, "cyan")), (label, "bold" if state not in styles else ""),
                         ("  " + detail if detail else "", "dim"), no_wrap=True, overflow="ellipsis")


def live_box(question: str, steps: list[Text], grids: dict[str, dict], *, label: str = "", seconds: int | None = None,
             width: int = BOX_WIDTH) -> Panel:
    """A running question: the question and each step on one line, then the sites tried so far."""
    parts: list[RenderableType] = [Text(question, style="bold", no_wrap=True, overflow="ellipsis"), *steps]
    parts += sources_part(grids)
    if len(parts) == 1:
        parts.append(Text("searching…", style="dim"))
    return _box(Group(*parts), title=label, foot=f"{seconds} s" if seconds is not None else "", width=width)


# --- once it ends -------------------------------------------------------------------------------


def _values(row: dict) -> list[str]:
    return [v for v in [*(row.get("expected") or []), *(row.get("aliases") or [])] if v]


def _match(text: str, values: list[str]) -> re.Match | None:
    """The first place `text` states one of the values, as a whole word or number."""
    best = None
    for v in values:
        m = re.search(rf"(?<![\w]){re.escape(v)}(?![\w]|[.,]\d)", text, re.IGNORECASE)
        if m and (best is None or m.start() < best.start()):
            best = m
    return best


def excerpt(text: str, values: list[str] = (), limit: int = EXCERPT) -> Text:
    """The passage, cut to about `limit` characters around the expected value when it holds it,
    with the value highlighted, in quotes."""
    text = " ".join(text.split())
    m = _match(text, list(values)) if values else None
    start = 0
    if m and m.end() > limit - 20:  # the value would be cut off: start a little before it
        start = max(0, m.start() - limit // 3)
        start = text.find(" ", start) + 1 if text.find(" ", start) != -1 else start
    end = min(len(text), start + limit)
    if end < len(text):
        cut = text.rfind(" ", start, end)
        end = cut if cut > start + limit // 2 else end
    piece = text[start:end]
    shown = Text("“" + ("…" if start else ""), style="italic")
    offset = len(shown.plain)
    shown.append(piece, style="italic")
    shown.append(("…" if end < len(text) else "") + "”", style="italic")
    for v in values if m else ():
        for hit in re.finditer(rf"(?<![\w]){re.escape(v)}(?![\w]|[.,]\d)", piece, re.IGNORECASE):
            shown.stylize("bold black on yellow", offset + hit.start(), offset + hit.end())
    return shown


def page_title(title: str, url: str) -> str:
    """The page's title when it adds to its site: a file's title loses the "(folder/file.md)" after it,
    and a title that is only the file's path is left out."""
    site = site_of(url)
    title = re.sub(rf"\s*\([^()]*{re.escape(site)}\)$", "", title.strip()) if site else title.strip()
    return "" if not title or title.endswith(site) else title


def passage_part(passage: dict, total: int, values: list[str], *, why: str = "") -> Group:
    """'passage 1 of 8 · history.html', then the passage."""
    head = Text.assemble((f"passage {passage['n']} of {total}", "bold"), (" · ", "dim"),
                         (site_of(passage.get("url", "")), "cyan"))
    if title := page_title(passage.get("title", ""), passage.get("url", "")):
        head.append(f"  {_cut(title, 70)}", style="dim")
    if why:
        head.append(f"  {why}", style="dim")
    return Group(head, excerpt(passage.get("text", ""), values))


def outcome_mark(name: str) -> tuple[str, str]:
    return OUTCOME_MARKS.get(name, ("·", ""))


def foot_text(name: str, seconds) -> Text:
    mark, style = outcome_mark(name)
    foot = Text.assemble((f"{mark} {name}" if mark != "·" else name, style))
    if seconds is not None:
        foot.append(f" · {seconds} s", style="dim")
    return foot


def result_box(row: dict, grids: dict[str, dict], *, label: str = "", outcome: str | None = None,
               width: int = BOX_WIDTH) -> Panel:
    """A finished question (a row of evals/run_evals.py): the question, the sites, what was picked,
    the expected answer and whether it was found, and the model's answer when the model ran."""
    from_row = outcome or "not graded"
    mark, style = outcome_mark(from_row)
    values = _values(row)
    rows: list[tuple[str, RenderableType | None]] = [("Question", Text(row.get("question", ""), style="bold"))]
    if grids:
        rows += [("", None), ("Sources", Group(*sources_part(grids)))]
    if "error" in row:
        rows += [("", None), ("Error", Text(str(row["error"]), style="red"))]
    elif row.get("search_only"):
        rows += [("", None), *_search_rows(row, values)]
    else:
        rows += [("", None), *_answer_rows(row, values)]
    if "error" not in row:
        rows += [("", None), ("Expected", _expected(row, from_row, mark, style))]
    if line := speed_of(row):
        rows += [("Speed", Text(line, style="dim"))]
    stats = _stats(row)
    foot = foot_text(from_row, row.get("seconds"))
    if stats:
        foot = Text.assemble((stats + " · ", "dim"), foot)
    return _box(_labelled(rows), title=label, foot=foot, style=_border(from_row), width=width)


def speed_of(row: dict) -> str:
    """The row's speed line (speed.py): search · read · passages · what reading waited on."""
    from .config import Settings
    from .speed import speed_line

    budget = row.get("page_budget_seconds") or Settings.model_fields["page_budget_seconds"].default
    return speed_line(row.get("timings") or [], budget)


def _border(outcome: str) -> str:
    return {"found": "green", "correct": "green", "not found": "red", "incorrect": "red", "failed": "red",
            "needs review": "yellow", "no passages": "yellow", "no answer": "yellow"}.get(outcome, "cyan")


def _search_rows(row: dict, values: list[str]) -> list[tuple[str, RenderableType]]:
    passages = row.get("top_passages") or []
    total = row.get("passages", len(passages))
    if not passages:
        return [("Top pick", Text("nothing relevant was found", style="yellow"))]
    out: list[tuple[str, RenderableType]] = [("Top pick", passage_part(passages[0], total, values))]
    found_in = row.get("found_in")
    if found_in and found_in != passages[0]["n"]:
        stating = next((p for p in passages if p["n"] == found_in), None)
        if stating is not None:
            out += [("", Text("")), ("States it", passage_part(stating, total, values))]
    return out


def _answer_rows(row: dict, values: list[str]) -> list[tuple[str, RenderableType]]:
    answer = (row.get("short_answer") or "").strip()
    out: list[tuple[str, RenderableType]] = [
        ("Answer", Text(answer, style="bold") if row.get("answered") and answer else Text("no answer", style="yellow"))]
    for q in (row.get("answer_quotes") or [])[:2]:
        head = Text(site_of(q.get("url", "")), style="cyan")
        out.append(("From", Group(head, excerpt(q.get("quote", ""), values, limit=240))))
    return out


def _expected(row: dict, outcome: str, mark: str, style: str) -> Text:
    expected = row.get("expected") or []
    if not expected:
        return Text("none in this set: a person reads the answer", style="dim")
    shown = Text(" · ".join(_cut(str(e), 60) for e in expected[:3]), style="bold")
    if len(expected) > 3:
        shown.append(f" (+{len(expected) - 3} more)", style="dim")
    words = {"found": f"found in passage {row.get('found_in')}",
             "not found": f"not in any of the {row.get('passages', 0)} passages",
             "no passages": "no passages to look in"}.get(outcome, outcome)
    shown.append(f"    {mark} {words}", style=style)
    return shown


def token_split(input_tokens: float, fixed: float, output_tokens: float, reasoning: float = 0) -> str:
    """Tokens kept apart as they are billed: the question's own input, with the fixed system prompt
    and schema (the same on every call, so servers can cache it) in brackets, and the answer's
    output, with the hidden reasoning in brackets. Output costs several times more than input."""
    text = f"{input_tokens:,.0f} in"
    if fixed:
        text += f" (+{fixed:,.0f} cached)"
    text += f" · {output_tokens:,.0f} out"
    if reasoning:
        text += f" (+{reasoning:,.0f} reasoning)"
    return text


def stats_tokens(stats) -> tuple[int, int, int, int]:
    """token_split's four numbers from a RunStats."""
    reasoning = min(stats.reasoning_tokens, stats.completion_tokens)
    return stats.input_used, stats.instruction_tokens, stats.completion_tokens - reasoning, reasoning


def row_tokens(row: dict) -> tuple[int, int, int, int] | None:
    """token_split's four numbers for a row of evals/run_evals.py, None when it has no count."""
    output = row.get("output_tokens")
    if output is None:
        return None
    reasoning = min(row.get("reasoning_tokens", 0) or 0, output)
    return row.get("input_tokens", 0) or 0, row.get("instruction_tokens", 0) or 0, output - reasoning, reasoning


def _count(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else ("es" if word.endswith("h") else "s"))


def _stats(row: dict) -> str:
    if "error" in row:
        return ""
    if row.get("search_only"):
        return " · ".join(_count(row.get(key, 0), word) for key, word in
                          (("passages", "passage"), ("pages_read", "page"), ("searches", "search")))
    parts = []
    if (split := row_tokens(row)) is not None:
        parts.append(token_split(*split))
    elif row.get("tokens") is not None:
        parts.append(f"{row['tokens']:,} tokens")
    if row.get("llm_calls") is not None:
        parts.append(f"{row['llm_calls']} model calls")
    return " · ".join(parts)


def line_box(question: str, grids: dict[str, dict], line: str, *, label: str = "", ok: bool = True,
             seconds: int | None = None, width: int = BOX_WIDTH) -> Panel:
    """A finished question with only a result line (a script that has no row to show)."""
    rows: list[tuple[str, RenderableType | None]] = [("Question", Text(question, style="bold"))]
    if grids:
        rows += [("", None), ("Sources", Group(*sources_part(grids)))]
    rows += [("", None), ("Result", Text(line, style="green" if ok else "bold red"))]
    return _box(_labelled(rows), title=label, foot=f"{seconds} s" if seconds is not None else "",
                style="green" if ok else "red", width=width)


def passages_box(question: str, passages: list, grids: dict[str, dict], *, width: int = BOX_WIDTH,
                 seconds: float | None = None, searches: int = 0) -> Panel:
    """A single search-only question (the console with mock_llm on): the top passage in full, the
    others one line each."""
    rows: list[tuple[str, RenderableType | None]] = [("Question", Text(question, style="bold"))]
    if grids:
        rows += [("", None), ("Sources", Group(*sources_part(grids)))]
    rows.append(("", None))
    if not passages:
        rows.append(("Top pick", Text("nothing relevant was found", style="yellow")))
    else:
        top = {"n": 1, "text": passages[0].text, "url": passages[0].url, "title": passages[0].title}
        rows.append(("Top pick", passage_part(top, len(passages), [])))
        others = []
        for n, p in enumerate(passages[1:], 2):
            others.append(Text.assemble((f"{n}. ", "dim"), (_cut(site_of(p.url), 24), "cyan"), ("  ", ""),
                                        (" ".join(p.text.split()), "dim"), no_wrap=True, overflow="ellipsis"))
        if others:
            rows += [("", None), ("Next", Group(*others))]
    foot = Text(f"{len(passages)} passages · {searches} searches"
                + (f" · {seconds:.0f} s" if seconds is not None else "") + " · search only, no model called", style="dim")
    return _box(_labelled(rows), title="", foot=foot, style="green" if passages else "yellow", width=width)


__all__ = ["BOX_WIDTH", "box_width", "card_line", "excerpt", "line_box", "live_box", "passages_box", "result_box",
           "site_cards", "site_of", "sources_part", "step_line"]

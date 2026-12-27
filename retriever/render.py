"""Render an answer as Markdown.

Layout, top to bottom: the direct answer, then the blocks the writer chose, then collapsed
extras (details, terms, evidence). Every statement carries numbered citations; each number
links to the source page with a text fragment (`#:~:text=`) so supporting browsers scroll to
and highlight the exact quote. PDF citations link to the page number instead.
An item backed by a single website is marked "(1 source)". A fact stated by several sites
keeps one number; the evidence list shows its other sources.
"""

from __future__ import annotations

import html
from urllib.parse import quote as urlquote

from .models import AnswerDraft, Finding, Passage, RunStats, SourceRef, VerifiedClaim

FRAGMENT_MAX_WORDS = 8
NOT_FROM_SOURCES = "general definition, not from the sources"
NOT_FROM_SOURCES_MD = f"_({NOT_FROM_SOURCES})_"


def _encode(text: str) -> str:
    # Text fragments need '-', ',' and '&' escaped in addition to normal URL escaping.
    return urlquote(text, safe="").replace("-", "%2D")


def fragment_url(claim: VerifiedClaim | SourceRef) -> str:
    url = claim.url
    if claim.page is not None:
        return f"{url.split('#')[0]}#page={claim.page}"
    if url.startswith("file:"):
        return url  # browsers do not highlight text in local files; the line number is shown instead
    words = claim.quote.split()
    if not words:
        return url
    if len(words) <= FRAGMENT_MAX_WORDS:
        directive = "text=" + _encode(" ".join(words))
    else:
        directive = f"text={_encode(' '.join(words[:4]))},{_encode(' '.join(words[-4:]))}"
    if "#" in url:
        return f"{url}:~:{directive}"
    return f"{url}#:~:{directive}"


def _where(claim: VerifiedClaim | SourceRef) -> str:
    """Where the quote is: the site, or the file with its page or line; and the date its page gives."""
    if claim.page:
        return f"{claim.domain}, p. {claim.page}"
    if claim.line:
        return f"{claim.domain}, line {claim.line}"
    dated = getattr(claim, "dated", "")
    return f"{claim.domain}, {dated}" if dated else claim.domain


AGENT_CLAIM_MD = "agent's claim, not confirmed by the cited source"


def _score(score: float | None) -> str:
    return "" if score is None else f"; HHEM {score:.2f}"


def _esc_cell(text: str) -> str:
    return " ".join(text.replace("|", "\\|").split())


class _Citations:
    """Numbers claims in order of first use and renders citation links."""

    def __init__(self, claims: dict[str, VerifiedClaim], collapsible: bool = True, link_files: bool = True):
        self.claims = claims
        self.collapsible = collapsible
        self.link_files = link_files
        self.order: list[str] = []

    def link(self, text: str, claim: VerifiedClaim | SourceRef) -> str:
        if not self.link_files and claim.url.startswith("file:"):
            return text
        return f"[{text}]({fragment_url(claim)})"

    def number(self, cid: str) -> int:
        if cid not in self.order:
            self.order.append(cid)
        return self.order.index(cid) + 1

    def marks(self, ids: list[str]) -> str:
        ids = [c for c in ids if c in self.claims]
        if not ids:
            return ""
        links = "".join(self.link(f"[{self.number(c)}]", self.claims[c]) for c in ids)
        return f" {links}" + (" _(1 source)_" if self.single_source(ids) else "")

    def single_source(self, ids: list[str]) -> bool:
        return len({d for c in ids for d in self.claims[c].domains}) == 1

    def cited(self, item) -> str:
        """An answer statement's citation marks, then, when the answer check marked it so, that it
        is the agent's claim: its quotes were found but HHEM scored it below the threshold."""
        marks = self.marks(item.claims)
        return marks + self.agent_claim(item.support_score) if marks and item.support == "agent_claim" else marks

    def agent_claim(self, score: float | None) -> str:
        return f" _({AGENT_CLAIM_MD}{_score(score)})_"


CACHE_ASSUMED = "tokens assume you cache the prompt and schema where you host the model"


def _token_note(stats: RunStats) -> str:
    """Tokens used (total), then the fixed prompt and schema apart, not in that total: the system
    assumes you cache them where you host the model, and says so first. Input and output apart
    (output costs more), with the hidden reasoning inside the output."""
    note = (f"{CACHE_ASSUMED}: {stats.tokens_used:,} used ({stats.input_used:,} input + "
            f"{stats.completion_tokens:,} output")
    if stats.reasoning_tokens:
        note += f", {stats.reasoning_tokens:,} of them reasoning"
    note += f"); fixed prompt and schema, not in that total: {stats.instruction_tokens:,} input"
    if stats.cached_tokens:
        note += f" ({stats.cached_tokens:,} input read from the server's cache)"
    return note


def render_markdown(
    question: str,
    draft: AnswerDraft | None,
    claims: dict[str, VerifiedClaim],
    findings: list[Finding],
    stats: RunStats,
    collapsible: bool = True,
    link_files: bool = True,
    notices: list[str] | tuple[str, ...] = (),
    more_sites: list | tuple = (),
    remarks: list[str] | tuple[str, ...] = (),
    conflicts: list | tuple = (),
    external: list | tuple = (),
    follow_up: str = "",
) -> str:
    """`link_files=False` shows citations to local files without links, for viewers (such as the
    terminal) that refuse `file:` links. `notices` are fixed sentences shown above the answer
    (trust.py); with no answer they replace the general "no verified answer" sentence. `more_sites`
    (models.SiteRef) are sites the model pointed the reader to for what the answer lacks. `conflicts`
    (models.Conflict) are where your files and the web disagree, shown collapsed, both quotes side by side.
    `external` (models.ExternalAnswer) are the fallback model's answers, in their own labelled block. `remarks`
    are the model's notes about the sources, shown apart under the answer as its note: never cited.
    `follow_up` is a follow-up's line under the heading (how it was read, whether it was searched)."""
    if draft is None:
        cite = _Citations(claims, collapsible, link_files)
        return _render_no_answer(question, findings, stats, notices, more_sites, remarks,
                                 _conflicts(conflicts, claims, cite) + _external(external), follow_up)

    cite = _Citations(claims, collapsible, link_files)
    out: list[str] = [f"# {draft.title.strip() or question}", ""]
    if follow_up:
        out += [f"_{follow_up}_", ""]
    for notice in notices:
        out += [f"> **Note:** {notice}", ""]
    tldr_marks = cite.cited(draft.tldr)
    out += [f"> **{draft.tldr.text.strip()}**{tldr_marks}", ""]

    for name in draft.sections:
        out += _SECTION_RENDERERS[name](draft, cite)
    out += _conflicts(conflicts, claims, cite)
    out += _external(external)
    out += _remarks(remarks)
    out += _more_sites(more_sites)

    evidence = []
    for n, cid in enumerate(cite.order, 1):
        c = claims[cid]
        line = f"{n}. “{c.quote}” — {cite.link(c.title or c.domain, c)} ({_where(c)})"
        if c.also:
            line += " · also: " + ", ".join(cite.link(_where(ref), ref) for ref in c.also)
        evidence.append(line)
    out += _collapsible(_evidence_title(claims, cite.order), evidence, collapsible)
    out += ["", _stats_line(stats)]
    return "\n".join(out).rstrip() + "\n"


def _evidence_title(claims: dict[str, VerifiedClaim], order: list[str]) -> str:
    quotes = sum(1 + len(claims[c].also) for c in order)
    sites = {d for c in order for d in claims[c].domains}
    return f"Evidence: {_plural(quotes, 'quote')} from {_plural(len(sites), 'source')}"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _collapsible(title: str, lines: list[str], collapsible: bool) -> list[str]:
    if not lines:
        return []
    if collapsible:
        return ["<details>", f"<summary>{title}</summary>", "", *lines, "", "</details>", ""]
    return [f"## {title}", "", *lines, ""]


def _key_points(d: AnswerDraft, cite: _Citations) -> list[str]:
    lines = ["## Key points", ""]
    for kp in d.key_points:
        term = f"**{kp.term.strip()}**: " if kp.term.strip() else ""
        lines.append(f"- {term}{kp.text.strip()}{cite.cited(kp)}")
    return lines + [""]


def _numbers(d: AnswerDraft, cite: _Citations) -> list[str]:
    lines = ["## In numbers", "", "| | Value | As of | Source |", "|---|---|---|---|"]
    for n in d.numbers:
        value = f"**{_esc_cell(n.value)}** {_esc_cell(n.unit)}".strip()
        lines.append(f"| {_esc_cell(n.label)} | {value} | {_esc_cell(n.as_of) or '—'} |{cite.cited(n)} |")
    return lines + [""]


def _table(d: AnswerDraft, cite: _Citations) -> list[str]:
    t = d.table
    head = [_esc_cell(c) for c in t.columns] + ["Source"]
    lines = [f"## {t.title.strip() or 'Comparison'}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for row in t.rows:
        cells = [_esc_cell(c) for c in row.cells]
        lines.append("| " + " | ".join(cells) + f" |{cite.cited(row)} |")
    return lines + [""]


def _steps(d: AnswerDraft, cite: _Citations) -> list[str]:
    lines = ["## Steps", ""]
    lines += [f"{i}. {s.text.strip()}{cite.cited(s)}" for i, s in enumerate(d.steps, 1)]
    return lines + [""]


def _tradeoffs(d: AnswerDraft, cite: _Citations) -> list[str]:
    lines = ["## Trade-offs", ""]
    if d.tradeoffs.pros:
        lines += ["**For**", ""] + [f"- ✅ {p.text.strip()}{cite.cited(p)}" for p in d.tradeoffs.pros] + [""]
    if d.tradeoffs.cons:
        lines += ["**Against**", ""] + [f"- ⚠️ {c.text.strip()}{cite.cited(c)}" for c in d.tradeoffs.cons] + [""]
    return lines


def _example(d: AnswerDraft, cite: _Citations) -> list[str]:
    return ["## Example", "", f"{d.example.text.strip()}{cite.cited(d.example)}", ""]


def _caveats(d: AnswerDraft, cite: _Citations) -> list[str]:
    return ["## Keep in mind", ""] + [f"- {c.text.strip()}{cite.cited(c)}" for c in d.caveats] + [""]


def _details(d: AnswerDraft, cite: _Citations) -> list[str]:
    body = [f"- {x.text.strip()}{cite.cited(x)}" for x in d.details]
    return _collapsible("More detail", body, cite.collapsible)


def _glossary(d: AnswerDraft, cite: _Citations) -> list[str]:
    body = [
        f"- **{g.term.strip()}**: {g.definition.strip()}{cite.cited(g) or ' ' + NOT_FROM_SOURCES_MD}"
        for g in d.glossary
    ]
    return _collapsible("Terms used", body, cite.collapsible)


_SECTION_RENDERERS = {
    "key_points": _key_points,
    "numbers": _numbers,
    "table": _table,
    "steps": _steps,
    "tradeoffs": _tradeoffs,
    "example": _example,
    "caveats": _caveats,
    "details": _details,
    "glossary": _glossary,
}


def _stats_text(stats: RunStats) -> str:
    extracted = stats.claims_extracted
    dropped = stats.claims_quote_not_found + stats.claims_unsupported
    merged = f", {stats.claims_merged} repeats merged" if stats.claims_merged else ""
    checked = ""
    if stats.statements_checked and stats.answer_check.startswith("not checked"):
        notes = stats.answer_check.removeprefix("not checked").lstrip(", ")
        checked = " \u00b7 answer not checked against its sources" + (f" ({notes})" if notes else "")
    elif stats.statements_checked:
        checked = (
            f" \u00b7 {stats.statements_checked} answer statements checked ({stats.answer_check}),"
            f" {stats.statements_removed} removed"
        )
        if stats.statements_agent_claim:
            checked += f", {stats.statements_agent_claim} shown as the agent's claim"
    if stats.calculations:
        checked += f" \u00b7 {_plural(stats.calculations, 'number')} calculated by code"
    return (
        f"{stats.claims_verified} facts verified against their sources"
        f" ({dropped} of {extracted} extracted claims dropped{merged}){checked} \u00b7 {stats.searches} searches"
        f" \u00b7 {stats.pages_fetched} pages read \u00b7 {stats.llm_calls} model calls"
        f" \u00b7 {_token_note(stats)} \u00b7 {stats.seconds:.0f}s"
    )


def _stats_line(stats: RunStats) -> str:
    return f"<sub>{_stats_text(stats)}</sub>"


NO_ANSWER_TEXT = "None of the pages read contained a quote that could be checked against this question."


BLOCKED_SITE_TEXT = "we were blocked from reading this site; you can open it to read about it"
REMARKS_TITLE = "The agent's note on the sources"
REMARKS_TEXT = "not from the sources, not checked"


CONFLICTS_TITLE = "Your files and the web disagree"


def _external(answers) -> list[str]:
    """The fallback model's answers: a quoted block of their own, labelled, with no citation marks."""
    from .fallback import LABEL

    if not answers:
        return []
    models = ", ".join(dict.fromkeys(a.model for a in answers if a.model))
    lines = [f"> _{LABEL}{f' ({models})' if models else ''}:_", ">"]
    for a in answers:
        lines += [f"> **{a.question.strip()}**", *(f"> {line}" if line.strip() else ">" for line in a.text.splitlines()),
                  ">"]
    return [*lines[:-1], ""]


def _external_html(answers) -> str:
    from .fallback import LABEL

    if not answers:
        return ""
    models = ", ".join(dict.fromkeys(a.model for a in answers if a.model))
    items = "".join(f"<p><strong>{_e(a.question)}</strong><br>{_e(a.text)}</p>" for a in answers)
    suffix = f" ({_e(models)})" if models else ""
    return f"<div class=external><p class=unchecked>{_e(LABEL)}{suffix}:</p>{items}</div>"


def _source_name(claim: VerifiedClaim) -> str:
    if claim.url.startswith("file:"):
        where = f", page {claim.page}" if claim.page else f", line {claim.line}" if claim.line else ""
        return f"{claim.title or claim.url.rsplit('/', 1)[-1]}{where}"
    return claim.domain or claim.url


def _conflicts(conflicts, claims: dict[str, VerifiedClaim], cite: _Citations) -> list[str]:
    """Where a fact in your files and one on the web cannot both be true: collapsed, a table of the two
    quotes side by side, each linked to its source."""
    pairs = [c for c in conflicts if c.file_claim in claims and c.web_claim in claims]
    if not pairs:
        return []
    body = []
    for c in pairs:
        mine, web = claims[c.file_claim], claims[c.web_claim]
        body += [f"**{c.about}**" if c.about else "**They disagree:**", "", "| Your file | The web |", "|---|---|",
                 (f"| “{_esc_cell(mine.quote)}” ({cite.link(_esc_cell(_source_name(mine)), mine)}) "
                  f"| “{_esc_cell(web.quote)}” ({cite.link(_esc_cell(_source_name(web)), web)}) |"), ""]
    return _collapsible(f"{CONFLICTS_TITLE} ({len(pairs)})", body[:-1], cite.collapsible)


def _conflicts_html(conflicts, claims: dict[str, VerifiedClaim]) -> str:
    pairs = [c for c in conflicts if c.file_claim in claims and c.web_claim in claims]
    if not pairs:
        return ""
    rows = []
    for c in pairs:
        mine, web = claims[c.file_claim], claims[c.web_claim]
        cells = "".join(f"<td>“{_e(x.quote)}” (<a href=\"{_e(fragment_url(x))}\">{_e(_source_name(x))}</a>)</td>"
                        for x in (mine, web))
        about = f"<p><strong>{_e(c.about or 'They disagree:')}</strong></p>"
        rows.append(f"{about}<table class=conflict><tr><th>Your file</th><th>The web</th></tr><tr>{cells}</tr></table>")
    return f"<details><summary>{_e(CONFLICTS_TITLE)} ({len(pairs)})</summary>{''.join(rows)}</details>"


def _remarks(remarks) -> list[str]:
    """The model's notes about the sources, apart from the answer and with no citation marks."""
    if not remarks:
        return []
    return [f"**{REMARKS_TITLE}** ({REMARKS_TEXT}):", "", *(f"- {r}" for r in remarks), ""]


def _more_sites(sites) -> list[str]:
    """Sites to open for more, under the answer: a site that could not be read says so."""
    if not sites:
        return []
    lines = ["**Read more:**", ""]
    for site in sites:
        name = (site.title or site.url).replace("[", "(").replace("]", ")")
        lines.append(f"- [{name}]({site.url})" + (f" ({BLOCKED_SITE_TEXT})" if site.blocked else ""))
    return [*lines, ""]


def _render_no_answer(question: str, findings: list[Finding], stats: RunStats, notices=(), more_sites=(),
                      remarks=(), conflict_lines=(), follow_up: str = "") -> str:
    said = [f"> **{n}**" for n in notices] or [f"> **No verified answer.** {NO_ANSWER_TEXT}"]
    lines = [f"# {question}", "", *([f"_{follow_up}_", ""] if follow_up else []), *said, "", *conflict_lines, *_remarks(remarks), *_more_sites(more_sites),
             "## What was tried", ""]
    for f in findings:
        queries = "; ".join(f.queries) if f.queries else "no queries"
        lines.append(f"- {f.question} — {f.status.replace('_', ' ')} (searched: {queries})")
    lines += ["", _stats_line(stats)]
    return "\n".join(lines) + "\n"


SEARCH_ONLY_TEXT = ("Search only: the model was not called (mock_llm is on), so no answer was written. These are "
                    "the passages found for the question, best first.")
PASSAGE_CHARS = 400  # of each passage, shown on the search-only page


def _excerpt(text: str, limit: int = PASSAGE_CHARS) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def render_passages(question: str, passages: list[Passage], findings: list[Finding], stats: RunStats) -> str:
    """The page for a search-only run (`mock_llm`): the passages found, each with its source, and
    what was searched. Nothing on it was written or checked by a model."""
    lines = [f"# {question}", "", f"> **{SEARCH_ONLY_TEXT}**", ""]
    if passages:
        lines += ["## Passages found", ""]
        for n, p in enumerate(passages, 1):
            lines.append(f"{n}. “{_excerpt(p.text)}” — [{p.title or p.url}]({p.url})")
    else:
        lines += ["No passage was found."]
    lines += ["", "## What was searched", ""]
    for f in findings:
        queries = "; ".join(f.queries) if f.queries else "no queries"
        lines.append(f"- {f.question} — {len(f.pages_read)} pages read"
                     + (f", {f.note}" if f.note else "") + f" (searched: {queries})")
    lines += ["", (f"<sub>{stats.searches} searches \u00b7 {stats.pages_fetched} pages read \u00b7 "
                   f"{len(passages)} passages \u00b7 0 model calls \u00b7 {stats.seconds:.0f}s</sub>")]
    return "\n".join(lines) + "\n"


def render_passages_html(question: str, passages: list[Passage], stats: RunStats) -> str:
    items = "".join(f'<li>“{_e(_excerpt(p.text))}” <a href="{html.escape(p.url)}" target="_blank" '
                    f'rel="noopener noreferrer">{_e(p.title or p.url)}</a></li>' for p in passages)
    return (f"<h1>{_e(question)}</h1><p class=tldr><strong>{_e(SEARCH_ONLY_TEXT)}</strong></p>"
            f"<ol>{items}</ol><p class=stats>{stats.searches} searches · {stats.pages_fetched} pages read · "
            f"{len(passages)} passages · 0 model calls</p>")


# ---------------------------------------------------------------------------
# HTML (used by the local web interface). Built from the answer blocks directly;
# every piece of text is escaped.
# ---------------------------------------------------------------------------


class _HtmlCitations(_Citations):
    def agent_claim(self, score: float | None) -> str:
        return f'<span class="agent-claim">{html.escape(AGENT_CLAIM_MD + _score(score))}</span>'

    def marks(self, ids: list[str]) -> str:
        ids = [c for c in ids if c in self.claims]
        if not ids:
            return ""
        links = "".join(
            f'<a class="cite" href="{html.escape(fragment_url(self.claims[c]))}" target="_blank" rel="noopener noreferrer"'
            f' title="{html.escape(self.claims[c].domain)}: {html.escape(self.claims[c].quote[:160])}">{self.number(c)}</a>'
            for c in ids
        )
        single = self.single_source(ids)
        return f'<span class="cites">{links}</span>' + ('<span class="single">1 source</span>' if single else "")


def _e(text: str) -> str:
    return html.escape(" ".join(text.split()))


def _remarks_html(remarks) -> str:
    if not remarks:
        return ""
    items = "".join(f"<li>{_e(r)}</li>" for r in remarks)
    return (f"<div class=remarks><p><strong>{_e(REMARKS_TITLE)}</strong> "
            f"<span class=unchecked>({_e(REMARKS_TEXT)})</span></p><ul>{items}</ul></div>")


def render_html(
    question: str,
    draft: AnswerDraft | None,
    claims: dict[str, VerifiedClaim],
    findings: list[Finding],
    stats: RunStats,
    notices: list[str] | tuple[str, ...] = (),
    remarks: list[str] | tuple[str, ...] = (),
    conflicts: list | tuple = (),
    external: list | tuple = (),
    follow_up: str = "",
) -> str:
    read_as = f"<p class=muted><em>{_e(follow_up)}</em></p>" if follow_up else ""
    note = _conflicts_html(conflicts, claims) + _external_html(external) + _remarks_html(remarks)
    if draft is None:
        said = "".join(f"<p class=tldr><strong>{_e(n)}</strong></p>" for n in notices) or (
            f"<p class=tldr><strong>No verified answer.</strong> {_e(NO_ANSWER_TEXT)}</p>"
        )
        said += note
        tried = "".join(
            f"<li>{_e(f.question)} <span class=muted>({_e(f.status.replace('_', ' '))}; searched: "
            f"{_e('; '.join(f.queries) or 'nothing')})</span></li>"
            for f in findings
        )
        return (
            f"<h1>{_e(question)}</h1>{read_as}{said}<h2>What was tried</h2><ul>{tried}</ul>"
            f"<p class=stats>{_e(_stats_text(stats))}</p>"
        )

    cite = _HtmlCitations(claims)
    out = [f"<h1>{_e(draft.title or question)}</h1>{read_as}"]
    out += [f"<p class=notice><strong>Note:</strong> {_e(n)}</p>" for n in notices]
    tldr_marks = cite.cited(draft.tldr) if draft.tldr.claims else ""
    out.append(f"<p class=tldr><strong>{_e(draft.tldr.text)}</strong>{tldr_marks}</p>")

    for name in draft.sections:
        if name == "key_points":
            items = "".join(
                f"<li>{'<strong>' + _e(k.term) + '</strong>: ' if k.term.strip() else ''}{_e(k.text)}{cite.cited(k)}</li>"
                for k in draft.key_points
            )
            out.append(f"<h2>Key points</h2><ul>{items}</ul>")
        elif name == "numbers":
            rows = "".join(
                f"<tr><td>{_e(n.label)}</td><td><strong>{_e(n.value)}</strong> {_e(n.unit)}</td>"
                f"<td>{_e(n.as_of) or '&mdash;'}</td><td>{cite.cited(n)}</td></tr>"
                for n in draft.numbers
            )
            out.append(f"<h2>In numbers</h2><table><tr><th></th><th>Value</th><th>As of</th><th>Source</th></tr>{rows}</table>")
        elif name == "table" and draft.table:
            t = draft.table
            head = "".join(f"<th>{_e(c)}</th>" for c in t.columns) + "<th>Source</th>"
            rows = "".join(
                "<tr>" + "".join(f"<td>{_e(c)}</td>" for c in r.cells) + f"<td>{cite.cited(r)}</td></tr>" for r in t.rows
            )
            out.append(f"<h2>{_e(t.title or 'Comparison')}</h2><table><tr>{head}</tr>{rows}</table>")
        elif name == "steps":
            items = "".join(f"<li>{_e(s.text)}{cite.cited(s)}</li>" for s in draft.steps)
            out.append(f"<h2>Steps</h2><ol>{items}</ol>")
        elif name == "tradeoffs" and draft.tradeoffs:
            pros = "".join(f"<li>{_e(p.text)}{cite.cited(p)}</li>" for p in draft.tradeoffs.pros)
            cons = "".join(f"<li>{_e(c.text)}{cite.cited(c)}</li>" for c in draft.tradeoffs.cons)
            out.append(
                "<h2>Trade-offs</h2><div class=tradeoffs>"
                + (f"<div><h3>For</h3><ul class=pros>{pros}</ul></div>" if pros else "")
                + (f"<div><h3>Against</h3><ul class=cons>{cons}</ul></div>" if cons else "")
                + "</div>"
            )
        elif name == "example" and draft.example:
            out.append(f"<h2>Example</h2><p>{_e(draft.example.text)}{cite.cited(draft.example)}</p>")
        elif name == "caveats":
            items = "".join(f"<li>{_e(c.text)}{cite.cited(c)}</li>" for c in draft.caveats)
            out.append(f"<h2>Keep in mind</h2><ul>{items}</ul>")
        elif name == "details":
            items = "".join(f"<li>{_e(d.text)}{cite.cited(d)}</li>" for d in draft.details)
            out.append(f"<details><summary>More detail</summary><ul>{items}</ul></details>")
        elif name == "glossary":
            items = "".join(
                f"<dt>{_e(g.term)}</dt><dd>{_e(g.definition)}"
                f"{cite.cited(g) or f' <span class=unchecked>{NOT_FROM_SOURCES}</span>'}</dd>"
                for g in draft.glossary
            )
            out.append(f"<details><summary>Terms used</summary><dl>{items}</dl></details>")

    out.append(note)
    evidence = []
    for n, cid in enumerate(cite.order, 1):
        c = claims[cid]
        also = ""
        if c.also:
            also = " <span class=muted>&middot; also: " + ", ".join(
                f'<a href="{html.escape(fragment_url(ref))}" target="_blank" rel="noopener noreferrer">{_e(ref.domain)}</a>'
                for ref in c.also
            ) + "</span>"
        evidence.append(
            f'<li value="{n}"><q>{_e(c.quote)}</q> &mdash; <a href="{html.escape(fragment_url(c))}" target="_blank" '
            f'rel="noopener noreferrer">{_e(c.title or c.domain)}</a> <span class=muted>({_e(_where(c))})</span>{also}</li>'
        )
    out.append(
        f"<details><summary>{_e(_evidence_title(claims, cite.order))}</summary>"
        f"<ol class=evidence>{''.join(evidence)}</ol></details>"
    )
    out.append(f"<p class=stats>{_e(_stats_text(stats))}</p>")
    return "\n".join(out)

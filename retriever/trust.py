"""Is the answer about what was asked, and does it rest on sources that can be trusted?

Models only propose here; code and lookups decide.

* Subject: the planner copies the question's subject ("zorbium") and names what it researched
  instead, if anything. Code looks the subject up in Wikidata by exact name or alias. When it is
  not there, the search engine's own spelling correction, the planner's researched name (only if
  that one IS in Wikidata) or the Wikipedia page behind the answer say what was assumed instead,
  and the answer starts with a fixed sentence saying so. Meaning models cannot do this check:
  HHEM and an NLI model both scored "Zorbium boils at 4409 °C" as supported by a zirconium quote
  (0.95 and 0.99), because a made-up name means nothing to them (docs/history.md, 2026-12-13).
  A subject that is not a name but a description built around one ("13th Deputy Speaker of the
  National Assembly of Pakistan": a role, not an entity) is not in Wikidata as written, which
  says nothing about whether it exists. When a run of two or more of its words at its start or
  end is a Wikidata name ("National Assembly of Pakistan"), it is taken as a description of that
  entity: no "not found" sentence, and its existence is left to the assumption check.
* Assumption: the planner writes what the question takes for granted ("A human has walked on
  Mars."). It is researched first; HHEM judges it against each quote found, and it counts as
  confirmed only when enough independent sites support it. Otherwise the question is not
  answered, and a fixed sentence says why.
* Single source: when the direct answer rests on one web site only, code says so in front of it.

Independent sites: subdomains of one site count once (en.wikipedia.org and de.wikipedia.org), and
two sites whose long quotes are near copies of each other count once (syndicated text).
"""

from __future__ import annotations

import asyncio
import difflib
import logging
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import unquote, urlsplit

from rapidfuzz import fuzz

from .context import RunContext, domain_of, wikimedia_user_agent
from .models import Plan, VerifiedClaim

logger = logging.getLogger("retriever.trust")

WIKIDATA_API = "https://www.wikidata.org/w/api.php"
MAX_RETRY_AFTER = 30  # seconds: wait this long at most, once, when Wikimedia asks for a pause
COPY_RATIO = 90  # quotes this similar on two sites are one source copied, not two...
COPY_MIN_CHARS = 60  # ...when long enough: short facts ("boiling point 4409 °C") are worded alike anyway


@dataclass
class Entity:
    id: str
    label: str


class KnowledgeBase(Protocol):
    async def find(self, ctx: RunContext, name: str) -> list[Entity] | None:
        """Entities whose name or alias is exactly `name`; None when the lookup could not be made."""

    async def page_entity(self, ctx: RunContext, url: str) -> Entity | None:
        """The entity a page is about, when the page is one the knowledge base knows (Wikipedia)."""


def same_name(a: str, b: str) -> bool:
    """Two names written the same way, ignoring case, spacing and a leading "the"."""
    return _name_key(a) == _name_key(b)


def _name_key(name: str) -> str:
    words = name.casefold().replace("_", " ").split()
    if words and words[0] == "the":
        words = words[1:]
    return " ".join(words).strip(" .,;:!?\"'“”‘’")


class WikimediaPaused(RuntimeError):
    """Wikimedia asked for a pause (HTTP 429) that the caller chose not to wait out."""


async def wikimedia_get(ctx: RunContext, url: str, params: dict, max_wait: float = MAX_RETRY_AFTER) -> dict:
    """GET a Wikimedia API with its own User-Agent and a few calls at a time, waiting once when it
    asks for a pause (HTTP 429, Retry-After) of at most `max_wait` seconds. With `max_wait` 0 a
    pause raises WikimediaPaused at once: a search does not stop for Wikipedia's pause (up to 30 s
    a query, 2026-12-18) when the other providers have answered. The pause is not remembered for
    later calls: Wikimedia answers many of the calls made during a Retry-After pause (30 questions
    search only, 2026-12-18: 15 answers found asking each time, 12 skipping Wikipedia until the
    pause ended)."""
    headers = {"User-Agent": wikimedia_user_agent(ctx.settings)}
    for attempt in range(2):
        async with ctx.wikimedia_slots:
            resp = await ctx.http.get(url, params=params, headers=headers, timeout=ctx.settings.search_timeout)
        if resp.status_code == 429:
            wait = resp.headers.get("retry-after", "")
            if max_wait <= 0:
                raise WikimediaPaused(f"{urlsplit(url).netloc} asked for a pause of {wait or 'unknown'}s")
            if attempt == 0 and wait.isdigit() and int(wait) <= max_wait:
                logger.info("Wikimedia asks to wait %ss", wait)
                await asyncio.sleep(int(wait))
                continue
        resp.raise_for_status()
        return resp.json()
    raise RuntimeError("unreachable")


class Wikidata:
    """Exact-name lookups in Wikidata, and the Wikidata item behind a Wikipedia page. Answers are
    kept for the life of the object, so a session or an eval run asks once per name."""

    def __init__(self):
        self.found: dict[str, list[Entity]] = {}

    async def find(self, ctx: RunContext, name: str) -> list[Entity] | None:
        key = _name_key(name)
        if key in self.found:
            return self.found[key]
        try:
            data = await wikimedia_get(ctx, WIKIDATA_API, {
                "action": "wbsearchentities", "search": name, "language": "en", "uselang": "en",
                "type": "item", "limit": 10, "format": "json",
            })
            results = data.get("search", [])
        except Exception as exc:  # no network, an outage, rate limits: the check cannot be made
            logger.info("Wikidata lookup failed for %r: %s", name, exc)
            return None
        self.found[key] = exact_matches(name, results)
        return self.found[key]

    async def page_entity(self, ctx: RunContext, url: str) -> Entity | None:
        parts = urlsplit(url)
        if not parts.netloc.endswith("wikipedia.org") or not parts.path.startswith("/wiki/"):
            return None
        title = unquote(parts.path.removeprefix("/wiki/"))
        try:
            data = await wikimedia_get(ctx, f"{parts.scheme}://{parts.netloc}/w/api.php", {
                "action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": 1,
                "titles": title, "format": "json",
            })
            pages = (data.get("query") or {}).get("pages") or {}
        except Exception as exc:
            logger.info("Wikipedia lookup failed for %s: %s", url, exc)
            return None
        for page in pages.values():
            qid = (page.get("pageprops") or {}).get("wikibase_item")
            if qid:
                return Entity(id=qid, label=page.get("title") or title.replace("_", " "))
        return None


def exact_matches(name: str, results: list[dict]) -> list[Entity]:
    """The search results whose label or matched alias is `name` itself: Wikidata's search also
    returns prefix matches ("zorb" finds "Zorba"), which are other things."""
    out = []
    for r in results:
        matched = (r.get("match") or {}).get("text") or ""
        if same_name(r.get("label") or "", name) or same_name(matched, name):
            out.append(Entity(id=r.get("id") or "", label=r.get("label") or matched))
    return out


def subject_in_question(subject: str, question: str) -> bool:
    """The planner must copy the subject from the question; anything else is not used."""
    key = _name_key(subject)
    return bool(key) and key in " ".join(question.casefold().split())


def corrected_subject(asked: str, corrections: dict[str, str]) -> str:
    """What a search engine's correction put in place of `asked` ("zorbium" -> "zirconium"):
    the corrected words aligned with the asked words, by position in the two queries."""
    asked_words = _name_key(asked).split()
    for query, corrected in corrections.items():
        q = [w.strip(".,;:!?\"'") for w in query.casefold().split()]
        c = corrected.split()
        c_key = [w.strip(".,;:!?\"'").casefold() for w in c]
        for start in range(len(q) - len(asked_words) + 1):
            if q[start:start + len(asked_words)] != asked_words:
                continue
            span = set(range(start, start + len(asked_words)))
            matcher = difflib.SequenceMatcher(a=q, b=c_key, autojunk=False)
            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                if tag == "replace" and span & set(range(i1, i2)):
                    return " ".join(w.strip(".,;:!?\"'") for w in c[j1:j2])
    return ""


FUNCTION_WORDS = frozenset(["a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"])
MIN_PART_WORDS = 2  # one word inside a description is too often a common noun with its own item ("corporation")
MAX_PART_LOOKUPS = 6


def name_parts(name: str) -> list[str]:
    """The word runs at the start or end of `name`, shorter than it, that could be names in their
    own right, longest first: two or more words, not starting or ending with a function word
    ("of", "the"). "13th Deputy Speaker of the National Assembly of Pakistan" gives "Deputy Speaker
    of the National Assembly of Pakistan", ..., "National Assembly of Pakistan", "13th Deputy
    Speaker", .... Structure only: word positions and a closed list of function words."""
    words = [w.strip(".,;:!?\"'“”‘’()") for w in name.split()]
    words = [w[:-2] if w.endswith(("'s", "’s")) else w for w in words]
    words = [w for w in words if w]
    seen = {_name_key(name)}
    out = []
    for size in range(len(words) - 1, MIN_PART_WORDS - 1, -1):
        for part in (words[len(words) - size :], words[:size]):
            if part[0].casefold() in FUNCTION_WORDS or part[-1].casefold() in FUNCTION_WORDS:
                continue
            key = _name_key(" ".join(part))
            if key not in seen:
                seen.add(key)
                out.append(" ".join(part))
    return out


@dataclass
class SubjectCheck:
    asked: str
    exists: bool | None  # None: the lookup could not be made
    assumed: str = ""
    confirmed_by_user: bool = False
    described: str = ""  # a description, not a name: the Wikidata name it is built around

    @property
    def status(self) -> str:
        if self.exists is None:
            return "not checked (lookup failed)"
        if self.described:
            return f"a description, not a name: built around {self.described} (found)"
        if self.exists:
            return "found"
        if self.confirmed_by_user:
            return "not found; the user clarified"
        return f"not found; assumed {self.assumed}" if self.assumed else "not found"


async def check_subject(ctx: RunContext, kb: KnowledgeBase, plan: Plan) -> SubjectCheck | None:
    """Look the question's subject up; when it is not there, find what the research assumed instead."""
    asked = plan.asked_subject.strip()
    if not asked or not subject_in_question(asked, ctx.question):
        return None
    found = await kb.find(ctx, asked)
    if found is None:
        return SubjectCheck(asked, None)
    if found:
        return SubjectCheck(asked, True)
    # a description around a known name ("13th Deputy Speaker of the National Assembly of
    # Pakistan"), not a name: Wikidata cannot say whether it exists; the assumption check can
    for part in name_parts(asked)[:MAX_PART_LOOKUPS]:
        inner = await kb.find(ctx, part)
        if inner:
            return SubjectCheck(asked, True, described=inner[0].label)
    check = SubjectCheck(asked, False)
    for name in (corrected_subject(asked, ctx.extras.get("search_corrections", {})), plan.researched_subject.strip()):
        if name and not same_name(name, asked):
            entities = await kb.find(ctx, name)
            if entities:
                check.assumed = entities[0].label
                break
    return check


async def assumed_from_sources(ctx: RunContext, kb: KnowledgeBase, check: SubjectCheck, claim_ids: list[str]) -> None:
    """For a subject that is not in Wikidata: the Wikipedia page behind the answer names what was
    answered instead (no model involved)."""
    if check.exists is not False or check.assumed:
        return
    for cid in claim_ids:
        claim = ctx.claims.get(cid)
        if claim is None:
            continue
        entity = await kb.page_entity(ctx, claim.url)
        if entity and not same_name(entity.label, check.asked):
            check.assumed = entity.label
            return


def subject_question(check: SubjectCheck) -> str:
    return f"No verified information about “{check.asked}” was found. Did you mean {check.assumed}?"


def subject_notice(check: SubjectCheck | None, answered: bool) -> str:
    """The fixed sentence at the top of the answer when the subject was not found."""
    if check is None or check.exists is not False or check.confirmed_by_user:
        return ""
    first = f"No verified information about “{check.asked}” was found."
    if not answered:
        return first
    if check.assumed:
        return f"{first} Assumption: you may have meant {check.assumed}."
    return f"“{check.asked}” is not in Wikidata, so it could not be confirmed that the sources below are about it."


# --- independent sources -------------------------------------------------------------------------

TWO_PART_SUFFIXES = {"co", "com", "org", "net", "ac", "gov", "edu", "or", "ne", "go"}


def site_of(domain: str) -> str:
    """The site a host belongs to: en.wikipedia.org -> wikipedia.org, news.bbc.co.uk -> bbc.co.uk."""
    labels = domain.lower().removeprefix("www.").split(".")
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in TWO_PART_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def independent_sites(items: list[tuple[str, str]]) -> list[str]:
    """Distinct sites among (url, quote) pairs; a site whose quote is a near copy of an earlier
    site's quote is the same source copied, not a second one."""
    kept: list[tuple[str, str]] = []
    for url, quote in items:
        site = site_of(domain_of(url))
        if any(site == s for s, _ in kept):
            continue
        if len(quote) >= COPY_MIN_CHARS and any(
            len(q) >= COPY_MIN_CHARS and fuzz.ratio(quote.lower(), q.lower()) >= COPY_RATIO for _, q in kept
        ):
            continue
        kept.append((site, quote))
    return [s for s, _ in kept]


def answer_sites(ctx: RunContext, claim_ids: list[str]) -> list[str] | None:
    """The independent web sites behind the direct answer; None when it cites the user's files
    (one file is a fine source for "our budget")."""
    items = []
    for cid in claim_ids:
        claim = ctx.claims.get(cid)
        if claim is None:
            continue
        refs = [(claim.url, claim.quote), *((r.url, r.quote) for r in claim.also)]
        if any(not url.startswith(("http://", "https://")) for url, _ in refs):
            return None
        items += refs
    return independent_sites(items)


async def cite_other_sites(ctx: RunContext, draft) -> list[str]:
    """When the direct answer cites one site, the verified quotes from other sites that the answer
    cites elsewhere are scored by HHEM against it, each alone (with the question, as the answer
    check reads a quote); those at or above `hhem_threshold` are added to its citations, so the
    note, the citation marks and the reader see every site behind it. simpleqa-2904: the
    reference.org table row that also names the answer was cited by another statement, and the
    answer said "Only one source says this". Returns the claim ids added; none without HHEM, and
    none when the direct answer holds a calculation (HHEM would judge a number no quote states)."""
    from .grounding import PLACEHOLDER, _source_text, statements
    from .hhem import load_hhem

    s, tldr = ctx.settings, draft.tldr
    sites = answer_sites(ctx, tldr.claims)
    if s.answer_check == "off" or sites is None or len(sites) != 1 or tldr.calc or PLACEHOLDER in tldr.text:
        return []
    cited = [c for st in statements(draft) for c in st.claims]
    others = [ctx.claims[c] for c in dict.fromkeys(cited)
              if c in ctx.claims and c not in tldr.claims and site_of(ctx.claims[c].domain) not in sites]
    if not others:
        return []
    model = await asyncio.to_thread(load_hhem, s.hhem_model, s.hhem_file, s.hhem_tokenizer)
    if model is None:
        return []
    question = f"Question: {ctx.question}\n\n" if ctx.question.strip() else ""
    scores = await asyncio.to_thread(model.score, [(question + _source_text(c), tldr.text) for c in others])
    added = [c.id for c, score in zip(others, scores, strict=True) if score >= s.hhem_threshold]
    for c, score in zip(others, scores, strict=True):
        logger.debug("other site %.3f %s", score, c.url)
    if added:
        tldr.claims = [*tldr.claims, *added]
        best = max(float(score) for score in scores if score >= s.hhem_threshold)
        if tldr.support == "agent_claim":  # a cited quote now supports it
            tldr.support, tldr.support_score = "source", round(best, 3)
            ctx.stats.statements_agent_claim -= 1
    return added


def single_source_prefix(sites: list[str] | None) -> str:
    if sites is None or len(sites) != 1:
        return ""
    return f"Only one source says this ({sites[0]}): "


# --- assumptions ---------------------------------------------------------------------------------


@dataclass
class AssumptionCheck:
    statement: str
    needed: int
    sites: list[str] = field(default_factory=list)  # independent sites whose quotes support it
    checked: bool = True  # False: HHEM could not run

    @property
    def confirmed(self) -> bool:
        return not self.checked or len(self.sites) >= self.needed

    @property
    def status(self) -> str:
        if not self.checked:
            return "not checked (HHEM not available)"
        return f"{'confirmed' if self.confirmed else 'not confirmed'} by {len(self.sites)} of {self.needed} sources"


async def check_assumption(ctx: RunContext, statement: str, claims: list[VerifiedClaim]) -> AssumptionCheck:
    """HHEM judges the assumption against each quote found for it; supporting quotes are counted
    by independent site."""
    from .hhem import load_hhem

    s = ctx.settings
    check = AssumptionCheck(statement=statement, needed=s.assumption_sources)
    # (url, quote, what HHEM reads: a table row as a sentence with its column names)
    refs = [(c.url, c.quote, c.row_sentence or c.quote) for c in claims]
    refs += [(r.url, r.quote, r.row_sentence or r.quote) for c in claims for r in c.also]
    if not refs:
        return check
    model = await asyncio.to_thread(load_hhem, s.hhem_model, s.hhem_file, s.hhem_tokenizer)
    if model is None:
        check.checked = False
        return check
    scores = await asyncio.to_thread(model.score, [(premise, statement) for _, _, premise in refs])
    for (url, _, _), score in zip(refs, scores, strict=True):
        logger.debug("assumption %.3f %s", score, url)
    check.sites = independent_sites([(url, quote) for (url, quote, _), score in zip(refs, scores, strict=True)
                                     if score >= s.hhem_threshold])
    return check


def assumption_notice(check: AssumptionCheck | None) -> str:
    """The fixed sentence when the question's assumption was not confirmed (the question is then
    not answered), or could not be checked (it is answered, with this warning)."""
    if check is None:
        return ""
    said = f"“{check.statement.strip()}”"
    if not check.checked:
        return f"The question assumes {said}; this could not be checked."
    if check.confirmed:
        return ""
    if not check.sites:
        return f"No source found confirms what the question assumes: {said} So it is not answered."
    named = ", ".join(check.sites)
    many = "source" if len(check.sites) == 1 else "independent sources"
    return (f"Only {len(check.sites)} {many} ({named}) {'says' if len(check.sites) == 1 else 'say'} what the question "
            f"assumes: {said} At least {check.needed} independent sources are needed, so it is not answered.")

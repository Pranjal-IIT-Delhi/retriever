"""Cross-check (rounds mode): when your files answer, the web is searched too and the model names the
facts that disagree; code keeps a pair only when both quotes were found, one in a file and one on the
web. And OCR and office files for your folders, with the libraries stood in for."""

from __future__ import annotations

import io

import pytest
from rich.console import Console

from retriever import local
from retriever.models import Document, SearchHit
from retriever.pipeline import ResearchPipeline
from retriever.prompts import ROUND_CONFLICTS_STEP, ROUND_FILES_ONLY
from retriever.render import CONFLICTS_TITLE
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_rounds import pid, reply

QUESTION = "How tall is the Eiffel Tower?"
FILE_URL = "file:///home/u/notes/tower.md"
WEB_URL = "https://w.org/eiffel"
FILE_QUOTE = "The Eiffel Tower is 300 metres tall, as our guidebook says"
WEB_QUOTE = "The Eiffel Tower is 330 metres tall since a new antenna was added"
FILES = {FILE_URL: Document(url=FILE_URL, title="tower.md", text=f"Trip notes.\n{FILE_QUOTE}.", kind="text")}
WEB = {WEB_URL: Document(url=WEB_URL, title="Eiffel Tower facts", text=f"Facts.\n{WEB_QUOTE}.")}


@pytest.fixture
def rounds(settings):
    settings.mode = "rounds"
    settings.max_rounds = 1
    settings.cross_check = True
    return settings


def both(user, conflicts=None, cite=("F1",)):
    out = reply(facts=[("F1", pid(user, "300 metres"), FILE_QUOTE), ("F2", pid(user, "330 metres"), WEB_QUOTE)],
                tldr="The Eiffel Tower is 300 metres tall.", tldr_claims=list(cite))
    out["conflicts"] = conflicts if conflicts is not None else [
        {"file_fact": "F1", "web_fact": "F2", "about": "the tower's height"}]
    return out


class SystemLLM(FakeLLM):
    """Also keeps each call's system prompt."""

    def __init__(self, handlers):
        super().__init__(handlers)
        self.systems: list[str] = []

    async def structured(self, ctx, *, system, **kwargs):
        self.systems.append(system)
        return await super().structured(ctx, system=system, **kwargs)


async def run(settings, handler):
    llm = SystemLLM({"RoundReply": handler})
    files = FakeTools({QUESTION: [SearchHit(url=FILE_URL, title="tower.md")]}, FILES)
    web = FakeTools({}, WEB, default=[SearchHit(url=WEB_URL, title="Eiffel Tower facts")])
    report = await ResearchPipeline(settings, llm=llm, tools=web, local=files).run(QUESTION)
    return report, llm, web


@pytest.mark.asyncio
async def test_files_that_answer_are_checked_on_the_web_and_a_disagreement_is_shown_side_by_side(rounds):
    report, llm, web = await run(rounds, both)
    assert QUESTION in web.searched  # the question as typed, though the files answered
    system, user = llm.systems[0], llm.calls[0][1]
    assert ROUND_CONFLICTS_STEP.strip() in system and ROUND_FILES_ONLY.strip() not in system
    assert "(from your file tower.md)" in user and "(from Eiffel Tower facts)" in user
    (pair,) = report.conflicts
    claims = {c.id: c for c in report.claims}
    assert claims[pair.file_claim].url == FILE_URL and claims[pair.web_claim].url == WEB_URL
    assert pair.about == "the tower's height"
    md = report.markdown
    assert f"<summary>{CONFLICTS_TITLE} (1)</summary>" in md and "| Your file | The web |" in md
    assert f"“{FILE_QUOTE}” ([tower.md" in md and f"“{WEB_QUOTE}” ([w.org](" in md
    assert md.index("300 metres tall.") < md.index(CONFLICTS_TITLE)  # under the answer


@pytest.mark.asyncio
async def test_without_cross_check_files_that_answer_send_nothing_to_the_web(rounds):
    rounds.cross_check = False
    report, llm, web = await run(rounds, both)
    assert web.searched == [] and report.conflicts == []
    assert ROUND_CONFLICTS_STEP.strip() not in llm.systems[0]


@pytest.mark.asyncio
async def test_with_sources_local_the_web_only_checks_the_files_and_is_never_in_the_answer(rounds):
    rounds.sources = "local"
    report, llm, web = await run(rounds, lambda user: both(user, cite=("F1", "F2")))
    assert QUESTION in web.searched
    assert ROUND_FILES_ONLY.strip() in llm.systems[0]
    claims = {c.id: c for c in report.claims}
    assert [claims[c].url for c in report.draft.tldr.claims] == [FILE_URL]  # the web fact was taken out
    assert len(report.conflicts) == 1


@pytest.mark.asyncio
async def test_a_pair_is_kept_only_with_both_quotes_found_one_from_a_file_and_one_from_the_web(rounds):
    pairs = [{"file_fact": "F2", "web_fact": "F1", "about": "named the other way round"},  # swapped back
             {"file_fact": "F1", "web_fact": "F9", "about": "no such fact"},
             {"file_fact": "F2", "web_fact": "F2", "about": "both from the web"},
             {"file_fact": "F1", "web_fact": "F2", "about": "the same pair again"}]
    report, *_ = await run(rounds, lambda user: both(user, conflicts=pairs))
    claims = {c.id: c for c in report.claims}
    assert [(claims[p.file_claim].url, claims[p.web_claim].url, p.about) for p in report.conflicts] == [
        (FILE_URL, WEB_URL, "named the other way round")]


def test_the_html_page_shows_the_disagreement_collapsed_with_both_quotes():
    from retriever.models import Conflict, VerifiedClaim
    from retriever.render import render_html

    claims = {"C1": VerifiedClaim(id="C1", claim="a", quote=FILE_QUOTE, url=FILE_URL, title="tower.md", line=2),
              "C2": VerifiedClaim(id="C2", claim="b", quote=WEB_QUOTE, url=WEB_URL, domain="w.org")}
    from retriever.models import RunStats

    page = render_html("Q?", None, claims, [], RunStats(), (), (), [Conflict(file_claim="C1", web_claim="C2")])
    assert f"<summary>{CONFLICTS_TITLE} (1)</summary>" in page and "<th>Your file</th><th>The web</th>" in page
    assert "tower.md, line 2" in page and FILE_QUOTE in page and WEB_QUOTE in page


def test_the_menu_shows_cross_check_under_sources_only_while_files_are_searched(tmp_path, monkeypatch):
    import os

    from retriever.menu import Menu
    from retriever.repl import Repl

    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    repl = Repl(Console(file=io.StringIO(), width=120, color_system=None), run_question=lambda s, q, c=None: None)
    m = Menu(repl)
    keys = [row.key for row in m.rows]
    assert keys[keys.index("sources") + 1] == "cross_check"
    m.cursor = keys.index("cross_check")
    assert m.row_value(m.rows[m.cursor]) == ("no", "your files are not checked against the web")
    m.press("enter")
    assert m.choices(m.rows[m.cursor]) == ["yes", "no"] and m.sub == 1
    m.press("up")
    m.press("enter")
    assert repl.settings.cross_check is True and "RETRIEVER_CROSS_CHECK=true" in (tmp_path / "cfg" / "config.env").read_text()
    repl.keep({"sources": "web"})
    assert "cross_check" not in [row.key for row in Menu(repl).rows]


# --- OCR and office files ---


def blank_pdf(pages: int = 2) -> bytes:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument.new()
    for _ in range(pages):
        pdf.new_page(200, 200)
    out = io.BytesIO()
    pdf.save(out)
    return out.getvalue()


def test_a_scanned_pdf_page_is_read_by_ocr_and_without_ocr_it_stays_empty(tmp_path, monkeypatch):
    seen = []

    def fake_ocr(image):
        seen.append(image.shape)
        return f"Scanned page {len(seen)}"

    monkeypatch.setattr(local, "installed", lambda module: True)
    monkeypatch.setattr(local, "ocr_image", fake_ocr)
    path = tmp_path / "scan.pdf"
    text = local.read_file(path, blank_pdf(), 10, ocr=True)
    assert text.text == "Scanned page 1\n\nScanned page 2" and text.page_offsets == [0, 16]
    assert len(seen[0]) == 3  # a rendered page: height, width, colour
    assert local.read_file(path, blank_pdf(), 10, ocr=False).text.strip() == ""


def test_pictures_and_office_files_are_read_when_their_libraries_are_installed(tmp_path, monkeypatch):
    assert ".png" not in local.supported_suffixes(office=False, ocr=False)
    assert {".png", ".jpg", ".pptx", ".xlsx", ".epub"} <= local.supported_suffixes(office=True, ocr=True)
    assert {".csv", ".tsv"} <= local.supported_suffixes(office=False, ocr=False)
    monkeypatch.setattr(local, "ocr_image", lambda data: "Receipt total 42 euros" if data == b"png" else "")
    assert local.read_file(tmp_path / "receipt.png", b"png", 10).text == "Receipt total 42 euros"
    assert local.read_file(tmp_path / "receipt.png", b"png", 10, ocr=False).text == ""
    monkeypatch.setattr(local, "office_to_text", lambda path: (f"# Slide 1\nSales grew in {path.suffix}", "Q3 deck"))
    deck = local.read_file(tmp_path / "q3.pptx", b"", 10)
    assert (deck.kind, deck.title, deck.text) == ("office", "Q3 deck", "# Slide 1\nSales grew in .pptx")


def test_files_with_no_text_say_how_to_get_ocr_when_it_is_missing(monkeypatch):
    report = local.IndexReport(files=1, empty=["/x/scan.pdf"])
    monkeypatch.setattr(local, "installed", lambda module: False)
    assert "1 with no text (a scanned PDF needs OCR: uv sync --extra ocr)" in report.summary()
    monkeypatch.setattr(local, "installed", lambda module: True)
    assert "1 with no text (no text found)" in report.summary()

import io
import json
import os
import zipfile
from pathlib import Path

import pytest

from retriever import cli
from retriever.config import load_settings
from retriever.local import LocalIndex, LocalTools, coverage, docx_to_text, file_url, is_local_server, query_terms
from retriever.models import SearchHit
from retriever.pipeline import NoFolders, ResearchPipeline
from retriever.planner import format_scout
from retriever.privacy import _COMMON, web_safe, words_of
from tests.conftest import FakeLLM, FakeTools

PLAN_MD = """# Project Zephyr

Notes from the planning meeting.

The Zephyr budget was approved at 42,000 euros on 3 May.
The launch is planned for the autumn.
"""


def make_pdf(pages: list[str]) -> bytes:
    """A minimal PDF with one line of Helvetica text per page."""
    objects = {1: "<< /Type /Catalog /Pages 2 0 R >>", 3: "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"}
    kids = []
    for i, text in enumerate(pages):
        page, content = 4 + 2 * i, 5 + 2 * i
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        kids.append(f"{page} 0 R")
        objects[page] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content} 0 R "
            "/Resources << /Font << /F1 3 0 R >> >> >>"
        )
        objects[content] = f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream"
    objects[2] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = {}
    for number in sorted(objects):
        offsets[number] = out.tell()
        out.write(f"{number} 0 obj\n{objects[number]}\nendobj\n".encode())
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for number in sorted(objects):
        out.write(f"{offsets[number]:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def make_docx(paragraphs: list[str], title: str = "") -> bytes:
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("word/document.xml", f'<w:document xmlns:w="{w}"><w:body>{body}</w:body></w:document>')
        if title:
            zf.writestr(
                "docProps/core.xml",
                '<cp:coreProperties xmlns:cp="x" xmlns:dc="http://purl.org/dc/elements/1.1/">'
                f"<dc:title>{title}</dc:title></cp:coreProperties>",
            )
    return out.getvalue()


@pytest.fixture
def folder(tmp_path) -> Path:
    root = tmp_path / "notes"
    (root / "projects").mkdir(parents=True)
    (root / "projects" / "plan.md").write_text(PLAN_MD, encoding="utf-8")
    (root / "groceries.txt").write_text("Buy milk, bread and a budget planner.\n", encoding="utf-8")
    (root / "page.html").write_text(
        "<html><head><title>Wiki page</title></head><body><article><p>The Zephyr office moved to Lyon in 2024 "
        "after the old lease ended. The new office is near the river.</p></article></body></html>",
        encoding="utf-8",
    )
    (root / "report.docx").write_bytes(make_docx(["Quarterly report.", "Zephyr hired four engineers."], "Q3 report"))
    (root / "paper.pdf").write_bytes(make_pdf(["Introduction to the study", "The Zephyr sample held 17 cells"]))
    (root / ".hidden").mkdir()
    (root / ".hidden" / "secret.md").write_text("Zephyr secret", encoding="utf-8")
    (root / "image.png").write_bytes(b"\x89PNG")
    return root.resolve()  # macOS temp folders are behind a symlink


@pytest.fixture
def index(settings, tmp_path) -> LocalIndex:
    settings.index_file = str(tmp_path / "index.sqlite3")
    return LocalIndex(Path(settings.index_file), settings)


def test_supported_files_are_indexed_and_hidden_folders_skipped(index, folder):
    report = index.update([str(folder)])
    assert (report.files, report.added, report.failed) == (5, 5, [])
    names = {Path(k).name for k in index.db.execute("SELECT path FROM files").fetchall() for k in k}
    assert names == {"plan.md", "groceries.txt", "page.html", "report.docx", "paper.pdf"}


def test_only_changed_files_are_read_again(index, folder):
    index.update([str(folder)])
    assert index.update([str(folder)]).changed == 0
    plan = folder / "projects" / "plan.md"
    os.utime(plan, (1, 1))  # touched, same content
    assert index.update([str(folder)]).changed == 0
    plan.write_text(PLAN_MD + "Extra line.\n", encoding="utf-8")
    assert index.update([str(folder)]).updated == 1
    (folder / "groceries.txt").unlink()
    assert index.update([str(folder)]).removed == 1


def test_search_finds_the_relevant_file_and_needs_half_the_words(index, folder):
    index.update([str(folder)])
    hits = index.search("When was the Zephyr budget approved?", [str(folder)], 5)
    assert hits[0].title == "Project Zephyr (projects/plan.md)"
    assert hits[0].url == file_url(str(folder / "projects" / "plan.md"))
    # groceries.txt mentions "budget" only: one word of three is not enough to read it
    assert all("groceries" not in h.url for h in hits)
    assert index.search("Zephyr budget", [str(folder / "projects")], 5)[0].title == "Project Zephyr (plan.md)"
    assert index.search("Zephyr", ["/somewhere/else"], 5) == []


def test_query_terms_are_prefixes():
    assert query_terms("When was it released?") == ["relea"]
    assert coverage(["relea", "zephyr"], "The release of Zephyr") == 1.0
    assert coverage(["relea", "budget"], "The release") == 0.5


def test_files_load_as_documents_with_pages_and_titles(index, folder):
    index.update([str(folder)])
    pdf = index.load(file_url(str(folder / "paper.pdf")))
    assert pdf.kind == "pdf" and len(pdf.page_offsets) == 2
    assert "Zephyr sample held 17 cells" in pdf.text[pdf.page_offsets[1] :]
    docx = index.load(file_url(str(folder / "report.docx")))
    assert docx.title == "Q3 report (report.docx)"
    assert docx.text == "Quarterly report.\nZephyr hired four engineers."
    md = index.load(file_url(str(folder / "projects" / "plan.md")))
    assert md.kind == "text" and md.text == PLAN_MD  # unchanged, so line numbers match the file


def test_docx_paragraphs():
    text, title = docx_to_text(make_docx(["One.", "Two."], "T"))
    assert (text, title) == ("One.\nTwo.", "T")


@pytest.mark.parametrize(
    ("url", "local"),
    [
        ("http://localhost:11434/v1", True),
        ("http://127.0.0.1:1234/v1", True),
        ("http://192.168.1.20:8000/v1", True),
        ("http://gpu-box.local:8000/v1", True),
        ("https://api.groq.com/openai/v1", False),
        ("https://openrouter.ai/api/v1", False),
    ],
)
def test_local_model_servers_are_recognised(url, local):
    assert is_local_server(url) is local


# --- the pipeline with folders --------------------------------------------------


def plan_handler(user):
    return {
        "understanding": "budget",
        "language": "English",
        "clarification_question": "",
        "sub_questions": [
            {"id": "S1", "question": "What budget was approved for Zephyr?", "search_queries": ["Zephyr budget approved"]}
        ],
    }


def writer_handler(user):
    return {"title": "Zephyr budget", "tldr": {"text": "The Zephyr budget was approved at 42,000 euros.", "claims": ["C1"]}}


WEB_PAGE_TEXT = "Zephyr is a wind. Its budget was approved by the council at 50,000 euros last spring, officials said."


def web_tools():
    from retriever.models import Document

    hit = SearchHit(url="https://web.example/zephyr", title="Web")
    doc = Document(url=hit.url, title="Web", text=WEB_PAGE_TEXT)
    return FakeTools({}, {hit.url: doc}, default=[hit])


def extract_from(user):
    if "42,000 euros" in user:
        return {"claims": [{"claim": "The Zephyr budget was approved at 42,000 euros.",
                            "quote": "The Zephyr budget was approved at 42,000 euros on 3 May", "passage_id": "P1"}]}
    if "50,000 euros" in user:
        return {"claims": [{"claim": "A council approved 50,000 euros.",
                            "quote": "approved by the council at 50,000 euros", "passage_id": "P1"}]}
    return {"claims": []}


@pytest.mark.asyncio
async def test_folders_are_read_first_and_the_web_is_not_needed(settings, index, folder):
    settings.folders = [str(folder)]
    web = web_tools()
    llm = FakeLLM({"Plan": plan_handler, "ClaimExtraction": extract_from, "AnswerDraft": writer_handler,
                   "Review": lambda u: {"done": True, "missing": "", "follow_ups": []}})
    pipeline = ResearchPipeline(settings, llm=llm, tools=web, local=LocalTools(settings, settings.folders, index))
    report = await pipeline.run("What budget was approved for Zephyr?")
    claim = report.claims[0]
    assert claim.url == file_url(str(folder / "projects" / "plan.md"))
    assert (claim.domain, claim.line) == ("plan.md", 5)
    assert web.fetched == []  # the web was searched only to scout, and no page was read
    assert "(plan.md, line 5)" in report.markdown
    assert "Evidence: 1 quote from 1 source" in report.markdown


@pytest.mark.asyncio
async def test_the_web_fills_what_the_folders_do_not_answer(settings, index, folder):
    settings.folders = [str(folder)]
    web = web_tools()
    def no_local(user):
        return extract_from(user) if "50,000" in user else {"claims": []}

    llm = FakeLLM({"Plan": plan_handler, "ClaimExtraction": no_local, "AnswerDraft": writer_handler,
                   "Review": lambda u: {"done": True, "missing": "", "follow_ups": []}})
    pipeline = ResearchPipeline(settings, llm=llm, tools=web, local=LocalTools(settings, settings.folders, index))
    report = await pipeline.run("What budget was approved for Zephyr?")
    assert report.claims[0].url == "https://web.example/zephyr"
    assert any(p.startswith("file:") for p in report.findings[0].pages_read)  # files were read first


@pytest.mark.asyncio
async def test_local_only_never_touches_the_web(settings, index, folder):
    settings.folders = [str(folder)]
    settings.sources = "local"
    web = web_tools()
    llm = FakeLLM({"Plan": plan_handler, "ClaimExtraction": lambda u: {"claims": []}, "AnswerDraft": writer_handler,
                   "Review": lambda u: {"done": True, "missing": "", "follow_ups": []}})
    pipeline = ResearchPipeline(settings, llm=llm, tools=web, local=LocalTools(settings, settings.folders, index))
    await pipeline.run("What budget was approved for Zephyr?")
    assert web.searched == [] and web.fetched == []


@pytest.mark.asyncio
async def test_local_only_without_folders_says_how_to_add_one(settings):
    settings.sources = "local"
    with pytest.raises(NoFolders, match="retriever add"):
        await ResearchPipeline(settings, llm=FakeLLM({}), tools=web_tools()).run("anything")


# --- commands --------------------------------------------------------------------


def test_add_remove_and_list_folders(tmp_path, folder, monkeypatch, capsys):
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "config"))
    spaced = tmp_path / "my notes"
    spaced.mkdir()
    (spaced / "a.md").write_text("# A\nhello world\n", encoding="utf-8")

    assert cli.is_command(["add", str(folder), str(spaced)])
    assert not cli.is_command(["add", "two", "numbers?"])  # a question, not a command
    cli.main(["add", str(folder), str(spaced)])
    settings = load_settings()
    assert settings.folders == [str(folder.resolve()), str(spaced.resolve())]
    assert json.loads((tmp_path / "config" / "config.env").read_text().split("RETRIEVER_FOLDERS=")[1].splitlines()[0])

    cli.main(["folders"])
    out = " ".join(capsys.readouterr().out.split())
    assert "5 files indexed" in out and "1 files indexed" in out

    assert cli.is_command(["remove", str(spaced)])
    cli.main(["remove", str(spaced)])
    assert load_settings().folders == [str(folder.resolve())]
    assert LocalIndex(Path(tmp_path / "config" / "index.sqlite3"), load_settings()).stats() == {str(folder.resolve()): 5}


@pytest.mark.asyncio
async def test_a_hosted_model_receiving_file_excerpts_is_announced(settings, index, folder):
    from retriever.endpoint import Endpoint

    settings.folders = [str(folder)]
    events = []
    llm = FakeLLM({"Plan": plan_handler, "ClaimExtraction": extract_from, "AnswerDraft": writer_handler,
                   "Review": lambda u: {"done": True, "missing": "", "follow_ups": []}})
    pipeline = ResearchPipeline(
        settings, llm=llm, tools=web_tools(), local=LocalTools(settings, settings.folders, index),
        on_event=lambda kind, message: events.append((kind, message)),
    )
    pipeline.endpoint = Endpoint(base_url="https://api.groq.com/openai/v1", model="m", api_key="k", source="configured")
    await pipeline.run("What budget was approved for Zephyr?")
    assert any(kind == "warning" and "api.groq.com" in message for kind, message in events)


# --- going to the web for what the files do not answer -----------------------------



def test_web_searches_keep_only_the_users_words_and_words_not_seen_in_files():
    user = words_of("How does the Zephyr budget compare with the industry average?")
    seen = words_of("The Zephyr budget was approved at 42,000 euros on 3 May by Ingrid Halvorsen's team.")
    assert web_safe("industry average project budget Halvorsen 42,000 euros", user, seen) == "industry average project budget"
    assert web_safe("Zephyr 42000 Halvorsen", user, seen) == ""  # the number written another way is still caught
    assert web_safe("the approved budget", user, seen) == ""  # only one useful word is left
    assert web_safe("Halvorsen team", user, set()) == "Halvorsen team"  # nothing seen in files: unchanged


def test_the_planner_sees_which_results_are_files():
    text = format_scout([SearchHit(url="file:///a", title="plan.md", snippet="budget", provider="local"),
                         SearchHit(url="https://w", title="Web", snippet="average")])
    assert text.splitlines() == ["- [your file] plan.md: budget", "- Web: average"]


def compare_plan(user):
    return {"understanding": "compare", "language": "English", "clarification_question": "", "sub_questions": [
        {"id": "S1", "question": "How does the Zephyr budget compare with the industry average?",
         "search_queries": ["Zephyr budget industry average"]}]}


def partial_extract(missing):
    def handler(user):
        if "42,000 euros" in user:  # the file
            return {"claims": [{"claim": "The Zephyr budget was approved at 42,000 euros.",
                                "quote": "The Zephyr budget was approved at 42,000 euros on 3 May", "passage_id": "P1"}],
                    "missing": missing}
        if "50,000 euros" in user:  # the web page
            return {"claims": [{"claim": "A council approved 50,000 euros.",
                                "quote": "approved by the council at 50,000 euros", "passage_id": "P1"}], "missing": None}
        return {"claims": []}
    return handler


def run_with(settings, index, folder, extract, plan=compare_plan, events=None):
    settings.folders = [str(folder)]
    web = web_tools()
    llm = FakeLLM({"Plan": plan, "ClaimExtraction": extract, "AnswerDraft": writer_handler,
                   "Review": lambda u: {"done": True, "missing": "", "follow_ups": []}})
    pipeline = ResearchPipeline(settings, llm=llm, tools=web, local=LocalTools(settings, settings.folders, index),
                                on_event=(lambda k, m: events.append(m)) if events is not None else None)
    return web, pipeline


@pytest.mark.asyncio
async def test_a_partial_answer_from_files_searches_the_web_for_the_missing_part_only(settings, index, folder):
    settings.file_privacy = "strict"
    events = []
    web, pipeline = run_with(settings, index, folder, partial_extract("industry average budget 42,000 euros"), events=events)
    report = await pipeline.run("How does the Zephyr budget compare with the industry average?")
    assert web.searched[-1] == "industry average budget"  # the file's figure was stripped
    assert [c.url.split(":")[0] for c in report.claims] == ["file", "https"]
    assert any("your files do not say: industry average budget" in m for m in events)


@pytest.mark.asyncio
async def test_files_that_answer_fully_keep_the_web_out(settings, index, folder):
    web, pipeline = run_with(settings, index, folder, partial_extract(""), plan=plan_handler)
    report = await pipeline.run("What budget was approved for Zephyr?")
    assert web.fetched == [] and [c.url.split(":")[0] for c in report.claims] == ["file"]


@pytest.mark.asyncio
async def test_the_model_reading_the_files_decides_they_are_enough_not_a_name_rule(settings, index, folder):
    """A file need not repeat every name in the question (local-wingspan, 2026-12-12: the Falcon
    file never names the company, a name rule sent it to the web, which found another Falcon)."""
    def company_plan(user):
        return {"understanding": "x", "language": "English", "clarification_question": "", "sub_questions": [
            {"id": "S1", "question": "What budget did Halvorsen Kite Works approve for Zephyr?",
             "search_queries": ["Zephyr budget approved"]}]}

    web, pipeline = run_with(settings, index, folder, partial_extract(""), plan=company_plan)
    report = await pipeline.run("What budget did Halvorsen Kite Works approve for Zephyr?")
    assert web.fetched == []
    assert [c.url.split(":")[0] for c in report.claims] == ["file"]


@pytest.mark.asyncio
async def test_local_only_records_the_gap_without_searching(settings, index, folder):
    settings.sources = "local"
    web, pipeline = run_with(settings, index, folder, partial_extract("industry average budget"))
    report = await pipeline.run("How does the Zephyr budget compare with the industry average?")
    assert web.searched == []
    assert report.findings[0].missing == "industry average budget"


# --- words from the files never reach a web search ----------------------------


def file_detail_plan(user):
    return {"understanding": "x", "language": "English", "clarification_question": "", "sub_questions": [
        {"id": "S1", "question": "What budget was approved for Zephyr?",
         "search_queries": ["Zephyr budget approved 42,000 euros 3 May", "42,000 euros"]}]}


@pytest.mark.asyncio
async def test_planned_searches_lose_the_details_the_planner_saw_in_files(settings, index, folder):
    settings.file_privacy = "strict"
    events = []
    web, pipeline = run_with(settings, index, folder, lambda u: {"claims": []}, plan=file_detail_plan, events=events)
    await pipeline.run("What budget was approved for Zephyr?")
    # after the scout's search with the question itself; the question as written comes last
    # (a real run serves it from the search cache)
    assert web.searched[1:] == ["Zephyr budget approved", "What budget was approved for Zephyr"]
    assert any("searching the web for: Zephyr budget approved" in m for m in events)


@pytest.mark.asyncio
async def test_by_default_searches_go_as_written(settings, index, folder):
    assert settings.file_privacy == "off"
    web, pipeline = run_with(settings, index, folder, lambda u: {"claims": []}, plan=file_detail_plan)
    await pipeline.run("What budget was approved for Zephyr?")
    assert web.searched[1:] == ["Zephyr budget approved 42,000 euros 3 May", "42,000 euros",
                                "What budget was approved for Zephyr?"]


@pytest.mark.asyncio
async def test_a_search_made_only_of_file_details_is_not_made(settings, index, folder):
    def plan(user):
        return {"understanding": "x", "language": "English", "clarification_question": "", "sub_questions": [
            {"id": "S1", "question": "What does the autumn launch cost?", "search_queries": ["Zephyr 42,000 euros autumn"]}]}

    settings.file_privacy = "strict"
    web, pipeline = run_with(settings, index, folder, lambda u: {"claims": []}, plan=plan)
    report = await pipeline.run("What about the launch?")
    assert web.searched == ["What about the launch?"] and web.fetched == []  # only the scout's search
    assert "would have carried words from them" in report.findings[0].note


EVAL_FOLDER = Path(__file__).resolve().parents[2] / "evals" / "folder"
EVAL_QUESTIONS = [json.loads(line) for line in (EVAL_FOLDER.parent / "folder_questions.jsonl").read_text().splitlines()]


@pytest.mark.asyncio
@pytest.mark.parametrize("item", EVAL_QUESTIONS, ids=lambda item: item["id"])
async def test_no_word_from_the_eval_folder_reaches_a_web_search(settings, tmp_path, item):
    """With file_privacy=strict, a model that copies everything it saw in the files into its
    searches still leaks nothing."""
    settings.file_privacy = "strict"
    settings.folders = [str(EVAL_FOLDER)]
    index = LocalIndex(tmp_path / "index.sqlite3", settings)

    def leaky_plan(user):
        seen = [line.removeprefix("- [your file] ") for line in user.splitlines() if line.startswith("- [your file] ")]
        return {"understanding": "x", "language": "English", "clarification_question": "", "sub_questions": [
            {"id": "S1", "question": f"{item['question']} {' '.join(seen)}"[:400],
             "search_queries": [item["question"], *seen][:3] or [item["question"]]}]}

    def leaky_extract(user):
        return {"claims": [], "missing": user[-300:]}

    web, pipeline = run_with(settings, index, EVAL_FOLDER, leaky_extract, plan=leaky_plan)
    await pipeline.run(item["question"])
    files = " ".join(p.read_text(encoding="utf-8") for p in EVAL_FOLDER.rglob("*") if p.is_file())
    private = words_of(files) - words_of(item["question"]) - _COMMON
    leaked = {q: words_of(q) & private for q in web.searched}
    assert not any(leaked.values()), leaked


@pytest.mark.asyncio
async def test_by_default_the_missing_part_goes_to_the_web_as_written(settings, index, folder):
    web, pipeline = run_with(settings, index, folder, partial_extract("industry average budget 42,000 euros"))
    await pipeline.run("How does the Zephyr budget compare with the industry average?")
    assert web.searched[-1] == "industry average budget 42,000 euros"


# --- rounds mode with folders ---------------------------------------------------------------------


def rounds_with_follow_up(seen):
    """Round 1 quotes the file and asks a follow-up; round 2 quotes the web page if it was shown."""
    import re

    from tests.unit.test_rounds import reply

    def pid(user, words):
        """The id of the shown passage holding `words`, whatever its source label (file or page)."""
        blocks = re.split(r"\n(?=\[P\d+\] )", user)
        return next(re.match(r"\[(P\d+)\]", b).group(1) for b in blocks if b.startswith("[P") and words in b)

    def handler(user):
        seen.append(user)
        if len(seen) == 1:
            return reply(facts=[("F1", pid(user, "42,000 euros"), "The Zephyr budget was approved at 42,000 euros")],
                         tldr="The Zephyr budget was 42,000 euros.", tldr_claims=["F1"],
                         follow_ups=["Where did the Zephyr office move after the old lease ended?"])
        facts = [("F1", pid(user, "50,000 euros"), "approved by the council at 50,000 euros")] if "50,000" in user else []
        return reply(facts=facts, tldr="The files say 42,000 euros; a council approved 50,000.",
                     tldr_claims=["C1", *(["F1"] if facts else [])])
    return handler


@pytest.mark.asyncio
async def test_rounds_read_the_files_first_and_a_follow_up_also_searches_the_web(settings, index, folder):
    """The model's follow-up is what the files did not answer, so it goes to the web too, after the
    files; the question itself stays in the files when they give passages (both-country, 2026-12-16)."""
    settings.folders, settings.mode, settings.max_rounds = [str(folder)], "rounds", 2
    web, seen = web_tools(), []
    pipeline = ResearchPipeline(settings, llm=FakeLLM({"RoundReply": rounds_with_follow_up(seen)}), tools=web,
                                local=LocalTools(settings, settings.folders, index))
    report = await pipeline.run("What budget was approved for Zephyr?")
    assert len(seen) == 2
    assert "Where did the Zephyr office move after the old lease ended?" in web.searched  # the follow-up went to the web
    assert "What budget was approved for Zephyr?" not in web.searched  # round 1 stayed in the files
    assert "Lyon" in seen[1]  # the files gave a new passage for the follow-up, and the web was still searched
    assert "50,000 euros" in seen[1] and "50,000 euros" not in seen[0]
    assert {c.url for c in report.claims} == {file_url(str(folder / "projects" / "plan.md")), "https://web.example/zephyr"}


@pytest.mark.asyncio
async def test_rounds_with_local_sources_only_never_touch_the_web(settings, index, folder):
    settings.folders, settings.mode, settings.max_rounds, settings.sources = [str(folder)], "rounds", 2, "local"
    web, seen = web_tools(), []
    pipeline = ResearchPipeline(settings, llm=FakeLLM({"RoundReply": rounds_with_follow_up(seen)}), tools=web,
                                local=LocalTools(settings, settings.folders, index))
    await pipeline.run("What budget was approved for Zephyr?")
    assert web.searched == [] and web.fetched == []

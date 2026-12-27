"""`retriever doctor`: check each part of the setup and say how to fix what is missing."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel

from .config import Settings, config_file
from .context import RunContext, wikimedia_user_agent
from .endpoint import NoModelServer, resolve_endpoint
from .fetch import browser_available, browser_works, fetch_document
from .llm import OpenAICompatibleLLM
from .search import PROVIDERS, enabled_providers, scraping_note

SCRAPING_MODES = {
    "auto": "auto: free search (scraping) runs while fewer than 2 search API keys work",
    "on": "on: free search and SearXNG first, search APIs with a key as the fallback",
    "off": "off: search APIs with a key and Wikipedia only, no scraping",
}
TEST_QUERY = "photosynthesis"
TEST_PAGE = "https://en.wikipedia.org/wiki/Photosynthesis"


@dataclass
class Check:
    name: str
    status: str  # "ok" | "warn" | "fail" | "info"
    detail: str
    fix: str = ""


class _Ping(BaseModel):
    ok: bool
    word: str


def _installed(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


async def run_checks(settings: Settings) -> list[Check]:
    checks: list[Check] = []
    path = config_file()
    checks.append(
        Check("Config file", "info", str(path) if path.exists() else f"none yet ({path})", "" if path.exists() else "Optional: run `retriever setup`")
    )

    async with httpx.AsyncClient(headers={"User-Agent": settings.user_agent}, follow_redirects=True) as http:
        # 1. Model server and model
        endpoint = None
        try:
            endpoint = await resolve_endpoint(settings, http)
            checks.append(Check("Model", "ok", f"{endpoint.model} at {endpoint.base_url} ({endpoint.source})"))
        except NoModelServer as exc:
            checks.append(Check("Model", "fail", str(exc).splitlines()[0], "\n".join(str(exc).splitlines()[1:]) or "Run `retriever setup`"))

        # 2. Structured output
        if endpoint:
            ctx = RunContext(settings=settings, question="doctor")
            llm = OpenAICompatibleLLM(settings, base_url=endpoint.base_url, model=endpoint.model, api_key=endpoint.api_key,
                                      server_name=endpoint.source)
            try:
                await llm.check_format()
                reply = await llm.structured(
                    ctx, system="Reply as instructed.", user='Set ok to true and word to "ready".', schema=_Ping, max_tokens=50
                )
                checks.append(Check("Structured output", "ok" if reply.ok else "warn", f"mode: {llm.mode}"))
            except Exception as exc:
                checks.append(
                    Check(
                        "Structured output",
                        "fail",
                        f"{type(exc).__name__}: {str(exc)[:160]}",
                        "Try RETRIEVER_STRUCTURED_OUTPUT=json_object, or a larger / instruction-tuned model.",
                    )
                )

        # 3. Search providers
        ctx = RunContext(settings=settings, question="doctor", http=http)
        for name in enabled_providers(settings):
            try:
                hits = await PROVIDERS[name](ctx, TEST_QUERY, 3)
                status = "ok" if hits else "warn"
                checks.append(Check(f"Search: {name}", status, f"{len(hits)} results"))
            except Exception as exc:
                fix = "Free search may be rate-limited; wait a few minutes, or add a Brave Search key via `retriever setup`." if name == "ddgs" else "Check the key / URL in `retriever setup`."
                checks.append(Check(f"Search: {name}", "fail", f"{type(exc).__name__}: {str(exc)[:160]}", fix))

        # 3b. Whether search may scrape result pages (web_scraping)
        note = scraping_note(settings)
        checks.append(Check("Web scraping", "warn" if note else "info", SCRAPING_MODES[settings.web_scraping],
                            note or "Change it with `retriever config set web_scraping on|off|auto`, or type "
                            "`scraping off` in the console"))
        checks.append(Check("Paid search", "info", "on: search APIs with a key are used" if settings.paid_search
                            else "off: no search API with a paid key is asked (brave, exa, tavily, jina)",
                            "Change it with `retriever config set paid_search true|false`, or type `paid off` in "
                            "the console"))

        # 4. Who Wikimedia is told is asking (its User-Agent policy and rate-limit tiers)
        if settings.wikimedia_contact.strip():
            checks.append(Check("Wikimedia contact", "ok", wikimedia_user_agent(settings)))
        else:
            checks.append(Check(
                "Wikimedia contact", "warn", "not set: Wikipedia and Wikidata may rate-limit you (HTTP 429)",
                "Add an email or web address of yours: `retriever setup`, or RETRIEVER_WIKIMEDIA_CONTACT"))

        # 5. Reading a page
        doc = await fetch_document(ctx, TEST_PAGE, "Photosynthesis")
        if doc:
            checks.append(Check("Reading pages", "ok", f"{len(doc.text):,} characters from {TEST_PAGE}"))
        else:
            checks.append(Check("Reading pages", "fail", f"could not read {TEST_PAGE}", "Check your internet connection or proxy."))

    # 6. Your folders
    if settings.folders:
        from .local import LocalIndex, index_path, normalize_folder

        counts = LocalIndex(index_path(settings), settings).stats()
        for folder in (normalize_folder(f) for f in settings.folders):
            found = Path(folder).exists()
            checks.append(Check(f"Folder {folder}", "ok" if found else "fail",
                                f"{counts.get(folder, 0)} files indexed" if found else "not found",
                                "" if found else f"Remove it with `retriever remove {folder}`"))
    else:
        checks.append(Check("Your folders", "info", "none", "Optional: `retriever add <folder>` to search your files first"))

    # 7. Optional upgrades
    checks.append(Check("Support check (MiniCheck)", "info", "installed" if _installed("minicheck") else "not installed",
                        "" if _installed("minicheck") else "Optional: install with the `verify` extra"))
    checks.append(await _reranker_check(settings))
    checks.append(await _browser_check())
    return checks


async def _browser_check() -> Check:
    """Started for real: playwright being installed says nothing about there being a browser it can use."""
    name = "Browser for script-heavy pages"
    if not browser_available():
        return Check(name, "info", "not installed", "Optional: install with the `browser` extra")
    if found := await browser_works():
        return Check(name, "ok", found)
    return Check(name, "warn", "none could be started", "Install Brave, Chrome or Edge, or run `retriever setup`")


async def _reranker_check(settings) -> Check:
    """The cross-encoder that picks pages and passages: loaded once here, so the first run does not wait
    for its download."""
    if settings.rerank == "auto":
        found = _installed("sentence_transformers")
        return Check("Reranker", "info", "installed" if found else "not installed",
                     "" if found else "Optional: install with the `rerank` extra, or set rerank = \"onnx\"")
    if settings.rerank == "off" and settings.page_rerank == "off":
        return Check("Reranker", "info", "off", "")
    import asyncio

    from .cross_encoder import load_cross_encoder

    model = await asyncio.to_thread(load_cross_encoder, settings.rerank_onnx_model, settings.rerank_onnx_file,
                                    settings.rerank_onnx_tokenizer)
    if model is None:
        return Check("Reranker", "warn", f"could not load {settings.rerank_onnx_model}/{settings.rerank_onnx_file}",
                     "Pages and passages keep the search and keyword order. Check the connection to Hugging Face, "
                     "or set RETRIEVER_RERANK_ONNX_MODEL to a local folder.")
    return Check("Reranker", "ok", f"{settings.rerank_onnx_model}/{settings.rerank_onnx_file}")


def print_checks(checks: list[Check]) -> bool:
    from rich.console import Console

    console = Console()
    marks = {"ok": "[green]✓[/green]", "warn": "[yellow]![/yellow]", "fail": "[red]✗[/red]", "info": "[dim]·[/dim]"}
    for c in checks:
        console.print(f"{marks[c.status]} [bold]{c.name}[/bold]: {c.detail}", highlight=False)
        if c.fix:
            for line in c.fix.splitlines():
                console.print(f"    [dim]{line}[/dim]", highlight=False)
    ok = not any(c.status == "fail" for c in checks)
    console.print("\n[green]Ready.[/green]" if ok else "\n[red]Fix the items marked ✗ above.[/red]")
    return ok

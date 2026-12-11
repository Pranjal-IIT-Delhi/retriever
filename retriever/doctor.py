"""`retriever doctor`: check each part of the setup and say how to fix what is missing."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel

from .config import Settings, config_file
from .context import RunContext
from .endpoint import NoModelServer, resolve_endpoint
from .fetch import browser_available, fetch_document
from .llm import OpenAICompatibleLLM
from .search import PROVIDERS, enabled_providers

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
            llm = OpenAICompatibleLLM(settings, base_url=endpoint.base_url, model=endpoint.model, api_key=endpoint.api_key)
            try:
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

        # 4. Reading a page
        doc = await fetch_document(ctx, TEST_PAGE, "Photosynthesis")
        if doc:
            checks.append(Check("Reading pages", "ok", f"{len(doc.text):,} characters from {TEST_PAGE}"))
        else:
            checks.append(Check("Reading pages", "fail", f"could not read {TEST_PAGE}", "Check your internet connection or proxy."))

    # 5. Your folders
    if settings.folders:
        from .local import LocalIndex, index_path, normalize_folder

        counts = LocalIndex(index_path(settings), settings).stats()
        for folder in (normalize_folder(f) for f in settings.folders):
            found = Path(folder).is_dir()
            checks.append(Check(f"Folder {folder}", "ok" if found else "fail",
                                f"{counts.get(folder, 0)} files indexed" if found else "not found",
                                "" if found else f"Remove it with `retriever remove {folder}`"))
    else:
        checks.append(Check("Your folders", "info", "none", "Optional: `retriever add <folder>` to search your files first"))

    # 6. Optional upgrades
    checks.append(Check("Support check (MiniCheck)", "info", "installed" if _installed("minicheck") else "not installed",
                        "" if _installed("minicheck") else "Optional: install with the `verify` extra"))
    checks.append(Check("Reranker", "info", "installed" if _installed("sentence_transformers") else "not installed",
                        "" if _installed("sentence_transformers") else "Optional: install with the `rerank` extra"))
    checks.append(Check("Browser for script-heavy pages", "info", "installed" if browser_available() else "not installed",
                        "" if browser_available() else "Optional: install with the `browser` extra, then `retriever setup`"))
    return checks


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

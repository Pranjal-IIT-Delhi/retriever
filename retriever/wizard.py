"""`retriever setup`: a short interactive setup that writes the user config file."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import httpx
from rich.console import Console
from rich.prompt import Confirm, Prompt

from .config import config_file
from .endpoint import choose_model, detect_local_servers, is_chat_model, list_models
from .fetch import browser_available, browser_works

HOSTED = {
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1"),
    "openai": ("OpenAI", "https://api.openai.com/v1"),
}

console = Console()


def read_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    return values


def write_config(path: Path, updates: dict[str, str | None]) -> None:
    """Merge `updates` into the config file. A value of None (or "") removes the key."""
    values = read_config(path)
    for key, value in updates.items():
        if value:
            values[key] = value
        else:
            values.pop(key, None)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "# Written by `retriever setup`. Edit freely; see docs/configuration.md.\n"
    body += "".join(f"{k}={v}\n" for k, v in sorted(values.items()))
    path.write_text(body, encoding="utf-8")
    if os.name == "posix":
        path.chmod(0o600)  # may contain API keys


def _pick(options: list[str], prompt: str, default: int = 1) -> int:
    for i, option in enumerate(options, 1):
        console.print(f"  [bold]{i}[/bold]) {option}")
    choices = [str(i) for i in range(1, len(options) + 1)]
    return int(Prompt.ask(prompt, choices=choices, default=str(default), show_choices=False)) - 1


async def _model_step() -> dict[str, str | None]:
    console.print("\n[bold cyan]1/3 Language model[/bold cyan]")
    async with httpx.AsyncClient() as http:
        servers = await detect_local_servers(http)
    options: list[tuple[str, dict[str, str | None]]] = []
    for name, url, models in servers:
        for model in [m for m in models if is_chat_model(m)]:
            options.append((f"{model}  [dim]({name}, local)[/dim]", {"RETRIEVER_LLM_BASE_URL": url, "RETRIEVER_LLM_MODEL": model, "RETRIEVER_LLM_API_KEY": None}))
    if servers:
        console.print("Found a local model server." if options else "Found a local server, but it has no chat model yet.")
    else:
        console.print("No local model server found. (Install Ollama from https://ollama.com for free local models.)")
    options.append(("Detect automatically each time  [dim](no fixed model)[/dim]", {"RETRIEVER_LLM_BASE_URL": None, "RETRIEVER_LLM_MODEL": None, "RETRIEVER_LLM_API_KEY": None}))
    options.append(("Hosted API: OpenRouter", {"provider": "openrouter"}))
    options.append(("Hosted API: OpenAI", {"provider": "openai"}))
    options.append(("Other OpenAI-compatible server", {"provider": "other"}))
    choice = options[_pick([label for label, _ in options], "Choose")][1]
    if "provider" not in choice:
        return choice

    provider = choice["provider"]
    if provider == "other":
        url = Prompt.ask("Server URL (ending in /v1)").strip().rstrip("/")
    else:
        url = HOSTED[provider][1]
    key = Prompt.ask("API key", password=True).strip()
    async with httpx.AsyncClient() as http:
        models = await list_models(http, url, key, timeout=10) or []
    suggestion = choose_model(models) or ""
    model = Prompt.ask("Model name" + (f" ({len(models)} available)" if models else ""), default=suggestion or None)
    return {"RETRIEVER_LLM_BASE_URL": url, "RETRIEVER_LLM_MODEL": (model or "").strip(), "RETRIEVER_LLM_API_KEY": key}


def _search_step(current: dict[str, str]) -> dict[str, str | None]:
    console.print("\n[bold cyan]2/3 Search[/bold cyan]")
    console.print("Free search works with no setup but can be rate-limited under heavy use.")
    console.print("Optional: a Brave Search API key (https://brave.com/search/api) or your own SearXNG URL.")
    brave = Prompt.ask("Brave Search API key (Enter to skip)", password=True, default="").strip()
    searx = Prompt.ask("SearXNG URL (Enter to skip)", default=current.get("RETRIEVER_SEARXNG_URL", "")).strip()
    console.print("Wikipedia and Wikidata ask programs for a way to reach whoever runs them, and rate-limit those "
                  "that give none (HTTP 429). It is sent to Wikimedia only.")
    contact = Prompt.ask("Your email or web address for Wikimedia (Enter to skip)",
                         default=current.get("RETRIEVER_WIKIMEDIA_CONTACT", "")).strip()
    updates: dict[str, str | None] = {"RETRIEVER_SEARXNG_URL": searx or None, "RETRIEVER_WIKIMEDIA_CONTACT": contact or None}
    if brave:
        updates["RETRIEVER_BRAVE_API_KEY"] = brave
    return updates


def _budget_step(current: dict[str, str]) -> dict[str, str | None]:
    console.print("\n[bold cyan]3/3 Default model budget[/bold cyan]")
    console.print("small: fewest model calls, no follow-ups · standard: balanced · large: more calls and follow-up rounds")
    console.print("(search reads the same pages at any budget)")
    budget = Prompt.ask("Budget", choices=["small", "standard", "large"], default=current.get("RETRIEVER_BUDGET", "standard"))
    return {"RETRIEVER_BUDGET": None if budget == "standard" else budget, "RETRIEVER_DEPTH": None}


def _browser_step() -> None:
    if not browser_available() or asyncio.run(browser_works()):
        return
    if Confirm.ask("\nThe browser extra is installed, but no browser it can use. Download headless Chromium (~150 MB)?",
                   default=True):
        subprocess.run([sys.executable, "-m", "playwright", "install", "--only-shell", "chromium"], check=False)


def run_setup() -> None:
    path = config_file()
    current = read_config(path)
    console.print(f"[bold]retriever setup[/bold]  [dim](writes {path})[/dim]")
    updates: dict[str, str | None] = {}
    updates.update(asyncio.run(_model_step()))
    updates.update(_search_step(current))
    updates.update(_budget_step(current))
    write_config(path, updates)
    console.print(f"\n[green]Saved {path}[/green]")
    _browser_step()
    if Confirm.ask("Run `retriever doctor` to check everything now?", default=True):
        from .config import load_settings
        from .doctor import print_checks, run_checks

        print_checks(asyncio.run(run_checks(load_settings())))

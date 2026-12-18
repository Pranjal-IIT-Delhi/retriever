"""Find the language model to use.

With no configuration, retriever looks for a model server running on this computer
(Ollama, LM Studio, llama.cpp, vLLM) and uses the first chat model it offers. A configured
`RETRIEVER_LLM_BASE_URL` and the model picked in the console (the config file's `RETRIEVER_LLM_MODEL`)
always win.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

import httpx

from .config import Settings

LOCAL_SERVERS: list[tuple[str, str]] = [
    ("Ollama", "http://localhost:11434/v1"),
    ("LM Studio", "http://localhost:1234/v1"),
    ("llama.cpp", "http://localhost:8080/v1"),
    ("vLLM", "http://localhost:8000/v1"),
]

# Models a server may list that cannot hold a conversation.
NON_CHAT_MARKERS = ("embed", "rerank", "whisper", "tts", "clip", "bge-", "minilm")

SETUP_HELP = (
    "No language model found.\n"
    "  * Local and free: install Ollama (https://ollama.com), then run: ollama pull qwen2.5:7b-instruct\n"
    "  * Hosted: run `retriever setup` and choose OpenRouter, OpenAI or another provider."
)


class NoModelServer(RuntimeError):
    """No usable language model could be found or reached."""


@dataclass
class Endpoint:
    base_url: str
    model: str
    api_key: str
    source: str
    models: list[str] = field(default_factory=list)


def is_chat_model(name: str) -> bool:
    low = name.lower()
    return not any(marker in low for marker in NON_CHAT_MARKERS)


def choose_model(models: list[str]) -> str | None:
    for name in models:
        if is_chat_model(name):
            return name
    return None


async def list_models(http: httpx.AsyncClient, base_url: str, api_key: str, timeout: float = 3.0) -> list[str] | None:
    """Model ids the server offers, or None if it is not an OpenAI-compatible server we can reach."""
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        resp = await http.get(base_url.rstrip("/") + "/models", headers=headers, timeout=timeout)
        if resp.status_code != 200:
            return None
        data = resp.json().get("data")
    except (httpx.HTTPError, ValueError, AttributeError):
        return None
    if not isinstance(data, list):
        return None
    return [str(m.get("id")) for m in data if isinstance(m, dict) and m.get("id")]


def model_limits(entry: dict) -> str:
    """What a /models entry says a model can take, in a few words: its context window and longest
    reply, under the names servers use (Groq, OpenRouter, vLLM, LM Studio); "" when it says neither."""
    top = entry.get("top_provider") if isinstance(entry.get("top_provider"), dict) else {}
    window = next((entry.get(k) for k in ("context_window", "context_length", "max_model_len", "max_context_length")
                   if isinstance(entry.get(k), int)), None) or top.get("context_length")
    reply = next((entry.get(k) for k in ("max_completion_tokens", "max_output_tokens")
                  if isinstance(entry.get(k), int)), None) or top.get("max_completion_tokens")

    def size(n: int) -> str:
        return f"{n // 1000}k" if n >= 1000 else str(n)

    parts = ([f"{size(window)} context"] if isinstance(window, int) else []) + (
        [f"{size(reply)} reply"] if isinstance(reply, int) else [])
    return " · ".join(parts)


async def list_model_details(base_url: str, api_key: str, timeout: float = 8.0) -> list[tuple[str, str]] | None:
    """(model id, its limits) for each chat model the server lists, or None if it cannot be reached."""
    try:
        async with httpx.AsyncClient() as http:
            headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
            resp = await http.get(base_url.rstrip("/") + "/models", headers=headers, timeout=timeout)
        if resp.status_code != 200:
            return None
        data = resp.json().get("data")
    except (httpx.HTTPError, ValueError, AttributeError):
        return None
    if not isinstance(data, list):
        return None
    found = [(str(m["id"]), model_limits(m)) for m in data if isinstance(m, dict) and m.get("id")]
    return sorted((m for m in found if is_chat_model(m[0])), key=lambda m: m[0].lower())


async def detect_local_servers(http: httpx.AsyncClient) -> list[tuple[str, str, list[str]]]:
    """All local servers that answered, in preference order: (name, base_url, models)."""
    results = await asyncio.gather(*(list_models(http, url, "", timeout=1.5) for _, url in LOCAL_SERVERS))
    return [(name, url, models) for (name, url), models in zip(LOCAL_SERVERS, results) if models is not None]


async def resolve_endpoint(settings: Settings, http: httpx.AsyncClient | None = None) -> Endpoint:
    own_client = http is None
    http = http or httpx.AsyncClient()
    try:
        return await _resolve(settings, http)
    finally:
        if own_client:
            await http.aclose()


async def _resolve(settings: Settings, http: httpx.AsyncClient) -> Endpoint:
    key = settings.llm_api_key
    if settings.llm_base_url:
        url = settings.llm_base_url.rstrip("/")
        if settings.llm_model:
            return Endpoint(url, settings.llm_model, key, "configured")
        models = await list_models(http, url, key)
        if models is None:
            raise NoModelServer(
                f"Could not reach a model server at {url}.\n"
                "Check that it is running, or name the model with `retriever config set llm_model NAME` if the "
                "server cannot list its models."
            )
        model = choose_model(models)
        if not model:
            raise NoModelServer(f"The server at {url} offers no chat model. "
                                "Name one with `retriever config set llm_model NAME`.")
        return Endpoint(url, model, key, "configured server, model picked automatically", models)

    found = await detect_local_servers(http)
    for name, url, models in found:
        model = settings.llm_model or choose_model(models)
        if model:
            return Endpoint(url, model, key, f"detected {name}", models)
    if found:
        name, url, _ = found[0]
        hint = "ollama pull qwen2.5:7b-instruct" if name == "Ollama" else "load a model in it"
        raise NoModelServer(f"{name} is running at {url} but has no chat model. Run: {hint}")
    raise NoModelServer(SETUP_HELP)

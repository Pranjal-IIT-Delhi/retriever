"""Runtime settings, read from environment variables or a local `.env` file.

Everything here is either a connection setting or a *safety limit* (a budget).
None of these values decide what kind of question was asked or how to answer
it: those decisions are made by the model in the planner and reviewer.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SKIP_DOMAINS = [
    # Video and social sites whose pages carry little extractable text.
    "youtube.com",
    "youtu.be",
    "vimeo.com",
    "tiktok.com",
    "instagram.com",
    "facebook.com",
    "x.com",
    "twitter.com",
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Language model (any OpenAI-compatible server: Ollama, vLLM, llama.cpp, OpenRouter, OpenAI...) ---
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = "not-needed"
    llm_model: str = "qwen2.5:7b-instruct"
    llm_concurrency: int = Field(default=4, ge=1, le=64, description="Model calls allowed in flight at once")
    llm_timeout: float = Field(default=180.0, ge=5)
    structured_output: Literal["auto", "json_schema", "json_object"] = "auto"
    llm_log_file: str = Field(default="", description="Optional JSONL file recording every model call")

    # --- Budgets (safety limits, not decisions) ---
    max_llm_calls: int = Field(default=60, ge=5, le=2000)
    max_subquestions: int = Field(default=6, ge=1, le=50)
    max_review_rounds: int = Field(default=2, ge=0, le=10)
    max_followups_per_round: int = Field(default=3, ge=0, le=20)

    # --- Search ---
    search_providers: list[str] = Field(default_factory=lambda: ["exa", "tavily", "jina", "searxng", "ddgs"])
    search_results_per_query: int = Field(default=6, ge=1, le=20)
    search_timeout: float = Field(default=15.0, ge=2)
    exa_api_key: str = ""
    tavily_api_key: str = ""
    jina_api_key: str = ""
    searxng_url: str = Field(default="", description="Base URL of a self-hosted SearXNG instance")

    # --- Fetching pages ---
    pages_per_subquestion: int = Field(default=5, ge=1, le=20)
    fetch_concurrency: int = Field(default=8, ge=1, le=64)
    per_host_concurrency: int = Field(default=2, ge=1, le=16)
    fetch_timeout: float = Field(default=15.0, ge=2)
    max_page_bytes: int = Field(default=8_000_000, ge=100_000)
    max_pdf_pages: int = Field(default=60, ge=1)
    min_document_chars: int = Field(default=200, ge=0)
    reader_fallback: Literal["jina", "none"] = Field(
        default="jina", description="Retry pages that fail locally through the Jina Reader service"
    )
    user_agent: str = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0 Safari/537.36 retriever-research-agent"
    )
    skip_domains: list[str] = Field(default_factory=lambda: list(DEFAULT_SKIP_DOMAINS))

    # --- Evidence selection ---
    passage_words: int = Field(default=120, ge=30, le=600)
    bm25_candidates: int = Field(default=30, ge=1, le=500)
    passages_per_subquestion: int = Field(default=8, ge=1, le=50)
    max_passages_per_source: int = Field(default=3, ge=1, le=50)
    rerank: Literal["auto", "off"] = "auto"
    rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # --- Claim verification ---
    quote_match_threshold: float = Field(default=90.0, ge=50, le=100)
    min_quote_words: int = Field(default=4, ge=1)
    support_check: Literal["auto", "minicheck", "llm", "off"] = "auto"
    minicheck_model: str = "flan-t5-large"
    support_threshold: float = Field(default=0.5, ge=0, le=1)


def load_settings(**overrides) -> Settings:
    return Settings(**overrides)

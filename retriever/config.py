"""Runtime settings.

Settings are read, in increasing priority, from: the user config file written by
`retriever setup`, a `.env` file in the current folder, environment variables prefixed
`RETRIEVER_`, and finally explicit arguments (such as `--budget`).

Everything here is a connection setting or a *budget*. None of these values decide what
kind of question was asked or how to answer it: the model decides that.

Most people need none of this: the model server and model are detected automatically,
and `RETRIEVER_BUDGET` (small / standard / large) sets all the model's budgets at once.
Discovery (search, pages, passages) is code and always reads the same amount: its settings
below are fixed values, not tied to a budget.
"""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# HHEM-2.1-Open as ONNX fp16 (220 MB), made from vectara/hallucination_evaluation_model at revision
# de9a5e6b and checked against it (99.7% the same verdicts on 300 RAGTruth pairs); the repository
# holds the export script. Pinned: a change to the repository needs a release of retriever.
# MS MARCO MiniLM-L6 (Apache-2.0) as int8 ONNX, 23 MB, pinned. On 2026-12-19 (evals/passage_bench.py, scored
# against the question alone) it put the answer in passage 1 for 62% of 198 CRAG web questions against 50%
# for jina-reranker-v1-turbo-en (the default from 2026-12-15, chosen on 20 SimpleQA questions), and the same
# on 152 of our questions' Wikipedia pages (59%); same speed on 4 cores. Its int8 export is per CPU family.
RERANK_ONNX_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2@233902d25c440f23af6f7d6e94d2946bac0bee0a"
# ddgs is deprecated (2026-12-19): SearXNG (searxng.py) answered better on older48 (top 3 41 and 41 against
# 38 and 38 for Yandex through ddgs); it runs only when search_providers lists it.
# Free search engines asked by default (ddgs_backends). Probe of 2026-12-17 (evals/probe_ddgs_engines.py,
# 10 SimpleQA questions per engine, from a cloud container): only Yandex answered every search (6 of 10
# with the answer in its results). Brave answered HTTP 429 to 8 or 9 of 10 (and its links came back as
# relative "/go/v1/..." redirects, unreadable), DuckDuckGo 202, Google and Mojeek 403, Yahoo 500 to 7;
# Bing answered without a block but searched one word of each query (dictionary pages for "many",
# "first"), with no answer in 20 searches. ddgs's own wikipedia engine is left out: the wikipedia
# provider (Wikipedia's API) covers it. Grokipedia's pages are in skip_domains. Engines blocked from a
# cloud address may answer from a home one: probe there before adding them.
DEFAULT_DDGS_BACKENDS = ("yandex",)
RERANK_ONNX_FILE = ("onnx/model_qint8_arm64.onnx" if platform.machine().lower() in ("arm64", "aarch64")
                    else "onnx/model_quint8_avx2.onnx")
# gte-reranker-modernbert-base (Apache-2.0) as int8 ONNX, 151 MB: the optional second pass (second_rerank).
SECOND_RERANK_ONNX_MODEL = "Alibaba-NLP/gte-reranker-modernbert-base@f7481e6055501a30fb19d090657df9ec1f79ab2c"
SECOND_RERANK_ONNX_FILE = "onnx/model_int8.onnx"
HHEM_MODEL = "pranjal278/hhem-2.1-open-onnx@04e4b5f7de1d6275c0535a5852eacc671eb2b8d4"
HHEM_TOKENIZER = "google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2"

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
    # AI-generated encyclopedia: not primary evidence for a verified quote.
    "grokipedia.com",
]

# Fiction, fan writing, alternate history and satire: pages that state made-up things as if they
# were true. An entry is a site (it covers its subdomains) or a site and path ("reddit.com/r/x").
DEFAULT_UNRELIABLE_SOURCES = [
    # fan wikis and fan fiction
    "fandom.com",
    "wikia.com",
    "wikia.org",
    "archiveofourown.org",
    "fanfiction.net",
    "fictionpress.com",
    "wattpad.com",
    "royalroad.com",
    "scribblehub.com",
    "tvtropes.org",
    # alternate history
    "alternatehistory.com",
    "althistory.fandom.com",
    "reddit.com/r/althistory",
    "reddit.com/r/imaginarymaps",
    # writing prompts and stories
    "reddit.com/r/writingprompts",
    "reddit.com/r/nosleep",
    "reddit.com/r/hfy",
    "reddit.com/r/shortstories",
    # satire
    "theonion.com",
    "babylonbee.com",
    "clickhole.com",
    "thebeaverton.com",
    "newsthump.com",
    "thedailymash.co.uk",
    "waterfordwhispersnews.com",
    "theshovel.com.au",
    "duffelblog.com",
    "reductress.com",
    "newsbiscuit.com",
    "the-postillon.com",
    "der-postillon.com",
    "legorafi.fr",
    "elmundotoday.com",
    "worldnewsdailyreport.com",
    "empirenews.net",
    "nationalreport.net",
]

Budget = Literal["small", "standard", "large"]

# Each budget is a set of limits on the model: calls, tokens, sub-questions, rounds. Settings given
# explicitly always win over the preset. Discovery is not in it: it reads the same pages and
# passages at any budget (pages_per_subquestion 5, page_candidates 12, passages_per_subquestion 8).
# On the saved fixtures the smaller "quick" values lost answers and saved little (docs/history.md,
# working notes, Phase 6).
BUDGET_PRESETS: dict[str, dict[str, int]] = {
    "small": {"max_llm_calls": 20, "max_run_tokens": 40_000, "max_subquestions": 2, "max_review_rounds": 0,
              "max_rounds": 1},
    "standard": {"max_llm_calls": 50, "max_run_tokens": 120_000, "max_subquestions": 4, "max_review_rounds": 1,
                 "max_rounds": 2},
    "large": {"max_llm_calls": 120, "max_run_tokens": 300_000, "max_subquestions": 8, "max_review_rounds": 3,
              "max_rounds": 4},
}


def config_dir() -> Path:
    """Per-user folder for the config file written by `retriever setup`."""
    if override := os.environ.get("RETRIEVER_CONFIG_DIR"):
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "retriever"


def config_file() -> Path:
    return config_dir() / "config.env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RETRIEVER_", env_file_encoding="utf-8", extra="ignore")

    # --- How much the model may do: sets the model budgets below at once (not discovery) ---
    budget: Budget = "standard"

    # --- Language model (any OpenAI-compatible server: Ollama, LM Studio, vLLM, llama.cpp, OpenRouter, OpenAI) ---
    llm_base_url: str = Field(default="", description="Empty: detect a local server automatically")
    llm_api_key: str = "not-needed"
    # --- Fallback model (Phase 10): a plain answer, labelled as not checked, for what no source answered ---
    model_fallback: bool = Field(
        default=True,
        description="yes: when a fallback model is set (fallback_llm_base_url and fallback_llm_model, its key in "
        "fallback_llm_api_key), each part of the question no source answered gets one plain call to it, shown as "
        "'From an external model, not checked against a source', never cited or counted as verified; no: never",
    )
    fallback_llm_base_url: str = Field(default="", description="The fallback model's server (OpenAI-compatible)")
    fallback_llm_model: str = Field(default="", description="The fallback model's name at that server")
    fallback_llm_api_key: str = Field(default="", description="The fallback model's key; keep it in .env, never in git")
    fallback_max_calls: int = Field(default=3, ge=1, description="At most this many fallback calls a question")
    # --- Follow-up questions (Phase 12): a conversation in the console and `retriever web` ---
    question_session: Literal["same", "new"] = Field(
        default="same",
        description="How the console runs its questions. same: all in one session, an open model connection used "
        "again (it closes after 5 idle seconds). new: each question in a session of its own, with a new connection closed when it ends. What "
        "earlier questions found is remembered either way (follow_ups)",
    )
    follow_ups: bool = Field(
        default=True,
        description="yes: a question asked after an answer is a follow-up: one small model call rewrites it to "
        "stand alone and decides whether it needs a search, reworks the last answer, or is answered by facts the "
        "conversation already verified; no: every question stands alone",
    )
    carried_facts: int = Field(
        default=8, ge=0, le=30,
        description="A follow-up carries at most this many facts verified earlier in the conversation, the ones the "
        "cross-encoder ranks highest against it",
    )
    page_cache_turns: int = Field(
        default=3, ge=0, le=20,
        description="Pages read in the last this many turns stay in memory; a follow-up chooses its passages from "
        "them as well as from its own search's pages",
    )
    page_cache_pages: int = Field(default=60, ge=0, le=1000,
                                  description="At most this many pages in that cache, oldest dropped first")
    llm_model: str = Field(default="", description="Empty: use the first chat model the server offers. Picked in "
                           "the console's menu (or `retriever config set llm_model NAME`) and read from the config "
                           "file only: RETRIEVER_LLM_MODEL in ./.env or the environment is ignored")
    llm_concurrency: int = Field(default=4, ge=1, le=64, description="Model calls allowed in flight at once")
    llm_timeout: float = Field(default=180.0, ge=5)
    llm_rate_limit_wait: float = Field(
        default=300.0, ge=0, description="Longest total wait (seconds) on the provider's rate limits for one call"
    )
    structured_output: Literal["auto", "json_schema", "strict", "json_object"] = Field(
        default="auto",
        description="How a model is given the shape of its reply. auto: what a short check (a few hundred tokens, once "
        "for each model) found to work, kept in model_formats; json_schema: beside the messages; strict: beside "
        "them and enforced by the server; json_object: in the prompt",
    )
    model_formats: dict[str, Literal["json_schema", "strict", "json_object_schema", "json_object"]] = Field(
        default_factory=dict,
        description="What structured_output=auto uses for each model, as \"server model\": found when a model is first "
        "used and written here; change an entry to choose yourself, remove it to have it checked again",
    )
    model_notes: dict[str, dict[str, str | int]] = Field(
        default_factory=dict,
        description="What else was learned about each model, written here so it is learned once: the options it "
        "refuses, the largest schema it takes, how often its format failed in a row, and a local server's version "
        "(a new version has the model checked again). Remove an entry to forget it",
    )
    mode: Literal["plan", "framework", "rounds"] = Field(
        default="rounds",
        description="rounds (the default since 2026-12-18): code "
        "finds the passages, and one model call a round copies the quotes it relies on, writes or extends the "
        "answer, states what the question assumes and asks follow-up questions, which code researches for the "
        "next round; plan: the model plans the research and extracts facts; framework (experimental): the question "
        "is matched to a fixed template whose slots code searches for and a small reader fills, with the model only "
        "classifying and writing",
    )
    mock_llm: bool = Field(
        default=False,
        description="Search only: discovery and extraction run (code makes the queries, searches, reads the pages "
        "and selects the passages, as round 1 of rounds mode does), and the model is never called. The answer "
        "lists the passages found with their sources instead of a written answer. No model server is needed. "
        "When set nowhere, it is on while no model key (llm_api_key) is set and no model is picked: the console's "
        "model row then shows mock, and picking a model there turns it off",
    )
    reader_model: str = Field(
        default="onnx-community/roberta-base-squad2-ONNX",
        description="Framework mode: the extractive reader (SQuAD 2.0, ONNX) on Hugging Face. Empty: no reader",
    )
    reader_file: str = Field(
        default="onnx/model_fp16.onnx",
        description="The ONNX file in that repository (fp16: half the download, the same answers as fp32 on SQuAD 2.0)",
    )
    reader_min_score: float = Field(
        default=0.0, description="Framework mode: how far a span must score above the reader's 'no answer' to count"
    )
    prompt_cache: Literal["auto", "off"] = Field(
        default="auto",
        description="auto: send a cache hint to servers known to take one (OpenAI: prompt_cache_key; a detected "
        "llama.cpp: cache_prompt), and count the cached input tokens the server reports; off: send no hint",
    )
    llm_reasoning: Literal["auto", "default"] = Field(
        default="auto",
        description="auto: ask the server to skip hidden reasoning on mechanical steps (extraction, checks); "
        "default: never send reasoning settings",
    )
    llm_log_file: str = Field(default="", description="Optional JSONL file recording every model call")

    # --- Model budgets (safety limits, not decisions); defaults are the "standard" budget ---
    max_llm_calls: int = Field(default=50, ge=5, le=2000)
    max_run_tokens: int = Field(
        default=120_000, ge=0, le=10_000_000,
        description="Model tokens (prompt and reply) one question may use; research stops at 75% so the answer "
        "can still be written and checked. 0: no limit",
    )
    max_subquestions: int = Field(default=4, ge=1, le=50)
    max_review_rounds: int = Field(default=1, ge=0, le=10)
    max_rounds: int = Field(
        default=2, ge=1, le=10, description="Rounds mode: model calls (rounds) at most; each later round researches "
        "the previous round's follow-up questions")
    max_followups_per_round: int = Field(default=3, ge=0, le=20)

    # --- Search ---
    search_providers: list[str] = Field(
        default_factory=lambda: ["brave", "searxng", "exa", "tavily", "jina", "wikipedia"],
        description="The providers asked, all at once (each only with its key, or for searxng a server). ddgs "
        "(free search) is deprecated: not listed by default, and left out by the menu's search with; it still "
        "runs when listed here",
    )
    search_fallback: list[str] = Field(
        default_factory=lambda: ["wikipedia"],
        description="Free providers asked when every provider in search_providers found nothing or failed "
        "(wikipedia; ddgs, deprecated, only when listed)",
    )
    ddgs_primary: Literal["auto", "always"] = Field(
        default="auto",
        description="auto: free search (ddgs) runs beside the others only while fewer than 2 web search "
        "providers with a key (brave, searxng, exa, tavily, jina) are working, and is otherwise kept for "
        "search_fallback; always: it runs on every search",
    )
    web_scraping: Literal["auto", "on", "off"] = Field(
        default="auto",
        description="Search by scraping public result pages: free search (ddgs) and a SearXNG server. off: never; "
        "only the search APIs with a key (brave, exa, tavily, jina) and Wikipedia's API are asked. on: free search "
        "and SearXNG are asked first, beside Wikipedia, and the search APIs with a key only when they found nothing "
        "or failed (the paid fallback). auto: free search runs beside the search APIs while fewer than 2 of them "
        "work, and is otherwise kept for search_fallback (see ddgs_primary)",
    )
    paid_search: bool = Field(
        default=True,
        description="Use the search APIs that take a key and charge for it (brave, exa, tavily, jina). false: they "
        "are never asked, even as the fallback, and the Jina Reader is used without your key (its free, slower "
        "tier); only free search (ddgs), a SearXNG server and Wikipedia's API search",
    )
    ddgs_backends: list[str] = Field(
        default_factory=lambda: list(DEFAULT_DDGS_BACKENDS),
        description="Deprecated, with ddgs (used only when search_providers lists ddgs). The engines free search "
        "(ddgs) asks, each on its own and all at once, their results fused: "
        "brave, duckduckgo, bing, google, mojeek, yahoo, yandex, startpage, wikipedia, grokipedia. An engine "
        "that fails or blocks does not stop the others. [\"auto\"]: ddgs picks (Wikipedia and Grokipedia first, "
        "then others, two at a time, until it has enough results)",
    )
    wikipedia_language: str = Field(default="en", description="Wikipedia edition the wikipedia provider searches")
    search_results_per_query: int = Field(
        default=6, ge=1, le=20,
        description="Results each search API is asked for per query (a query keeps up to page_candidates, merged "
        "from every provider; the free scrapers are asked for that many)",
    )
    search_timeout: float = Field(default=15.0, ge=2)
    ddgs_retries: int = Field(default=2, ge=0, le=6, description="Retries with backoff when free search is rate-limited")
    ddgs_concurrency: int = Field(default=2, ge=1, le=8, description="Free searches in flight at once")
    brave_api_key: str = ""
    exa_api_key: str = ""
    tavily_api_key: str = ""
    jina_api_key: str = ""
    searxng_url: str = Field(default="", description="Base URL of a self-hosted SearXNG instance")
    searxng_local: bool = Field(
        default=False, description="Run a SearXNG server on this computer (searxng.py), started with each "
        "session and stopped on exit. Installed only from the menu's engine row, after asking (about 120 MB, an "
        "environment of its own, with uv); a search never installs it. searxng_url, when set, is used instead")
    searxng_engines: list[str] = Field(
        default_factory=lambda: ["yandex", "duckduckgo"],
        description="The engines the local SearXNG asks: yandex, duckduckgo, google, brave, qwant. Yandex gets both "
        "of a question's searches (as written, and its keywords), at most 2 at once; the others the question as "
        "written, one at a time. One that blocks is suspended by SearXNG and does not stop the others. On a home "
        "PC (2026-12-27) Google, Brave and Qwant refused the first search. Bing is not offered: its results were "
        "unrelated to the search")
    engine_check: Literal["rest", "solve"] = Field(
        default="rest",
        description="When an engine of the local SearXNG refuses or asks for a human check (a CAPTCHA). rest: it is "
        "left alone for a while (3 minutes, an hour after a CAPTCHA), also across sessions. solve: a browser window "
        "opens and you solve the check (google, duckduckgo; needs the `browser` extra), within the limits "
        "below; the engine is then searched in that window. Google's terms do not allow automated searches: for "
        "light personal use")
    checks_per_run: int = Field(default=2, ge=2, le=50, description="Most checks shown to you in one run: a question, "
                                "or a whole question set. The strictest of the three limits wins")
    checks_per_2_runs: int = Field(default=2, ge=2, le=100, description="Most checks in 2 runs in a row")
    checks_per_5_runs: int = Field(default=3, ge=3, le=250, description="Most checks in 5 runs in a row")
    check_wait: float = Field(default=60.0, ge=15, le=600, description="Seconds a check waits for you; then the engine "
                              "rests and the search goes on without it")
    searxng_dir: str = Field(default="", description="Folder of the local SearXNG; empty: retriever's data folder")
    searxng_safesearch: int = Field(
        default=1, ge=0, le=2,
        description="SearXNG's safe search: 0 off, 1 moderate, 2 strict. Bing through SearXNG, searching one word of "
        "a question, returned adult sites (2026-12-19 bench); moderate keeps them out",
    )
    keyword_query: Literal["off", "scraping", "all"] = Field(
        default="scraping",
        description="Round 1 also searches the question without its question words. scraping: free engines only "
        "(they cost nothing a search); all: the search APIs too; off: the question alone. On 172 held-out "
        "questions (Yandex, 2026-12-19) the two queries put a page known to hold the answer in the top 10 for 8 "
        "questions the question alone missed, against 1 the other way",
    )

    # --- Your folders (searched before the web) ---
    folders: list[str] = Field(default_factory=list, description="Files and folders to search; managed by `retriever add` (alone: a picker)")
    sources: Literal["auto", "local", "web"] = Field(
        default="auto",
        description="auto: your folders first, the web for what they do not answer; local: folders only; web: web only",
    )
    cross_check: bool = Field(
        default=False,
        description="When your files answer, also search the web for the question as you typed it (nothing from "
        "the files is sent) and show where your files and the web disagree, both quotes side by side. With "
        "sources local, web pages only check the files and are never used in the answer",
    )
    ocr: Literal["auto", "off"] = Field(
        default="auto",
        description="auto: scanned PDF pages (no text layer) and pictures in your files are read with RapidOCR "
        "when it is installed (uv sync --extra ocr); off: never",
    )
    file_privacy: Literal["strict", "off"] = Field(
        default="off",
        description="off: web searches go as the model wrote them, so a fact from your files can be looked up "
        "on the web; strict: web searches never carry words seen in your files unless you typed them",
    )
    index_file: str = Field(default="", description="Empty: index.sqlite3 next to the config file")
    max_file_mb: float = Field(default=50.0, gt=0, description="Larger files are not indexed")
    local_max_pdf_pages: int = Field(default=2000, ge=1)
    local_min_match: float = Field(
        default=0.5, ge=0, le=1, description="Share of a query's words a file must contain to be read"
    )
    embedding_model: str = Field(
        default="minishlab/potion-base-8M",
        description="Model2Vec model for finding files and passages by meaning (synonyms, rewording); "
        "downloads once, about 30 MB. Empty: keywords only",
    )
    local_min_similarity: float = Field(
        default=0.35, ge=0, le=1,
        description="How close in meaning (cosine, 0-1) a passage must be to the query for its file to be read "
        "when it does not contain enough of the query's words",
    )

    # --- Fetching pages ---
    pages_per_subquestion: int = Field(default=5, ge=1, le=20)
    fetch_concurrency: int = Field(default=16, ge=1, le=64)
    per_host_concurrency: int = Field(default=2, ge=1, le=16)
    fetch_timeout: float = Field(default=15.0, ge=2)
    max_page_bytes: int = Field(default=8_000_000, ge=100_000)
    max_pdf_pages: int = Field(default=60, ge=1)
    min_document_chars: int = Field(default=200, ge=0)
    browser_fallback: Literal["auto", "off"] = Field(
        default="auto", description="Render script-heavy pages in a headless browser (Brave if installed) with the `browser` extra"
    )
    reader_fallback: Literal["jina", "none"] = Field(
        default="jina", description="Retry pages that fail locally through the Jina Reader service"
    )
    page_candidates: int = Field(
        default=12, ge=1, le=50,
        description="Search results tried per sub-question, best first and many at once; a walled, duplicate or "
        "unreadable page gives its slot to the next",
    )
    page_budget_seconds: float = Field(
        default=10.0, ge=1,
        description="Reading stops after this long once at least one good page is in, without waiting for slow pages",
    )
    page_rank_wait_seconds: float = Field(
        default=2.0, ge=0,
        description="Once enough good pages are in, reading waits up to this long more for better-ranked pages "
        "already downloaded and being turned into text (large pages take 1-2 s), so a fast low-ranked page does not "
        "take the slot of the best one; pages still downloading are not waited for; 0 turns the wait off",
    )
    extract_workers: int = Field(
        default=-1, ge=-1, le=256,
        description="Worker processes that turn downloaded pages into text, so pages read at once do not slow each "
        "other down; -1 means one fewer than the CPUs, at most 4; 0 extracts in this process, one page at a time",
    )
    page_fallbacks: list[Literal["provider", "doi", "browser", "reader", "archive"]] = Field(
        default_factory=lambda: ["provider", "doi", "browser", "reader"],
        description="Other routes to a page that is walled, failed or too short, in order, for the best-ranked "
        "results only: the search provider's own copy, an open-access copy of a DOI, a headless browser, the "
        "Jina Reader, an archived copy (Internet Archive; off by default: slow and it recovered no pages in tests)",
    )
    blocked_site_limit: int = Field(
        default=2, ge=1, le=20, description="After this many walled pages from one site, its other results are skipped"
    )
    # gen-066 (2026-12-17): the page with Japan's Annex B target ranked 6th of the search results, so
    # it was not among the pages allowed the fallbacks, and its site (unfccc.int, an Imperva bot wall)
    # served 0 characters; only the Jina Reader gets through. Round 1 is unchanged.
    retry_failed_pages: bool = Field(
        default=True,
        description="A page that failed, was walled or read too short in an earlier round is tried once more, all "
        "routes in `page_fallbacks` included whatever its rank, when a later round's search returns it again",
    )
    provider_text: Literal["fallback", "off"] = Field(
        default="fallback",
        description="Ask search providers that can return page text (Exa, Tavily) for it, and use it when the page "
        "itself cannot be read",
    )
    provider_text_chars: int = Field(default=20000, ge=1000, le=200000, description="Most characters kept per provider copy")
    page_grid: Literal["on", "off"] = Field(
        default="on", description="Show the pages being read as live cards (web page and terminal)"
    )
    wikimedia_contact: str = Field(
        default="",
        description="An email or web address Wikimedia can reach you at, added to the User-Agent sent to "
        "Wikipedia and Wikidata (their robot policy asks programs for contact details)",
    )
    wikipedia_search_wait: float = Field(
        default=0, ge=0, le=30,
        description="The longest pause (HTTP 429, Retry-After) Wikipedia's search may ask for that a search waits "
        "out; 0 goes on with the other providers' results without waiting",
    )
    wikimedia_concurrency: int = Field(
        default=2, ge=1, le=8, description="Wikipedia and Wikidata API calls allowed in flight at once"
    )
    user_agent: str = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0 Safari/537.36 retriever-research-agent"
    )
    skip_domains: list[str] = Field(default_factory=lambda: list(DEFAULT_SKIP_DOMAINS))
    unreliable_sources: list[str] = Field(
        default_factory=lambda: list(DEFAULT_UNRELIABLE_SOURCES),
        description="Fiction, fan, alternate-history and satire sites never read as evidence: a site (with its "
        "subdomains) or a site and path such as reddit.com/r/writingprompts",
    )

    # --- Evidence selection ---
    passage_words: int = Field(default=120, ge=30, le=600)
    bm25_candidates: int = Field(default=30, ge=1, le=500)
    passages_per_subquestion: int = Field(default=8, ge=1, le=50)
    max_passages_per_source: int = Field(default=3, ge=1, le=50)
    rerank: Literal["onnx", "auto", "off"] = Field(
        default="onnx",
        description="Re-score the passage candidates with a cross-encoder before the cut. onnx: with the "
        "ONNX model below on onnxruntime, no PyTorch; auto: with sentence-transformers (rerank_model) when "
        "the rerank extra is installed, else not at all; off: BM25 and meaning order only",
    )
    rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    rerank_onnx_model: str = Field(
        default=RERANK_ONNX_MODEL,
        description="The ONNX cross-encoder for rerank=onnx and page_rerank: a Hugging Face repository "
        "(owner/name, or owner/name@commit to pin it), a local folder or a local file",
    )
    rerank_onnx_file: str = Field(default=RERANK_ONNX_FILE, description="The ONNX file in that repository or folder")
    rerank_onnx_tokenizer: str = Field(
        default="", description="Where its tokenizer.json is; empty: the same repository or folder as the model"
    )
    rerank_candidates: int = Field(
        default=0, ge=0, le=500,
        description="How many of the BM25 and meaning candidates (up to 2 x bm25_candidates, plus each page's "
        "best) the cross-encoder scores, best first; 0: all. Fewer is faster (the time grows with the count) "
        "but drops what only one ranker listed: the fused order puts every passage both list first",
    )
    early_rerank_per_page: int = Field(
        default=4, ge=0, le=100,
        description="As each page arrives, while others are still read, the cross-encoder scores its best "
        "passages: this many by meaning and this many by the page's own BM25 order. The passages chosen do "
        "not change: a final candidate not scored yet is scored at the end. 0: all scoring at the end",
    )
    rerank_every_page: bool = Field(
        default=True,
        description="Each page read also sends its best passage by BM25 and by meaning to the cross-encoder, "
        "when neither top list holds it",
    )
    # 2026-12-17: five of six held-out facts round 1 missed (gen-027, 088, 107, 126, 134) were on pages
    # round 1 read; ranked against the follow-up question their passages come 1st to 3rd, but a
    # follow-up chose only from the pages its own search returned. Round 1 is unchanged.
    rerank_earlier_pages: bool = Field(
        default=True,
        description="A follow-up round chooses its passages from the pages earlier rounds read as well as from "
        "its own, against the follow-up question; passages already shown are left out",
    )
    # 2026-12-17, gen-066: tables were whole up to 400 words (table_passage_words), and 400 words of
    # table run to 800 tokens or more; the cross-encoder reads 512, and Japan's row lay past them in
    # three of the five passages that held it. Sections are now sized in the cross-encoder's tokens.
    table_sections: bool = Field(
        default=True,
        description="Every table is passages of its own, never merged with the prose around it: its header (header "
        "row, its |---| line, any title row) and the heading line above it taken off, its other rows in sections of "
        "whole rows (one row shared between neighbours) sized so the header and the rows fit in what the "
        "cross-encoder reads (512 tokens, less 128 for the query), counted in its own tokens; each section shows "
        "the header above its rows. false: tables are split like prose",
    )
    # 2026-12-17, simpleqa-4223: the section of Wikipedia's Codd award table holding "1995 | David
    # DeWitt" read "Recipients", "| Year | Name |" and rows of years and names; nothing named the
    # award, and the cross-encoder scored it -1.67 (rank 14 to 17 of 19); with the page title, 2.50.
    table_section_titles: bool = Field(
        default=True,
        description="The cross-encoder reads a table section with its page's title in front (table rows rarely name "
        "their subject); sections are sized with the title counted. Only with table_sections on",
    )
    whole_page_words: int = Field(
        default=400, ge=0, le=5000,
        description="A page of at most this many words is one passage, not split, unless it holds a table "
        "(with table_sections on). 0: off",
    )
    rerank_query: Literal["joined", "question"] = Field(
        default="question",
        description="What the cross-encoder scores pages and passages against: joined, the sub-question and its "
        "search queries together; question, the sub-question alone (BM25 and meaning still use them all)",
    )
    table_headers: bool = Field(
        default=True,
        description="A passage that starts inside a list (or a table, with table_sections off) carries the heading "
        "above it and the table's header row, for ranking and for the extractor to read (never as quotable text)",
    )
    passage_titles: bool = Field(
        default=True,
        description="The cross-encoder reads every prose passage with its page's title and the section heading it "
        "sits under in front (a passage saying \"He received the award\" names nobody); the model sees the page "
        "under the source label as before",
    )
    heading_splits: bool = Field(
        default=False,
        description="A section heading starts a new passage, so one passage never runs across two sections",
    )
    reference_lists: Literal["keep", "below3", "drop"] = Field(
        default="below3",
        description="Passages that are reference or external-link lists (most lines citations): keep, as ranked; "
        "below3, chosen as ranked but never shown in the first 3 places; drop, never shown unless nothing else is left",
    )
    second_rerank: Literal["off", "onnx"] = Field(
        default="off",
        description="A second, larger cross-encoder re-orders the first one's best second_rerank_top passages. "
        "Slower: see docs/history.md for its measured gain and cost",
    )
    second_rerank_onnx_model: str = Field(
        default=SECOND_RERANK_ONNX_MODEL, description="The second cross-encoder: a Hugging Face repository "
        "(owner/name or owner/name@commit), a local folder or a local file",
    )
    second_rerank_onnx_file: str = Field(default=SECOND_RERANK_ONNX_FILE, description="Its ONNX file")
    second_rerank_onnx_tokenizer: str = Field(default="", description="Its tokenizer.json; empty: beside the model")
    second_rerank_top: int = Field(default=12, ge=2, le=100, description="How many passages the second cross-encoder re-orders")
    page_rerank: Literal["onnx", "fuse", "off"] = Field(
        default="onnx",
        description="Order the merged search results by the ONNX cross-encoder (question and queries "
        "against title, address and snippet) before taking pages_per_subquestion of them. onnx: the "
        "model's order; fuse: the model's order fused with the search order; off: the search order",
    )
    page_rerank_candidates: int = Field(
        default=20, ge=1, le=100, description="How many merged search results the page reranker scores"
    )

    # --- Claim verification ---
    extraction_citations: Literal["quote", "sentence"] = Field(
        default="quote",
        description="quote: the model copies the exact words; sentence: the model cites numbered sentences "
        "and code builds the quote (fewer output tokens)",
    )
    round_citations: Literal["sentence", "quote"] = Field(
        default="sentence",
        description="Rounds mode. sentence: the passages' sentences are numbered and the model cites them "
        "(P2.3), so code builds each quote from the page and the reply spends fewer output tokens; quote: "
        "the model copies the exact words and code finds them in the passage",
    )
    quote_match_threshold: float = Field(default=90.0, ge=50, le=100)
    min_quote_words: int = Field(default=4, ge=1)
    support_check: Literal["auto", "minicheck", "llm", "off"] = "auto"
    minicheck_model: str = "flan-t5-large"
    support_threshold: float = Field(default=0.5, ge=0, le=1)
    answer_check: Literal["hhem", "off"] = Field(
        default="hhem",
        description="Check each answer statement against its cited quotes without a model call. A statement is kept "
        "only when its cited quotes are found in their passages; hhem (a small local model, HHEM-2.1-Open) then marks "
        "it as sourced or, below hhem_threshold, as the agent's claim, and never removes it; copies of a quote skip it "
        "and code checks calculated numbers. off: the quote check only",
    )
    hhem_model: str = Field(
        default=HHEM_MODEL,
        description="Where HHEM-2.1-Open (ONNX) comes from: a Hugging Face repository (owner/name, or "
        "owner/name@commit to pin one revision), a local folder or a local .onnx file. Empty: the answer check "
        "cannot run and answers are shown as not checked",
    )
    hhem_file: str = Field(default="hhem-2.1-open-fp16.onnx", description="The ONNX file in that repository or folder")
    hhem_tokenizer: str = Field(
        default=HHEM_TOKENIZER,
        description="The FLAN-T5-base tokenizer HHEM uses: a Hugging Face repository, a folder or a tokenizer.json",
    )
    hhem_threshold: float = Field(
        default=0.5, ge=0, le=1,
        description="A statement HHEM scores below this is kept but shown as the agent's claim (0.5: HHEM's own default)"
    )

    # --- Is the answer about what was asked, and is it trusted? (trust.py) ---
    subject_check: Literal["wikidata", "off"] = Field(
        default="wikidata",
        description="Look the question's subject up in Wikidata; when it is not there and the research was about "
        "something else, the answer says so at the top",
    )
    assumption_check: Literal["hhem", "off"] = Field(
        default="hhem",
        description="When a question takes something unusual for granted, research that first; HHEM judges it "
        "against the quotes found, and without enough independent sources the question is not answered",
    )
    assumption_sources: int = Field(
        default=2, ge=1, le=5, description="Independent sites that must support a question's assumption"
    )
    single_source: Literal["note", "off"] = Field(
        default="note", description="Say so when the direct answer rests on one web site only"
    )

    @model_validator(mode="after")
    def _apply_budget(self) -> Settings:
        for name, value in BUDGET_PRESETS[self.budget].items():
            if name not in self.model_fields_set:
                setattr(self, name, value)
        return self


# Settings picked only in the console (its menu, `set`, `retriever config set`, `retriever setup`), so they
# live in the config file alone: RETRIEVER_LLM_MODEL in ./.env or the environment is not read, so it can't
# quietly win over the model picked in the menu.
CONSOLE_ONLY = ("llm_model",)


def config_value(name: str) -> str | None:
    """`name` as the config file has it, or None."""
    from dotenv import dotenv_values

    path = config_file()
    if not path.exists():
        return None
    return dotenv_values(path, encoding="utf-8").get(f"RETRIEVER_{name.upper()}")


def load_settings(**overrides) -> Settings:
    """Settings from the user config file, `./.env`, `RETRIEVER_*` variables, then `overrides`;
    CONSOLE_ONLY settings from the config file and `overrides` only. mock_llm, when set nowhere, is on
    while no model key is set and no model is picked."""
    overrides = {k: v for k, v in overrides.items() if v is not None}
    for name in CONSOLE_ONLY:
        if name not in overrides:
            overrides[name] = config_value(name) or Settings.model_fields[name].default
    settings = Settings(_env_file=(config_file(), Path(".env")), **overrides)
    if not settings.model_fields_set & {"mock_llm", "llm_api_key"} and not settings.llm_model:
        # no model key set and no model picked: search only (mock) until a model is picked in the console
        settings = Settings(_env_file=(config_file(), Path(".env")), **overrides, mock_llm=True)
    return settings

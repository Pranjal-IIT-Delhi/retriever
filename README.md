# Retrieval-First Research Agent

An analytical research agent built on a deterministic pipeline. It answers complex multi-step analytical questions by actively searching and extracting information from the web, retaining zero parametric world knowledge between tasks, and coordinating execution using a compact ledger pad.

---

## Key Architectural Principles

1. **Deterministic Pipeline Over Free-Form Agents**:
   - Python code strictly governs control flow, topological task ordering (DAG), recursion depth, and context isolation.
   - LLMs are reserved for narrow, single-purpose roles (Query Writer, Fact Extractor, Sufficiency Checker, Record Formatter, Roll-up, and Final Synthesizer).
2. **Strict Pydantic Validation**:
   - No brittle regex parsing or JSON string stripping. All structured outputs utilize native schema decoding and Pydantic models.
3. **Compact Ledger Pad**:
   - Each completed task collapses into a 30–40 token summary line containing question, finding, source count, confidence, and caveats.
   - The ledger never exceeds 12 lines (~450 tokens), allowing small models (e.g., 7B) to maintain global situational awareness.
4. **Resilient Web Search & Fetching**:
   - DuckDuckGo search with exponential backoff and jitter for rate-limit protection.
   - Fast HTML text extraction with `httpx` and `trafilatura`, with MIME type filtering to skip binaries/heavy downloads.
5. **Global Circuit Breakers**:
   - Enforces hard caps on total tasks, LLM calls, and recursion depth to prevent runaway execution.

---

## Installation & Setup

This project is managed with [`uv`](https://github.com/astral-sh/uv).

### 1. Clone & Install Dependencies
```bash
uv sync
```

### 2. Configure Environment (`.env`)
Copy `.env.example` to `.env` and configure your LLM endpoint and model:

```bash
cp .env.example .env
```

Edit `.env`:
```ini
# LLM Endpoint Configuration (OpenAI, vLLM, Ollama, OpenRouter, etc.)
LLM_BASE_URL=http://localhost:8000/v1
LLM_API_KEY=your-api-key-here
LLM_MODEL=my-7b

# Pipeline Limits & Caps
MAX_TOP_LEVEL_TASKS=12
MAX_SUBTASKS_PER_TASK=3
MAX_DEPTH=3
MAX_SEARCH_ROUNDS=4
MAX_CHARS_PER_PAGE=6000

# Global Circuit Breakers
GLOBAL_MAX_TASKS=40
GLOBAL_MAX_LLM_CALLS=150

# Network & Search
SEARCH_MAX_RESULTS=8
SEARCH_MAX_RETRIES=4
SEARCH_BACKOFF_FACTOR=2.0
HTTP_TIMEOUT=15.0

# Telemetry
LOG_FILE=research_agent.log
```

---

## Usage

### Interactive Mode
```bash
uv run python main.py
```

### Command-Line Query
```bash
uv run python main.py "How did global lithium pricing dynamics between 2022 and 2024 affect EV battery pack costs?"
```

Save the final report to a specific file:
```bash
uv run python main.py "Compare sodium-ion and LFP battery chemistries for grid storage" -o grid_storage_report.md
```

---

## Running Tests

Run the test suite using `uv`:
```bash
uv run pytest
```

---

## Project Structure

```
retriever/
├── config.py             # Pydantic Settings reading .env
├── models.py             # Pydantic schemas (TaskSpec, Plan, Record, etc.)
├── prompts.py            # Targeted system prompts for narrow LLM roles
├── tools.py              # Search (DuckDuckGo with backoff) & fetch (trafilatura)
├── llm.py                # LLM client with structured parsing & telemetry
├── pipeline.py           # DAG sorting, isolated task runner, rollup & synthesis
├── main.py               # Rich CLI interface and report generation
├── tests/
│   ├── test_agent.py             # Unit tests for models, DAG sort, and tools
│   └── test_pipeline_mock.py     # End-to-end mocked pipeline integration test
├── pyproject.toml        # uv project configuration and dependencies
├── .env.example          # Environment configuration template
└── .env                  # Local environment file (API keys and models)
```

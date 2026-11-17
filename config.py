from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # LLM Settings
    llm_base_url: str = Field(default="http://localhost:8000/v1", description="OpenAI-compatible base URL")
    llm_api_key: str = Field(default="sk-placeholder", description="API key for remote LLM")
    llm_model: str = Field(default="openai/gpt-oss-120b", description="Model identifier")

    # Global Circuit Breakers
    global_max_tasks: int = Field(default=40, ge=5, le=200)
    global_max_llm_calls: int = Field(default=150, ge=10, le=1000)

    # Search & Network Limits
    exa_api_key: str = Field(default="", description="Exa AI API key for neural search")
    jina_api_key: str = Field(default="", description="Jina API key (optional, free tier works without key)")
    tavily_api_key: str = Field(default="", description="Tavily API key for web search")
    search_max_results: int = Field(default=10, ge=1, le=20)
    search_max_retries: int = Field(default=4, ge=1, le=10)
    search_backoff_factor: float = Field(default=2.0, ge=0.5, le=10.0)
    http_timeout: float = Field(default=15.0, ge=3.0, le=60.0)

    # Extraction & Reading Modes
    read_full: bool = Field(default=False, description="Read full page up to 5k tokens instead of snippet extraction")
    token_cap_read_full: int = Field(default=5000, description="Max tokens per page when read_full=True")
    token_cap_snippet: int = Field(default=250, description="Max tokens per page when read_full=False")
    snippet_max_chars: int = Field(default=1000, description="Max characters of extracted snippets passed to LLM (~250 words)")

    # Logging
    log_file: str = Field(default="research_agent.log")


settings = Settings()

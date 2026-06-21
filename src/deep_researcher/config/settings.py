"""Application settings loaded from environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    tavily_api_key: str = Field(default="", alias="TAVILY_API_KEY")

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")

    ollama_base_url: str = Field(
        default="http://localhost:11434",
        alias="OLLAMA_BASE_URL",
    )

    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_project: str = Field(default="deep-researcher", alias="LANGSMITH_PROJECT")

    data_dir: Path = Field(default=Path(".data"), alias="DEEP_RESEARCHER_DATA_DIR")
    run_timeout_seconds: int = Field(default=1800, alias="DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS")
    max_executor_runs: int = Field(default=100, alias="DEEP_RESEARCHER_MAX_EXECUTOR_RUNS")
    max_run_events: int = Field(default=5000, alias="DEEP_RESEARCHER_MAX_RUN_EVENTS")
    max_page_content_chars: int = Field(
        default=50_000,
        alias="DEEP_RESEARCHER_MAX_PAGE_CONTENT_CHARS",
    )
    max_fetch_response_bytes: int = Field(
        default=2_000_000,
        alias="DEEP_RESEARCHER_MAX_FETCH_RESPONSE_BYTES",
    )

    max_concurrent_research_units: int = Field(default=3)
    max_researcher_iterations: int = Field(default=3)

    @field_validator("data_dir", mode="before")
    @classmethod
    def _coerce_path(cls, value: str | Path) -> Path:
        return Path(value)

    def ensure_data_dir(self) -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir

    def validate_tavily_key(self) -> None:
        if not self.tavily_api_key.strip():
            msg = (
                "TAVILY_API_KEY is required for web search. "
                "Copy .env.example to .env and set your key."
            )
            raise ValueError(msg)

    def validate_provider_key(self, provider: str) -> None:
        key_map = {
            "openai": self.openai_api_key,
            "anthropic": self.anthropic_api_key,
            "google": self.google_api_key,
            "ollama": "local",
        }
        if provider not in key_map:
            msg = f"Unknown provider: {provider}"
            raise ValueError(msg)
        if provider != "ollama" and not key_map[provider].strip():
            env_name = {
                "openai": "OPENAI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY",
                "google": "GOOGLE_API_KEY",
            }[provider]
            msg = f"{env_name} is required for provider '{provider}'."
            raise ValueError(msg)


def get_settings() -> Settings:
    return Settings()

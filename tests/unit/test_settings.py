"""Unit tests for settings."""

import pytest

from deep_researcher.config.settings import Settings


def test_settings_validate_tavily_key_raises() -> None:
    settings = Settings(TAVILY_API_KEY="")
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        settings.validate_tavily_key()


def test_settings_validate_provider_key_openai() -> None:
    settings = Settings(OPENAI_API_KEY="")
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        settings.validate_provider_key("openai")


def test_settings_ollama_no_key_required() -> None:
    settings = Settings()
    settings.validate_provider_key("ollama")

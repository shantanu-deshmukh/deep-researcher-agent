"""Unit tests for model configuration."""

from deep_researcher.config.models import (
    build_model_kwargs,
    get_model_by_id,
    get_models_for_provider,
)


def test_get_models_for_provider() -> None:
    openai_models = get_models_for_provider("openai")
    assert len(openai_models) >= 1
    assert all(m.provider == "openai" for m in openai_models)


def test_get_model_by_id() -> None:
    model = get_model_by_id("openai:gpt-4o")
    assert model is not None
    assert model.model_string == "openai:gpt-4o"


def test_build_model_kwargs_reasoning_effort() -> None:
    model = get_model_by_id("openai:o3-mini")
    assert model is not None
    kwargs = build_model_kwargs(model, "high")
    assert kwargs["reasoning_effort"] == "high"
    assert "temperature" not in kwargs


def test_build_model_kwargs_o3_mini_omits_temperature() -> None:
    model = get_model_by_id("openai:o3-mini")
    assert model is not None
    kwargs = build_model_kwargs(model, None)
    assert "temperature" not in kwargs


def test_build_model_kwargs_thinking_budget() -> None:
    model = get_model_by_id("google:gemini-2.5-flash")
    assert model is not None
    kwargs = build_model_kwargs(model, 8192)
    assert kwargs["thinking_budget"] == 8192


def test_build_model_kwargs_none() -> None:
    model = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model is not None
    kwargs = build_model_kwargs(model, None)
    assert "reasoning_effort" not in kwargs
    assert kwargs["temperature"] == 0.0

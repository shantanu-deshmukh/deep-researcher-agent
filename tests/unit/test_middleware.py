"""Unit tests for runtime model middleware."""

from deep_researcher.agent.middleware import extract_model_config, resolve_chat_model
from deep_researcher.config.models import get_model_by_id


def test_resolve_chat_model_returns_instance() -> None:
    model = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model is not None
    chat_model = resolve_chat_model(model, None)
    assert chat_model is not None


def test_extract_model_config_empty() -> None:
    model_spec, compute_value = extract_model_config(None)
    assert model_spec is None
    assert compute_value is None


def test_extract_model_config_values() -> None:
    model = get_model_by_id("openai:gpt-4o")
    assert model is not None
    config = {
        "configurable": {
            "model_spec": model,
            "compute_value": "high",
        }
    }
    model_spec, compute_value = extract_model_config(config)
    assert model_spec is model
    assert compute_value == "high"

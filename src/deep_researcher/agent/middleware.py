"""Runtime model hot-swap middleware."""

from __future__ import annotations

from typing import Any, cast

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from deep_researcher.config.models import ModelSpec, build_model_kwargs


def resolve_chat_model(
    model_spec: ModelSpec,
    compute_value: str | int | None = None,
    ollama_base_url: str | None = None,
) -> BaseChatModel:
    kwargs = build_model_kwargs(model_spec, compute_value)
    if model_spec.provider == "ollama" and ollama_base_url:
        kwargs["base_url"] = ollama_base_url
    return cast(BaseChatModel, init_chat_model(model=model_spec.model_string, **kwargs))


def extract_model_config(
    config: dict[str, Any] | None,
) -> tuple[ModelSpec | None, str | int | None]:
    if not config:
        return None, None
    configurable = config.get("configurable") or {}
    model_spec = configurable.get("model_spec")
    compute_value = configurable.get("compute_value")
    return model_spec, compute_value

"""Model provider registry and compute-parameter schemas."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

ComputeParamType = Literal["reasoning_effort", "thinking_level", "thinking_budget", "none"]


@dataclass(frozen=True)
class ComputeOption:
    label: str
    value: str | int


@dataclass(frozen=True)
class ModelSpec:
    id: str
    label: str
    provider: str
    model_string: str
    compute_param: ComputeParamType
    compute_options: tuple[ComputeOption, ...]
    supports_temperature: bool = True


PROVIDERS: dict[str, str] = {
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "google": "Google",
    "ollama": "Ollama (local)",
}

MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(
        id="openai:o3-mini",
        label="OpenAI o3-mini",
        provider="openai",
        model_string="openai:o3-mini",
        compute_param="reasoning_effort",
        compute_options=(
            ComputeOption("Minimal", "minimal"),
            ComputeOption("Low", "low"),
            ComputeOption("Medium", "medium"),
            ComputeOption("High", "high"),
        ),
        supports_temperature=False,
    ),
    ModelSpec(
        id="openai:gpt-4o",
        label="OpenAI GPT-4o",
        provider="openai",
        model_string="openai:gpt-4o",
        compute_param="none",
        compute_options=(),
    ),
    ModelSpec(
        id="anthropic:claude-sonnet-4-0",
        label="Anthropic Claude Sonnet 4",
        provider="anthropic",
        model_string="anthropic:claude-sonnet-4-0",
        compute_param="none",
        compute_options=(),
    ),
    ModelSpec(
        id="google:gemini-2.5-flash",
        label="Google Gemini 2.5 Flash",
        provider="google",
        model_string="google_genai:gemini-2.5-flash",
        compute_param="thinking_budget",
        compute_options=(
            ComputeOption("Disabled (0)", 0),
            ComputeOption("Dynamic (-1)", -1),
            ComputeOption("1024 tokens", 1024),
            ComputeOption("8192 tokens", 8192),
        ),
    ),
    ModelSpec(
        id="google:gemini-2.0-flash",
        label="Google Gemini 2.0 Flash",
        provider="google",
        model_string="google_genai:gemini-2.0-flash",
        compute_param="none",
        compute_options=(),
    ),
    ModelSpec(
        id="ollama:llama3.2",
        label="Ollama Llama 3.2",
        provider="ollama",
        model_string="ollama:llama3.2",
        compute_param="none",
        compute_options=(),
    ),
)


def get_models_for_provider(provider: str) -> list[ModelSpec]:
    return [m for m in MODELS if m.provider == provider]


def get_model_by_id(model_id: str) -> ModelSpec | None:
    for model in MODELS:
        if model.id == model_id:
            return model
    return None


def build_model_kwargs(model: ModelSpec, compute_value: str | int | None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    if model.supports_temperature:
        kwargs["temperature"] = 0.0
    if model.compute_param == "none" or compute_value is None:
        return kwargs
    if model.compute_param == "reasoning_effort":
        kwargs["reasoning_effort"] = str(compute_value)
    elif model.compute_param == "thinking_level":
        kwargs["thinking_level"] = str(compute_value)
    elif model.compute_param == "thinking_budget":
        kwargs["thinking_budget"] = int(compute_value)
    return kwargs

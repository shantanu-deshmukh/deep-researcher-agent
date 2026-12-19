"""Deep agent factory and graph compilation."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, cast

from deepagents import (
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    create_deep_agent,
    register_harness_profile,
)
from deepagents.middleware.summarization import compute_summarization_defaults
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware
from langchain_core.language_models import BaseChatModel
from langgraph.graph.state import CompiledStateGraph

from deep_researcher.agent.backends import RUN_ID_KEY, create_backend
from deep_researcher.agent.checkpointer import get_checkpointer
from deep_researcher.agent.middleware import resolve_chat_model
from deep_researcher.config.models import MODELS, ModelSpec, get_model_by_id
from deep_researcher.config.settings import Settings, get_settings
from deep_researcher.prompts.orchestrator import build_orchestrator_instructions
from deep_researcher.prompts.researcher import RESEARCHER_INSTRUCTIONS
from deep_researcher.tools.tavily_search import tavily_search

logger = logging.getLogger(__name__)

DEFAULT_MODEL_ID = "anthropic:claude-sonnet-4-0"


def _disable_general_purpose_subagent() -> None:
    """Stop deepagents adding a sub-agent that has every orchestrator tool."""
    profile = HarnessProfile(general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False))
    for provider in {model.model_string.split(":", 1)[0] for model in MODELS}:
        register_harness_profile(provider, profile)


_disable_general_purpose_subagent()


def _configure_langsmith(settings: Settings) -> None:
    import os

    if settings.langsmith_api_key:
        os.environ.setdefault("LANGSMITH_API_KEY", settings.langsmith_api_key)
    if settings.langsmith_tracing:
        os.environ.setdefault("LANGSMITH_TRACING", "true")
        os.environ.setdefault("LANGSMITH_PROJECT", settings.langsmith_project)


def build_research_subagent(current_date: str, model: BaseChatModel) -> dict[str, Any]:
    """Build the research sub-agent with Tavily search as its only tool.

    It is pre-built because deepagents adds filesystem and todo tools to declarative sub-agents.
    """
    limits = compute_summarization_defaults(model)
    runnable = create_agent(
        model,
        tools=[tavily_search],
        system_prompt=RESEARCHER_INSTRUCTIONS.format(date=current_date),
        middleware=[
            SummarizationMiddleware(model, trigger=limits["trigger"], keep=limits["keep"]),
            AnthropicPromptCachingMiddleware(unsupported_model_behavior="ignore"),
        ],
    )
    return {
        "name": "research-agent",
        "description": "Delegate research to the sub-agent. Give one topic at a time.",
        "runnable": runnable,
    }


def create_research_agent(
    settings: Settings | None = None,
    model_id: str = DEFAULT_MODEL_ID,
    compute_value: str | int | None = None,
) -> CompiledStateGraph[Any, Any, Any]:
    settings = settings or get_settings()
    _configure_langsmith(settings)
    settings.ensure_data_dir()

    model_spec = get_model_by_id(model_id)
    if model_spec is None:
        msg = f"Unknown model id: {model_id}"
        raise ValueError(msg)

    settings.validate_provider_key(model_spec.provider)

    current_date = datetime.now().strftime("%Y-%m-%d")
    instructions = build_orchestrator_instructions(
        max_concurrent_research_units=settings.max_concurrent_research_units,
        max_researcher_iterations=settings.max_researcher_iterations,
    )

    default_model = resolve_chat_model(
        model_spec,
        compute_value,
        ollama_base_url=settings.ollama_base_url,
    )
    research_sub_agent = build_research_subagent(current_date, default_model)
    checkpointer = get_checkpointer(settings.data_dir)
    backend = create_backend(settings.data_dir)

    agent = create_deep_agent(
        model=default_model,
        tools=[tavily_search],
        system_prompt=instructions,
        subagents=[cast(Any, research_sub_agent)],
        backend=backend,
        checkpointer=checkpointer,
    )

    logger.info("Research agent created with model=%s", model_id)
    return agent


def get_default_model() -> ModelSpec:
    spec = get_model_by_id(DEFAULT_MODEL_ID)
    if spec is None:
        msg = f"Default model not found: {DEFAULT_MODEL_ID}"
        raise ValueError(msg)
    return spec


def build_runtime_config(
    thread_id: str,
    model_spec: ModelSpec,
    compute_value: str | int | None,
    run_id: str,
) -> dict[str, Any]:
    return {
        "configurable": {
            "thread_id": thread_id,
            "model_spec": model_spec,
            "compute_value": compute_value,
            RUN_ID_KEY: run_id,
        }
    }

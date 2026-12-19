"""Unit tests for research executor behavior."""

import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from deep_researcher.config.models import get_model_by_id
from deep_researcher.config.settings import Settings
from deep_researcher.runtime.executor import ResearchExecutor


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        TAVILY_API_KEY="test-tavily",
        ANTHROPIC_API_KEY="test-anthropic",
        DEEP_RESEARCHER_DATA_DIR=tmp_path,
        DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS=1,
        DEEP_RESEARCHER_MAX_EXECUTOR_RUNS=2,
        DEEP_RESEARCHER_MAX_RUN_EVENTS=3,
    )


@patch("deep_researcher.runtime.executor.create_research_agent")
def test_executor_records_error(mock_create_agent: MagicMock, settings: Settings) -> None:
    mock_create_agent.side_effect = RuntimeError("boom")

    executor = ResearchExecutor(settings=settings)
    model_spec = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model_spec is not None

    run = executor.start_run(
        query="What is RAG?",
        model_spec=model_spec,
        thread_id="error-thread",
    )

    for _ in range(50):
        if not run.running:
            break
        time.sleep(0.05)

    assert run.error == "boom"


@patch("deep_researcher.runtime.executor.create_research_agent")
def test_executor_enforces_timeout(mock_create_agent: MagicMock, settings: Settings) -> None:
    mock_agent = MagicMock()

    def slow_stream(*args, **kwargs):
        time.sleep(2)
        yield {"agent": {"messages": [AIMessage(content="late")]}}

    mock_agent.stream = slow_stream
    mock_agent.get_state.return_value = MagicMock(values={})
    mock_create_agent.return_value = mock_agent

    executor = ResearchExecutor(settings=settings)
    model_spec = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model_spec is not None

    run = executor.start_run(
        query="Slow query",
        model_spec=model_spec,
        thread_id="timeout-thread",
    )

    for _ in range(100):
        if not run.running:
            break
        time.sleep(0.05)

    assert run.error is not None
    assert "timeout" in run.error.lower()


@patch("deep_researcher.runtime.executor.create_research_agent")
def test_executor_caps_events_and_prunes_runs(
    mock_create_agent: MagicMock,
    settings: Settings,
) -> None:
    mock_agent = MagicMock()

    def event_stream(*args, **kwargs):
        for idx in range(5):
            yield {
                "agent": {
                    "messages": [
                        AIMessage(
                            content="",
                            tool_calls=[
                                {
                                    "id": str(idx),
                                    "name": "write_todos",
                                    "args": {"idx": idx},
                                }
                            ],
                        )
                    ]
                }
            }

    mock_state = MagicMock()
    mock_state.values = {"messages": []}
    mock_agent.stream = event_stream
    mock_agent.get_state.return_value = mock_state
    mock_create_agent.return_value = mock_agent

    executor = ResearchExecutor(settings=settings)
    model_spec = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model_spec is not None

    runs = []
    for idx in range(3):
        run = executor.start_run(
            query=f"Query {idx}",
            model_spec=model_spec,
            thread_id=f"thread-{idx}",
        )
        runs.append(run)
        # Only completed runs are pruned, so let each one finish before starting the next.
        for _ in range(100):
            if not run.running:
                break
            time.sleep(0.05)
        assert not run.running

    assert len(runs[-1].events) <= settings.max_run_events
    with executor._lock:
        assert len(executor._runs) <= settings.max_executor_runs

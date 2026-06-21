"""Integration tests with mocked external services."""

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from deep_researcher.config.models import get_model_by_id
from deep_researcher.runtime.executor import ResearchExecutor


@pytest.fixture
def mock_settings():
    from deep_researcher.config.settings import Settings

    return Settings(
        TAVILY_API_KEY="test-tavily",
        ANTHROPIC_API_KEY="test-anthropic",
        DEEP_RESEARCHER_DATA_DIR=".data-test",
    )


@patch("deep_researcher.runtime.executor.create_research_agent")
def test_executor_completes_run(mock_create_agent: MagicMock, mock_settings: object) -> None:
    from deep_researcher.config.settings import Settings

    settings = Settings(
        TAVILY_API_KEY="test-tavily",
        ANTHROPIC_API_KEY="test-anthropic",
        DEEP_RESEARCHER_DATA_DIR=".data-test",
    )

    mock_agent = MagicMock()

    def fake_stream(*args, **kwargs):
        yield {
            "agent": {
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[{"id": "1", "name": "write_todos", "args": {}}],
                    )
                ]
            }
        }

    mock_state = MagicMock()
    mock_state.values = {
        "files": {"/final_report.md": {"content": "# Test Report\n\nFindings [1]."}},
        "messages": [AIMessage(content="# Test Report\n\nFindings [1].")],
    }
    mock_agent.stream = fake_stream
    mock_agent.get_state.return_value = mock_state
    mock_create_agent.return_value = mock_agent

    executor = ResearchExecutor(settings=settings)
    model_spec = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model_spec is not None

    run = executor.start_run(
        query="What is RAG?",
        model_spec=model_spec,
        thread_id="test-thread-1",
    )

    import time

    for _ in range(50):
        if not run.running:
            break
        time.sleep(0.1)

    assert not run.running
    assert run.error is None
    assert run.final_report is not None
    assert "Test Report" in run.final_report

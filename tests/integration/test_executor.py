"""Integration tests with mocked external services."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage

from deep_researcher.agent.backends import RUN_ID_KEY, get_store
from deep_researcher.config.models import get_model_by_id
from deep_researcher.runtime.executor import ResearchExecutor


@patch("deep_researcher.runtime.executor.create_research_agent")
def test_executor_completes_run(mock_create_agent: MagicMock, tmp_path: Path) -> None:
    from deep_researcher.config.settings import Settings

    settings = Settings(
        TAVILY_API_KEY="test-tavily",
        ANTHROPIC_API_KEY="test-anthropic",
        DEEP_RESEARCHER_DATA_DIR=tmp_path,
    )

    mock_agent = MagicMock()

    def fake_stream(*args, **kwargs):
        run_id = kwargs["config"]["configurable"][RUN_ID_KEY]
        report = {"content": "# Test Report\n\nFindings [1]."}
        get_store(tmp_path).put(("runs", run_id, "final_report"), "/", report)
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

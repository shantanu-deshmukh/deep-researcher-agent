"""End-to-end report tests: real agent, backend, and store with a scripted model."""

import time
import uuid
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from deep_researcher.agent import factory
from deep_researcher.config.models import MODELS, get_model_by_id
from deep_researcher.config.settings import Settings
from deep_researcher.runtime.executor import ResearchExecutor, RunState
from deep_researcher.runtime.stream_parser import EventKind

NO_REPORT = "no report needed"


class ScriptedModel(BaseChatModel):
    """Follows the orchestrator workflow without calling a provider."""

    subagent_tools: list[list[str]] = []

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:
        return self.bind(tools=list(tools))

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        reply = self._reply(messages, [tool.name for tool in kwargs.get("tools", [])])
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _reply(self, messages: list[BaseMessage], tool_names: list[str]) -> AIMessage:
        system = " ".join(str(m.content) for m in messages if isinstance(m, SystemMessage))
        if "You are a research assistant" in system:
            self.subagent_tools.append(tool_names)
            return AIMessage(content="Finding [1]")

        start = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
        query = messages[start].content
        if NO_REPORT in str(query):
            return AIMessage(content=f"Direct answer: {query}")

        steps: list[tuple[str, dict[str, str]]] = [
            (
                "write_file",
                {"file_path": "/research_request.md", "content": f"Request: {query}"},
            ),
            ("task", {"description": "Look it up", "subagent_type": "research-agent"}),
            ("write_file", {"file_path": "/final_report.md", "content": f"Report: {query}"}),
            ("read_file", {"file_path": "/research_request.md"}),
        ]
        done = sum(isinstance(m, AIMessage) for m in messages[start:])
        if done == len(steps):
            return AIMessage(content="Report saved.")
        name, args = steps[done]
        return AIMessage(
            content="", tool_calls=[{"id": str(uuid.uuid4()), "name": name, "args": args}]
        )


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        TAVILY_API_KEY="test-tavily",
        OPENAI_API_KEY="test-openai",
        ANTHROPIC_API_KEY="test-anthropic",
        GOOGLE_API_KEY="test-google",
        LANGSMITH_TRACING=False,
        DEEP_RESEARCHER_DATA_DIR=tmp_path / "data",
    )


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> ScriptedModel:
    scripted = ScriptedModel(subagent_tools=[])
    monkeypatch.setattr(factory, "resolve_chat_model", lambda *args, **kwargs: scripted)
    return scripted


@pytest.fixture
def executor(settings: Settings, model: ScriptedModel) -> ResearchExecutor:
    return ResearchExecutor(settings=settings)


def ask(executor: ResearchExecutor, query: str, thread_id: str) -> RunState:
    model_spec = get_model_by_id("anthropic:claude-sonnet-4-0")
    assert model_spec is not None
    run = executor.start_run(query=query, model_spec=model_spec, thread_id=thread_id)
    deadline = time.monotonic() + 30
    while run.running and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not run.running
    assert run.error is None
    return run


def answer(run: RunState) -> str:
    return [m["content"] for m in run.messages if m["role"] == "assistant"][-1]


def request_read_back(run: RunState) -> str:
    return next(
        e.content
        for e in run.events
        if e.kind == EventKind.TOOL_RESULT and e.tool_name == "read_file"
    )


def test_report_is_saved_and_returned(executor: ResearchExecutor) -> None:
    run = ask(executor, "What is RAG?", "thread-a")
    assert run.final_report == "Report: What is RAG?"
    assert answer(run) == "Report: What is RAG?"


def test_conversations_do_not_share_files(executor: ResearchExecutor) -> None:
    ask(executor, "First question", "thread-a")
    second = ask(executor, "Second question", "thread-b")
    assert second.final_report == "Report: Second question"
    assert "Request: Second question" in request_read_back(second)


def test_follow_up_gets_new_report_and_keeps_old_one(
    executor: ResearchExecutor, settings: Settings
) -> None:
    from deep_researcher.agent.backends import read_final_report

    first = ask(executor, "First question", "thread-a")
    follow_up = ask(executor, "Follow-up question", "thread-a")
    assert follow_up.final_report == "Report: Follow-up question"
    assert "Request: Follow-up question" in request_read_back(follow_up)
    assert read_final_report(settings.data_dir, first.run_id) == "Report: First question"


def test_follow_up_without_report_shows_direct_answer(executor: ResearchExecutor) -> None:
    ask(executor, "First question", "thread-a")
    follow_up = ask(executor, f"Thanks, {NO_REPORT}", "thread-a")
    assert follow_up.final_report is None
    assert answer(follow_up) == f"Direct answer: Thanks, {NO_REPORT}"


@pytest.mark.parametrize("thread_id", ["solar.v2", "my thread/1"])
def test_custom_thread_ids_work(executor: ResearchExecutor, thread_id: str) -> None:
    run = ask(executor, "What is RAG?", thread_id)
    assert run.final_report == "Report: What is RAG?"


def test_research_subagent_only_has_tavily(
    executor: ResearchExecutor, model: ScriptedModel
) -> None:
    ask(executor, "What is RAG?", "thread-a")
    assert model.subagent_tools == [["tavily_search"]]


@pytest.mark.parametrize("model_id", [m.id for m in MODELS])
def test_general_purpose_subagent_is_disabled(
    model_id: str, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.setenv(name, "test-key")
    agent = factory.create_research_agent(settings=settings, model_id=model_id)
    task_tool = agent.nodes["tools"].bound.tools_by_name["task"]
    assert "- research-agent:" in task_tool.description
    assert "- general-purpose:" not in task_tool.description

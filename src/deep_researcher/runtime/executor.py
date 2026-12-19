"""Background graph execution for Streamlit and CLI."""

from __future__ import annotations

import logging
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, cast

from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig

from deep_researcher.agent.backends import read_final_report
from deep_researcher.agent.factory import build_runtime_config, create_research_agent
from deep_researcher.config.models import ModelSpec
from deep_researcher.config.settings import Settings, get_settings
from deep_researcher.runtime.stream_parser import StreamEvent, parse_update_chunk

logger = logging.getLogger(__name__)


@dataclass
class RunState:
    thread_id: str
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    running: bool = False
    events: list[StreamEvent] = field(default_factory=list)
    final_report: str | None = None
    error: str | None = None
    messages: list[dict[str, str]] = field(default_factory=list)
    started_at: float = field(default_factory=time.monotonic)


class ResearchExecutor:
    """Runs the research agent in a background thread."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._lock = threading.Lock()
        self._runs: dict[str, RunState] = {}

    def get_run(self, thread_id: str) -> RunState | None:
        with self._lock:
            return self._runs.get(thread_id)

    def start_run(
        self,
        query: str,
        model_spec: ModelSpec,
        compute_value: str | int | None = None,
        thread_id: str | None = None,
        on_event: Callable[[StreamEvent], None] | None = None,
    ) -> RunState:
        thread_id = thread_id or str(uuid.uuid4())
        run = RunState(thread_id=thread_id, running=True)
        run.messages.append({"role": "user", "content": query})

        with self._lock:
            self._prune_runs_locked()
            self._runs[thread_id] = run

        thread = threading.Thread(
            target=self._execute,
            args=(run, query, model_spec, compute_value, on_event),
            daemon=True,
        )
        thread.start()
        return run

    def _prune_runs_locked(self) -> None:
        max_runs = self.settings.max_executor_runs
        if len(self._runs) < max_runs:
            return

        completed = [(thread_id, run) for thread_id, run in self._runs.items() if not run.running]
        completed.sort(key=lambda item: item[1].started_at)
        to_remove = len(self._runs) - max_runs + 1
        for thread_id, _ in completed[:to_remove]:
            del self._runs[thread_id]

    def _append_events(self, run: RunState, events: list[StreamEvent]) -> None:
        with self._lock:
            run.events.extend(events)
            max_events = self.settings.max_run_events
            if len(run.events) > max_events:
                run.events = run.events[-max_events:]

    def _execute(
        self,
        run: RunState,
        query: str,
        model_spec: ModelSpec,
        compute_value: str | int | None,
        on_event: Callable[[StreamEvent], None] | None,
    ) -> None:
        try:
            self.settings.validate_tavily_key()
            self.settings.validate_provider_key(model_spec.provider)

            agent = create_research_agent(
                settings=self.settings,
                model_id=model_spec.id,
                compute_value=compute_value,
            )
            config = cast(
                RunnableConfig,
                build_runtime_config(run.thread_id, model_spec, compute_value, run.run_id),
            )

            input_state = {"messages": [HumanMessage(content=query)]}
            final_state: dict[str, Any] = {}
            deadline = run.started_at + self.settings.run_timeout_seconds

            for chunk in agent.stream(
                input_state,
                config=config,
                stream_mode="updates",
            ):
                if time.monotonic() > deadline:
                    msg = f"Research run exceeded {self.settings.run_timeout_seconds}s timeout"
                    raise TimeoutError(msg)

                events = parse_update_chunk(chunk)
                self._append_events(run, events)
                for event in events:
                    if on_event:
                        on_event(event)

            result = agent.get_state(config)
            if result and result.values:
                final_state = dict(result.values)

            report = read_final_report(self.settings.data_dir, run.run_id)
            if report:
                run.final_report = report
                run.messages.append({"role": "assistant", "content": report})
            else:
                messages = final_state.get("messages", [])
                for msg in reversed(messages):
                    content = getattr(msg, "content", None)
                    if content and isinstance(content, str):
                        run.messages.append({"role": "assistant", "content": content})
                        break

        except Exception as exc:
            logger.exception("Research run failed")
            run.error = str(exc)
        finally:
            run.running = False


_executor: ResearchExecutor | None = None


def get_executor() -> ResearchExecutor:
    global _executor
    if _executor is None:
        _executor = ResearchExecutor()
    return _executor

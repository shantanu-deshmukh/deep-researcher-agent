"""Parse LangGraph stream updates into UI-friendly events."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.types import Overwrite


class EventKind(StrEnum):
    MESSAGE = "message"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    TODO_UPDATE = "todo_update"
    SUBAGENT = "subagent"
    NODE = "node"
    ERROR = "error"


@dataclass
class StreamEvent:
    kind: EventKind
    node: str = ""
    content: str = ""
    tool_name: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


def _extract_messages(update: dict[str, Any]) -> list[Any]:
    messages = update.get("messages")
    if messages is None:
        return []
    if isinstance(messages, Overwrite):
        return list(messages.value) if messages.value else []
    return list(messages) if messages else []


def parse_update_chunk(chunk: dict[str, Any]) -> list[StreamEvent]:
    events: list[StreamEvent] = []
    for node, update in chunk.items():
        if not update:
            continue
        events.append(StreamEvent(kind=EventKind.NODE, node=node, content=f"Node: {node}"))

        if not isinstance(update, dict):
            continue

        for msg in _extract_messages(update):
            if isinstance(msg, AIMessage):
                if msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_name = tc.get("name", "unknown")
                        events.append(
                            StreamEvent(
                                kind=EventKind.TOOL_CALL,
                                node=node,
                                tool_name=tool_name,
                                content=str(tc.get("args", "")),
                                metadata={"tool_call_id": tc.get("id")},
                            )
                        )
                        if tool_name == "task":
                            events.append(
                                StreamEvent(
                                    kind=EventKind.SUBAGENT,
                                    node=node,
                                    content=str(tc.get("args", "")),
                                )
                            )
                        elif tool_name == "write_todos":
                            events.append(
                                StreamEvent(
                                    kind=EventKind.TODO_UPDATE,
                                    node=node,
                                    content=str(tc.get("args", "")),
                                )
                            )
                elif msg.content:
                    content = msg.content if isinstance(msg.content, str) else str(msg.content)
                    events.append(StreamEvent(kind=EventKind.MESSAGE, node=node, content=content))
            elif isinstance(msg, ToolMessage):
                content = msg.content if isinstance(msg.content, str) else str(msg.content)
                events.append(
                    StreamEvent(
                        kind=EventKind.TOOL_RESULT,
                        node=node,
                        tool_name=msg.name or "tool",
                        content=content[:500] + ("..." if len(content) > 500 else ""),
                    )
                )

        todos = update.get("todos")
        if todos:
            events.append(
                StreamEvent(
                    kind=EventKind.TODO_UPDATE,
                    node=node,
                    content=str(todos),
                )
            )

    return events


def extract_final_report(state: dict[str, Any]) -> str | None:
    files = state.get("files") or {}
    if isinstance(files, dict):
        report = files.get("/final_report.md") or files.get("final_report.md")
        if report:
            if isinstance(report, dict):
                return report.get("content") or report.get("text")
            return str(report)
    return None

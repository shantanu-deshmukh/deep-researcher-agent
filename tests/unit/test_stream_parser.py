"""Unit tests for stream event parsing."""

from langchain_core.messages import AIMessage, ToolMessage

from deep_researcher.runtime.stream_parser import (
    EventKind,
    extract_final_report,
    parse_update_chunk,
)


def test_parse_tool_call_event() -> None:
    chunk = {
        "agent": {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "1",
                            "name": "tavily_search",
                            "args": {"query": "AI agents"},
                        }
                    ],
                )
            ]
        }
    }
    events = parse_update_chunk(chunk)
    tool_events = [e for e in events if e.kind == EventKind.TOOL_CALL]
    assert len(tool_events) >= 1
    assert tool_events[0].tool_name == "tavily_search"


def test_parse_subagent_delegation() -> None:
    chunk = {
        "agent": {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "2",
                            "name": "task",
                            "args": {"description": "Research quantum computing"},
                        }
                    ],
                )
            ]
        }
    }
    events = parse_update_chunk(chunk)
    subagent_events = [e for e in events if e.kind == EventKind.SUBAGENT]
    assert len(subagent_events) == 1


def test_parse_tool_result() -> None:
    chunk = {
        "tools": {
            "messages": [
                ToolMessage(content="Search results here", name="tavily_search", tool_call_id="1")
            ]
        }
    }
    events = parse_update_chunk(chunk)
    result_events = [e for e in events if e.kind == EventKind.TOOL_RESULT]
    assert len(result_events) == 1


def test_extract_final_report_from_files() -> None:
    state = {"files": {"/final_report.md": {"content": "# Report\n\nContent here."}}}
    report = extract_final_report(state)
    assert report == "# Report\n\nContent here."

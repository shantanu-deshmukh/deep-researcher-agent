"""Live agent status panel."""

from __future__ import annotations

import streamlit as st

from deep_researcher.runtime.stream_parser import EventKind, StreamEvent


def render_status_panel(events: list[StreamEvent], running: bool) -> None:
    if not events and not running:
        return

    label = "Research in progress..." if running else "Research completed"
    with st.status(label, expanded=running) as status:
        for event in events[-20:]:
            if event.kind == EventKind.TOOL_CALL:
                st.write(f"🔧 **{event.tool_name}**")
                if event.content:
                    st.caption(event.content[:300])
            elif event.kind == EventKind.SUBAGENT:
                st.write("🤖 **Sub-agent delegated**")
                st.caption(event.content[:300])
            elif event.kind == EventKind.TODO_UPDATE:
                st.write("📋 **Plan updated**")
                st.caption(event.content[:300])
            elif event.kind == EventKind.TOOL_RESULT:
                st.write(f"✅ **{event.tool_name}** completed")
            elif event.kind == EventKind.NODE:
                st.caption(f"Node: {event.node}")

        if not running:
            status.update(label="Research completed", state="complete")

"""Chat message rendering."""

from __future__ import annotations

import streamlit as st


def render_chat_history(messages: list[dict[str, str]]) -> None:
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        with st.chat_message(role):
            st.markdown(content)


def render_chat_input(on_submit: object) -> str | None:
    return st.chat_input("Ask a research question...")

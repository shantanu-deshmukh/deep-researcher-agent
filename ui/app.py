"""Streamlit application entrypoint."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

from ui.components.chat import render_chat_history
from ui.components.sidebar import render_sidebar
from ui.components.status_panel import render_status_panel
from ui.state import (
    append_events,
    get_active_model_spec,
    get_model_config,
    init_session_state,
    reset_run_state,
)

from deep_researcher.runtime.executor import get_executor

st.set_page_config(
    page_title="Deep Researcher",
    page_icon="🔬",
    layout="wide",
)

init_session_state()
render_sidebar()

st.title("Deep Researcher")
st.caption("Autonomous multi-agent research powered by DeepAgents")

render_chat_history(st.session_state.messages)

if st.session_state.running:
    executor = get_executor()
    run = executor.get_run(st.session_state.thread_id)
    if run:
        if run.events:
            new_events = run.events[len(st.session_state.events) :]
            if new_events:
                append_events(new_events)
        if run.error:
            st.session_state.error = run.error
            st.session_state.running = False
        elif not run.running:
            st.session_state.running = False
            if run.final_report:
                st.session_state.final_report = run.final_report
                if not any(
                    m.get("role") == "assistant" and m.get("content") == run.final_report
                    for m in st.session_state.messages
                ):
                    st.session_state.messages.append(
                        {"role": "assistant", "content": run.final_report}
                    )
            elif run.messages:
                for msg in run.messages:
                    if msg["role"] == "assistant":
                        st.session_state.messages.append(msg)
                        break

    render_status_panel(st.session_state.events, running=True)
    time.sleep(1)
    st.rerun()

if st.session_state.error:
    st.error(st.session_state.error)

if st.session_state.events and not st.session_state.running:
    render_status_panel(st.session_state.events, running=False)

query = st.chat_input("Ask a research question...")
if query:
    reset_run_state()
    st.session_state.messages.append({"role": "user", "content": query})
    st.session_state.running = True

    model_config = get_model_config()
    model_spec = get_active_model_spec()
    executor = get_executor()

    executor.start_run(
        query=query,
        model_spec=model_spec,
        compute_value=model_config.compute_value,
        thread_id=st.session_state.thread_id,
    )
    st.rerun()

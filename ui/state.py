"""Streamlit session state management."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import streamlit as st

from deep_researcher.config.models import MODELS, ModelSpec, get_model_by_id
from deep_researcher.runtime.stream_parser import StreamEvent


@dataclass
class ModelConfig:
    model_id: str = "anthropic:claude-sonnet-4-0"
    compute_value: str | int | None = None


def init_session_state() -> None:
    defaults: dict[str, Any] = {
        "thread_id": str(uuid.uuid4()),
        "model_config": ModelConfig(),
        "messages": [],
        "events": [],
        "running": False,
        "error": None,
        "final_report": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def get_model_config() -> ModelConfig:
    config = st.session_state.get("model_config")
    if isinstance(config, ModelConfig):
        return config
    return ModelConfig()


def set_model_config(model_id: str, compute_value: str | int | None) -> None:
    st.session_state.model_config = ModelConfig(model_id=model_id, compute_value=compute_value)


def get_active_model_spec() -> ModelSpec:
    config = get_model_config()
    spec = get_model_by_id(config.model_id)
    if spec is None:
        return MODELS[0]
    return spec


def append_events(events: list[StreamEvent]) -> None:
    st.session_state.events.extend(events)


def reset_run_state() -> None:
    st.session_state.events = []
    st.session_state.error = None
    st.session_state.final_report = None
    st.session_state.running = False


def new_thread() -> None:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []
    reset_run_state()

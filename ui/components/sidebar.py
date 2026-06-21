"""Sidebar model and compute configuration."""

from __future__ import annotations

import streamlit as st
from ui.state import get_model_config, set_model_config

from deep_researcher.config.models import PROVIDERS, get_model_by_id, get_models_for_provider


def render_sidebar() -> None:
    st.sidebar.title("Deep Researcher")
    st.sidebar.caption("Autonomous multi-agent research")

    config = get_model_config()
    current_spec = get_model_by_id(config.model_id)

    provider_keys = list(PROVIDERS.keys())
    default_provider = current_spec.provider if current_spec else "anthropic"
    provider_index = (
        provider_keys.index(default_provider) if default_provider in provider_keys else 0
    )

    provider = st.sidebar.selectbox(
        "Provider",
        options=provider_keys,
        format_func=lambda p: PROVIDERS[p],
        index=provider_index,
        key="provider_select",
    )

    models = get_models_for_provider(provider)
    model_labels = {m.id: m.label for m in models}
    model_ids = [m.id for m in models]

    model_index = model_ids.index(config.model_id) if config.model_id in model_ids else 0

    selected_model_id = st.sidebar.selectbox(
        "Model",
        options=model_ids,
        format_func=lambda mid: model_labels[mid],
        index=model_index,
        key="model_select",
    )

    selected_model = models[model_ids.index(selected_model_id)]
    compute_value: str | int | None = config.compute_value

    if selected_model.compute_param != "none" and selected_model.compute_options:
        option_labels = [o.label for o in selected_model.compute_options]
        option_values = [o.value for o in selected_model.compute_options]

        if compute_value in option_values:
            compute_index = option_values.index(compute_value)
        else:
            compute_index = 0
            compute_value = option_values[0]

        compute_label = st.sidebar.selectbox(
            selected_model.compute_param.replace("_", " ").title(),
            options=option_labels,
            index=compute_index,
            key="compute_select",
        )
        compute_value = option_values[option_labels.index(compute_label)]
    else:
        compute_value = None

    set_model_config(selected_model_id, compute_value)

    st.sidebar.divider()
    if st.sidebar.button("New conversation"):
        from ui.state import new_thread

        new_thread()
        st.rerun()

    st.sidebar.caption(f"Thread: `{st.session_state.thread_id[:8]}...`")

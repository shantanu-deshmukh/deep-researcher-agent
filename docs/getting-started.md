# Getting Started

[← Back to README](../README.md)

This guide walks you through installing Deep Researcher locally and running your first research query.

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python 3.12+ | Enforced in `pyproject.toml` |
| [uv](https://docs.astral.sh/uv/) | Package and environment manager |
| [Tavily API key](https://tavily.com/) | Required for web search |
| LLM provider key | At least one of OpenAI, Anthropic, or Google (unless using Ollama) |

## Install uv

If you do not already have uv:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

See the [uv installation docs](https://docs.astral.sh/uv/getting-started/installation/) for other platforms.

## Clone and install

```bash
git clone https://github.com/shantanu-deshmukh/deep-researcher-agent.git
cd deep-researcher-agent
uv sync
```

This creates a virtual environment and installs all runtime dependencies from the lock file.

## Configure environment variables

Copy the example env file and add your API keys:

```bash
cp .env.example .env
```

Minimum configuration for the default model (Claude Sonnet 4):

```bash
TAVILY_API_KEY=your_tavily_key
ANTHROPIC_API_KEY=your_anthropic_key
```

See [Configuration](configuration.md) for the full list of supported variables.

## Run the Streamlit UI

```bash
uv run streamlit run ui/app.py
```

Open the URL printed in the terminal (typically `http://localhost:8501`).

1. Select a **provider** and **model** in the sidebar
2. Type a research question in the chat input
3. Watch progress in the status panel
4. Read the final cited report when the run completes

For a detailed UI walkthrough, see [Usage](usage.md).

## Run headless (CLI)

```bash
uv run deep-researcher \
  --query "Compare RAG vs fine-tuning for LLM applications" \
  --verbose
```

The CLI prints the final report to stdout and a thread ID you can use to resume later.

## First-run sanity check

Verify your setup with a short, bounded run:

```bash
uv run deep-researcher --query "What is RAG?" --verbose --timeout 300
```

Expected behavior:

- Tool and sub-agent events appear when `--verbose` is set
- A markdown report is printed on success
- Errors about missing keys indicate a `.env` configuration issue

## Local data storage

By default, application data is written to `.data/` (configurable via `DEEP_RESEARCHER_DATA_DIR`):

| File | Purpose |
|------|---------|
| `.data/checkpoints.db` | Conversation thread state (LangGraph checkpointer) |
| `.data/store.db` | Durable virtual filesystem (reports, research request) |

Both directories are gitignored. Delete `.data/` to reset all local state.

## Optional: local models with Ollama

1. Install and start [Ollama](https://ollama.com/)
2. Pull a model: `ollama pull llama3.2`
3. In the UI sidebar, select **Ollama (local)** → **Llama 3.2**

No cloud LLM API key is required for Ollama. Tavily is still required for web search.

## Next steps

- [Configuration](configuration.md) — environment variables and model IDs
- [Usage](usage.md) — UI and CLI reference
- [Architecture](architecture.md) — how the agent system works
- [Deployment](deployment.md) — Docker and production notes

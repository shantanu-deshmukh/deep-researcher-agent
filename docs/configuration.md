# Configuration

[← Back to README](../README.md) · [Getting Started](getting-started.md) · [Usage](usage.md)

Deep Researcher reads configuration from environment variables. Values can be set in a `.env` file at the project root (see `.env.example`).

## API keys

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TAVILY_API_KEY` | Yes | — | Tavily web search API key |
| `OPENAI_API_KEY` | If using OpenAI | — | OpenAI API key |
| `ANTHROPIC_API_KEY` | If using Anthropic | — | Anthropic API key |
| `GOOGLE_API_KEY` | If using Google | — | Google Generative AI API key |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Ollama server URL for local models |

Tavily is always required. Set the key for whichever LLM provider you select in the UI or CLI.

## LangSmith tracing (optional)

| Variable | Default | Description |
|----------|---------|-------------|
| `LANGSMITH_API_KEY` | — | LangSmith API key |
| `LANGSMITH_TRACING` | `false` | Enable trace export |
| `LANGSMITH_PROJECT` | `deep-researcher` | LangSmith project name |

View traces at [smith.langchain.com](https://smith.langchain.com/).

## Application settings

| Variable | Default | Description |
|----------|---------|-------------|
| `DEEP_RESEARCHER_DATA_DIR` | `.data` | Directory for SQLite databases and persisted reports |

## Runtime limits

These guard against runaway cost, memory growth, and SSRF abuse:

| Variable | Default | Description |
|----------|---------|-------------|
| `DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS` | `1800` | Wall-clock timeout per research run (seconds) |
| `DEEP_RESEARCHER_MAX_EXECUTOR_RUNS` | `100` | Max completed runs retained in memory |
| `DEEP_RESEARCHER_MAX_RUN_EVENTS` | `5000` | Max stream events stored per run |
| `DEEP_RESEARCHER_MAX_PAGE_CONTENT_CHARS` | `50000` | Max markdown chars passed to the LLM per page |
| `DEEP_RESEARCHER_MAX_FETCH_RESPONSE_BYTES` | `2000000` | Max HTTP response size when fetching pages |

The CLI `--timeout` flag overrides `DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS` for that invocation.

## Agent behavior (code defaults)

These are defined in `Settings` but are not currently exposed as environment variables:

| Setting | Default | Description |
|---------|---------|-------------|
| `max_concurrent_research_units` | `3` | Max parallel sub-agents per delegation round |
| `max_researcher_iterations` | `3` | Max orchestrator delegation rounds |

## Supported models

Use these **model IDs** with the CLI `--model` flag or in the UI sidebar.

| Model ID | Provider | Label | Compute parameter |
|----------|----------|-------|-------------------|
| `openai:o3-mini` | OpenAI | OpenAI o3-mini | `reasoning_effort`: `minimal`, `low`, `medium`, `high` |
| `openai:gpt-4o` | OpenAI | OpenAI GPT-4o | — |
| `anthropic:claude-sonnet-4-0` | Anthropic | Claude Sonnet 4 | — (default) |
| `google:gemini-2.5-flash` | Google | Gemini 2.5 Flash | `thinking_budget`: `0`, `-1`, `1024`, `8192` |
| `google:gemini-2.0-flash` | Google | Gemini 2.0 Flash | — |
| `ollama:llama3.2` | Ollama | Llama 3.2 (local) | — |

### Compute parameter examples (CLI)

```bash
# OpenAI o3-mini with high reasoning effort
uv run deep-researcher -q "Analyze transformer architectures" -m openai:o3-mini -c high

# Gemini 2.5 Flash with 8192-token thinking budget
uv run deep-researcher -q "Summarize AI safety research" -m google:gemini-2.5-flash -c 8192
```

Note: o3-mini is a reasoning model and does not accept a `temperature` parameter.

## Related docs

- [Getting Started](getting-started.md) — initial setup
- [Usage](usage.md) — CLI flag reference
- [Security](../SECURITY.md) — tool access boundaries and fetch safety

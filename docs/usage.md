# Usage

[← Back to README](../README.md) · [Getting Started](getting-started.md) · [Configuration](configuration.md)

## Streamlit UI

Start the app:

```bash
uv run streamlit run ui/app.py
```

### Sidebar

| Control | Description |
|---------|-------------|
| **Provider** | OpenAI, Anthropic, Google, or Ollama (local) |
| **Model** | Models available for the selected provider |
| **Compute** | Shown when the model supports it (reasoning effort or thinking budget) |
| **New conversation** | Starts a fresh thread ID and clears chat history |

The thread ID (first 8 characters) is shown at the bottom of the sidebar for reference.

### Chat

1. Enter a research question in the chat input
2. While running, the status panel shows live tool calls, sub-agent delegations, and plan updates
3. When complete, the final cited markdown report appears in the chat

### Status panel

The status panel displays the last 20 stream events:

- Tool calls (`tavily_search`, `write_todos`, etc.)
- Sub-agent delegations
- Plan (todo) updates
- Tool results

## CLI reference

```bash
uv run deep-researcher [OPTIONS]
```

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--query` | `-q` | — | Research question to investigate |
| `--model` | `-m` | `anthropic:claude-sonnet-4-0` | Model ID (see [Configuration](configuration.md)) |
| `--compute` | `-c` | — | Compute value (`reasoning_effort` or `thinking_budget`) |
| `--thread-id` | `-t` | auto-generated | Resume a prior conversation thread |
| `--timeout` | — | `1800` | Wall-clock timeout in seconds |
| `--verbose` | `-v` | off | Print stream events to stdout |

### Examples

**Default model, verbose output:**

```bash
uv run deep-researcher \
  --query "What are the main approaches to context engineering for AI agents?" \
  --verbose
```

**OpenAI o3-mini with high reasoning:**

```bash
uv run deep-researcher \
  -q "Compare microservices vs monoliths for early-stage startups" \
  -m openai:o3-mini \
  -c high \
  --verbose
```

**Gemini 2.5 Flash with thinking budget:**

```bash
uv run deep-researcher \
  -q "Research renewable energy adoption in Europe" \
  -m google:gemini-2.5-flash \
  -c 8192
```

**Resume a prior thread:**

```bash
uv run deep-researcher \
  -q "Dig deeper into the European solar market" \
  -t <thread-id-from-previous-run>
```

**Bounded run for testing:**

```bash
uv run deep-researcher -q "What is RAG?" --timeout 300 --verbose
```

## Example research queries

| Type | Query |
|------|-------|
| Comparison | "Compare Python vs JavaScript for backend web development in 2025" |
| Overview | "What are the main approaches to context engineering for AI agents?" |
| Multi-faceted | "Research renewable energy adoption in Europe, Asia, and North America" |
| Technical deep-dive | "Compare RAG vs fine-tuning for LLM applications" |

## Output

- **UI**: Final report rendered as markdown in the chat
- **CLI**: Report printed under a `FINAL REPORT` header, followed by the thread ID
- **Persistence**: Reports are stored at `/final_report.md` in the agent's virtual filesystem (backed by `.data/store.db`). Each run's report is kept separately, so a follow-up does not overwrite an earlier one

## Related docs

- [Getting Started](getting-started.md) — install and first run
- [Configuration](configuration.md) — model IDs and env vars
- [Architecture](architecture.md) — how research runs are executed

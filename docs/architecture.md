# Architecture

[← Back to README](../README.md) · [Usage](usage.md) · [Development](development.md)

Deep Researcher is a multi-agent research system built on [DeepAgents](https://docs.langchain.com/oss/python/deepagents/overview) and LangGraph. An orchestrator agent plans work, delegates web research to isolated sub-agents, and synthesizes findings into a cited markdown report.

## System overview

```mermaid
flowchart LR
    User["User query"] --> Surface["Streamlit UI / CLI"]
    Surface --> Executor["Background Executor"]
    Executor --> Orchestrator["Orchestrator agent"]
    Orchestrator --> Planning["write_todos planning"]
    Orchestrator --> Sub["Research sub-agents"]
    Sub --> Search["Tavily search + page fetch"]
    Orchestrator --> Report["/final_report.md"]
    Executor --> Persist["SQLite checkpoints + report store"]
```

## Component roles

| Component | Location | Responsibility |
|-----------|----------|----------------|
| Streamlit UI | `ui/` | Chat interface, model selection, live status panel |
| CLI | `src/deep_researcher/cli.py` | Headless research runs |
| Executor | `src/deep_researcher/runtime/executor.py` | Background thread execution, run state, timeouts |
| Agent factory | `src/deep_researcher/agent/factory.py` | Builds the DeepAgents graph with tools, sub-agents, backend, checkpointer |
| Orchestrator | DeepAgents built-in + prompts | Plans, delegates, synthesizes, writes report |
| Research sub-agent | `prompts/researcher.py` | Isolated web research via Tavily only |
| Stream parser | `src/deep_researcher/runtime/stream_parser.py` | Converts LangGraph updates to UI events |

## Research workflow

The orchestrator follows a fixed workflow defined in `prompts/orchestrator.py`:

1. **Plan** — create a todo list with `write_todos`
2. **Save request** — write the user's question to `/research_request.md`
3. **Research** — delegate to sub-agents via the `task` tool (never searches directly)
4. **Synthesize** — consolidate findings and deduplicate citations
5. **Write report** — produce `/final_report.md` with inline `[1]` citations and a Sources section
6. **Verify** — confirm the report addresses the original request

Sub-agents operate under a separate system prompt (`prompts/researcher.py`) with a bounded search budget (2–5 Tavily calls depending on query complexity).

## Request flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Streamlit_or_CLI
    participant Exec as ResearchExecutor
    participant Agent as Orchestrator
    participant Sub as SubAgent
    participant Tavily as TavilySearch

    User->>UI: Submit query
    UI->>Exec: start_run(query, model_spec)
    Exec->>Agent: stream(input_state, config)
    Agent->>Agent: write_todos
    Agent->>Sub: task(description)
    Sub->>Tavily: tavily_search(query)
    Tavily-->>Sub: Search results + page content
    Sub-->>Agent: Findings with citations
    Agent->>Agent: write /final_report.md
    Agent-->>Exec: Final state
    Exec-->>UI: RunState with report
    UI-->>User: Display report
```

Key implementation details in `executor.py`:

- Runs execute in a **daemon thread** so the Streamlit UI stays responsive
- Stream mode is `"updates"` — each chunk is parsed into typed `StreamEvent` objects
- A wall-clock **timeout** aborts runs that exceed `DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS`
- Completed runs are **pruned** from memory to prevent unbounded growth

## Agent composition

`factory.py` assembles the graph:

```python
create_deep_agent(
    model=default_model,
    tools=[tavily_search],           # orchestrator also has search (prefer delegation)
    system_prompt=instructions,
    subagents=[research_sub_agent],  # pre-built, Tavily-only, isolated context
    backend=backend,                 # composite virtual filesystem
    checkpointer=checkpointer,       # SQLite thread persistence
)
```

The research sub-agent receives **only** `tavily_search` — no filesystem, planning, or shell tools. It is pre-built with LangChain's `create_agent` because DeepAgents adds filesystem and todo tools to declarative sub-agents. The built-in `general-purpose` sub-agent is disabled for every registered provider. This enforces the security boundary documented in [SECURITY.md](../SECURITY.md).

## Persistence

```mermaid
flowchart TB
    subgraph dataDir ["DEEP_RESEARCHER_DATA_DIR (.data/)"]
        CP["checkpoints.db"]
        ST["store.db"]
    end

    Checkpointer["Thread-local SqliteSaver"] --> CP
    Store["Shared SqliteStore"] --> ST

    Checkpointer -->|"thread_id"| Threads["Multi-turn conversations"]
    Store -->|"virtual paths"| Files["/final_report.md, /research_request.md, /reports/"]
```

| Store | Mechanism | Scope |
|-------|-----------|-------|
| `checkpoints.db` | LangGraph `SqliteSaver` | Thread-local connections, WAL mode |
| `store.db` | LangGraph `SqliteStore` | Shared singleton, durable report storage |

The composite backend (`backends.py`) routes durable paths to the SQLite store and uses an ephemeral `StateBackend` for scratch files:

| Virtual path | Backend | Durability |
|--------------|---------|------------|
| `/final_report.md` | `StoreBackend` | Durable (SQLite), one per run |
| `/research_request.md` | `StoreBackend` | Durable (SQLite), one per run |
| `/reports/*` | `StoreBackend` | Durable (SQLite) |
| Everything else | `StateBackend` | Ephemeral (in-memory) |

Each run gets its own ID, and the report and request are stored under it. Every question, including a follow-up in the same thread, starts without a report file, and earlier reports stay in `store.db`.

## Model hot-swap

Models are selected at runtime via `ModelSpec` and passed through LangGraph config:

- **UI**: sidebar provider/model/compute selectors → `ui/state.py`
- **CLI**: `--model` and `--compute` flags
- **Middleware**: `resolve_chat_model()` in `agent/middleware.py` builds provider-specific kwargs (temperature, reasoning effort, thinking budget)

Supported providers: OpenAI, Anthropic, Google, Ollama. See [Configuration](configuration.md) for model IDs.

## Web fetch safety

The Tavily tool (`tools/tavily_search.py`) fetches full page content after search. Safety controls in `tools/url_safety.py`:

- HTTP/HTTPS schemes only
- Blocked private, loopback, link-local, and metadata hostnames
- Redirect targets validated on each hop
- Response size capped before markdown conversion
- Content truncated before passing to the LLM

## Stream event parsing

`stream_parser.py` converts LangGraph update chunks into typed events for the UI status panel:

| Event kind | Trigger |
|------------|---------|
| `TOOL_CALL` | Agent invokes a tool |
| `TOOL_RESULT` | Tool returns output |
| `SUBAGENT` | Orchestrator delegates via `task` |
| `TODO_UPDATE` | Plan is created or updated |
| `MESSAGE` | Agent text response |
| `NODE` | Graph node executed |

The final report is not parsed from the stream. When a run finishes, the executor loads it from `store.db` by run ID using `read_final_report()` in `backends.py`. If the run wrote no report, the last message is shown instead.

## Related docs

- [Configuration](configuration.md) — model IDs and runtime limits
- [Development](development.md) — extending the agent
- [Security](../SECURITY.md) — tool access matrix and SSRF mitigations

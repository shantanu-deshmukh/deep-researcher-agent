# Deep Researcher

[![CI](https://github.com/shantanu-deshmukh/deep-researcher-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/shantanu-deshmukh/deep-researcher-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Checked with mypy](https://img.shields.io/badge/mypy-strict-blue.svg)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Autonomous multi-agent deep research agent — plans tasks, delegates web research to isolated sub-agents, and synthesizes findings into cited markdown reports.

## Highlights

- **Multi-agent orchestration** — orchestrator plans and delegates; sub-agents research in isolated context
- **Durable persistence** — SQLite-backed thread state and report storage survive restarts
- **Runtime model hot-swap** — switch between OpenAI, Anthropic, Google, and Ollama without code changes
- **Production guardrails** — SSRF-hardened web fetching, run timeouts, memory bounds, strict typing, and CI

## Architecture

```mermaid
flowchart LR
    User["User query"] --> Surface["Streamlit UI / CLI"]
    Surface --> Executor["Background Executor (threaded)"]
    Executor --> Orchestrator["Orchestrator agent"]
    Orchestrator --> Planning["write_todos planning"]
    Orchestrator --> Sub["Research sub-agents"]
    Sub --> Search["Tavily search + page fetch"]
    Orchestrator --> Report["/final_report.md"]
    Executor --> Persist["SQLite checkpoints + report store"]
```

## Quick start

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/), [Tavily](https://tavily.com/) API key, and at least one LLM provider key.

```bash
git clone https://github.com/shantanu-deshmukh/deep-researcher-agent.git
cd deep-researcher-agent
uv sync
cp .env.example .env   # add TAVILY_API_KEY + provider key
```

**Streamlit UI:**

```bash
uv run streamlit run ui/app.py
```

**CLI:**

```bash
uv run deep-researcher --query "Compare RAG vs fine-tuning for LLM applications" --verbose
```

See [docs/getting-started.md](docs/getting-started.md) for detailed setup, first-run checks, and local data paths.

## Tech stack

- **Agent framework:** DeepAgents, LangGraph
- **LLM providers:** OpenAI, Anthropic, Google GenAI, Ollama
- **Web search:** Tavily + SSRF-safe page fetching
- **UI:** Streamlit
- **Persistence:** SQLite (checkpoints + report store)
- **Tooling:** uv, ruff, mypy (strict), pytest

## Project structure

```
src/deep_researcher/   # Agent engine (factory, tools, runtime, config)
ui/                    # Streamlit frontend
tests/                 # Unit and integration tests
docs/                  # Detailed documentation
```

## Documentation

| Guide                                      | Description                                      |
| ------------------------------------------ | ------------------------------------------------ |
| [Getting Started](docs/getting-started.md) | Install, configure, and run locally              |
| [Configuration](docs/configuration.md)     | Environment variables, model IDs, runtime limits |
| [Usage](docs/usage.md)                     | UI walkthrough and CLI reference                 |
| [Architecture](docs/architecture.md)       | System design, request flow, persistence         |
| [Deployment](docs/deployment.md)           | Docker, health checks, production notes          |
| [Development](docs/development.md)         | Dev setup, testing, extending the agent          |
| [Security](SECURITY.md)                    | Tool access boundaries and fetch safety          |
| [Contributing](CONTRIBUTING.md)            | Code style and PR guidelines                     |

## 👨🏻‍💻 Author

[Shantanu Deshmukh](https://shantanudeshmukh.com)

Full stack developer with experience in building E2E AI applications.

[Linkedin](https://www.linkedin.com/in/shantanud/)
/ [Twitter](https://twitter.com/askshantanu) / [AngelList](https://angel.co/u/dshantanu)

## License

[MIT](LICENSE)

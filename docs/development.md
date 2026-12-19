# Development

[← Back to README](../README.md) · [Architecture](architecture.md) · [Contributing](../CONTRIBUTING.md)

## Dev environment setup

```bash
git clone https://github.com/shantanu-deshmukh/deep-researcher-agent.git
cd deep-researcher-agent
uv sync --group dev
cp .env.example .env
# Add API keys for manual testing
```

## Quality checks

Run the full check suite (matches CI):

```bash
uv run ruff check .
uv run ruff format .
uv run mypy src
uv run pytest
```

Or individually:

| Command | Purpose |
|---------|---------|
| `uv run ruff check .` | Lint (E, F, I, UP, B, SIM rules) |
| `uv run ruff format .` | Auto-format |
| `uv run ruff format --check .` | Format check only (CI) |
| `uv run mypy src` | Strict type checking |
| `uv run pytest` | Unit and integration tests |

CI runs all of the above on every push and pull request to `main`/`master`.

## Project structure

```
deep-researcher-agent/
├── src/deep_researcher/       # Core agent engine
│   ├── agent/                 # Factory, backends, checkpointer, middleware
│   ├── config/                # Settings and model registry
│   ├── prompts/               # Orchestrator and sub-agent system prompts
│   ├── runtime/               # Executor and stream parser
│   └── tools/                 # Tavily search and URL safety
├── ui/                        # Streamlit frontend
│   ├── app.py                 # Entry point
│   ├── state.py               # Session state management
│   └── components/            # Sidebar, chat, status panel
├── tests/
│   ├── unit/                  # Settings, models, tools, executor, etc.
│   └── integration/           # End-to-end executor with mocks
├── docs/                      # Documentation (you are here)
├── .github/workflows/ci.yml   # CI pipeline
├── Dockerfile                 # Container image for Streamlit UI
├── pyproject.toml             # Dependencies and tool config
└── uv.lock                    # Locked dependency versions
```

## Extending the project

### Add a model provider

1. Add the provider API key to `.env.example` and `config/settings.py`
2. Register models in `src/deep_researcher/config/models.py`
3. Add unit tests in `tests/unit/test_models.py`
4. Update [Configuration](configuration.md) with the new model IDs

### Add a custom tool

1. Create the tool in `src/deep_researcher/tools/`
2. Register in `agent/factory.py` (or sub-agent config only)
3. Add unit tests with mocked external calls
4. Update [SECURITY.md](../SECURITY.md) tool access matrix if the tool has security implications

### Modify prompts

Orchestrator and sub-agent prompts live in `src/deep_researcher/prompts/`. Changes here affect agent behavior directly. Run manual tests after prompt edits — unit tests cover assembly but not LLM output quality.

## Testing strategy

- **Unit tests** mock all external services (Tavily, LLM providers, HTTP fetches)
- **Integration tests** verify the executor lifecycle with a mocked agent graph, and report saving with the real graph and a scripted model
- CI uses placeholder API keys — no real API calls in automated tests

To run a specific test file:

```bash
uv run pytest tests/unit/test_executor.py -v
```

## Code style

- Python 3.12+, type hints on public APIs
- `mypy --strict` on `src/deep_researcher/`
- Ruff for linting and formatting (100-char line length)
- Prompt files exempt from E501 (line length)

See [CONTRIBUTING.md](../CONTRIBUTING.md) for the pull request checklist.

## Related docs

- [Architecture](architecture.md) — system design deep dive
- [Contributing](../CONTRIBUTING.md) — PR guidelines
- [Security](../SECURITY.md) — security model

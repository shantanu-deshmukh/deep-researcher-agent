# Contributing to Deep Researcher

Thank you for your interest in contributing!

For detailed development setup, testing, and project structure, see [docs/development.md](docs/development.md).

## Development Setup

```bash
uv sync --group dev
cp .env.example .env
```

## Code Style

- Python 3.12+, type hints on public APIs
- Run `uv run ruff check .` and `uv run ruff format .` before committing
- Run `uv run mypy src` for type checking
- Run `uv run pytest` for tests

## Adding a Model Provider

1. Add provider key to `.env.example` and `config/settings.py`
2. Register models in `src/deep_researcher/config/models.py`
3. Add unit tests in `tests/unit/test_models.py`

## Adding a Custom Tool

1. Create tool in `src/deep_researcher/tools/`
2. Register in `agent/factory.py` (or sub-agent config only)
3. Add unit tests with mocked external calls
4. Document in [docs/configuration.md](docs/configuration.md) if user-facing

## Pull Request Checklist

- [ ] Tests pass (`uv run pytest`)
- [ ] Lint passes (`uv run ruff check .`)
- [ ] Type check passes (`uv run mypy src`)
- [ ] No secrets or `.env` files included
- [ ] README or docs updated if behavior changes

## Project Structure

```
src/deep_researcher/   # Core agent engine
ui/                    # Streamlit frontend
tests/                 # Unit and integration tests
docs/                  # Detailed documentation
local/                 # Gitignored — implementation tracker (not committed)
```

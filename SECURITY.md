# Security Policy

For deployment guidance and production hardening, see [docs/deployment.md](docs/deployment.md).

## Design Principles

Deep Researcher operates under a **trust the LLM** paradigm. Security boundaries are enforced through tool access restrictions, not prompt filtering alone.

## Safe Defaults

| Control | Implementation |
|---------|----------------|
| No shell execution | `LocalShellBackend` is **not** used |
| Sub-agent tool restriction | Sub-agents receive **Tavily search only** — no filesystem or planning tools |
| Filesystem scope | Virtual filesystem uses in-memory/state backends scoped to application data; reports persist in SQLite under `DEEP_RESEARCHER_DATA_DIR` |
| Web fetch safety | Page fetches block private/loopback/link-local addresses and enforce response size limits |
| Run limits | Configurable wall-clock timeout, executor run retention, and event caps |
| Secrets | `.env` is gitignored; never commit API keys |

## Tool Access Matrix

| Tool | Orchestrator | Sub-agent |
|------|-------------|-----------|
| `tavily_search` | Yes | Yes |
| `write_todos` | Yes (built-in) | No |
| Filesystem (read/write/edit) | Yes (built-in) | No |
| `task` (sub-agent delegation) | Yes (built-in) | No |
| Shell execution | **No** | **No** |

## SSRF Mitigations

The Tavily search tool fetches URLs returned by search results. To reduce SSRF risk:

- Only `http` and `https` schemes are allowed
- Hostnames resolving to private, loopback, link-local, or reserved IP ranges are blocked
- Redirect targets are validated before each hop
- Response bodies are capped by `DEEP_RESEARCHER_MAX_FETCH_RESPONSE_BYTES`
- Markdown content passed to the LLM is truncated by `DEEP_RESEARCHER_MAX_PAGE_CONTENT_CHARS`

## Reporting Vulnerabilities

If you discover a security issue, please open a private security advisory on GitHub or contact the maintainers directly. Do not open public issues for undisclosed vulnerabilities.

## User Responsibilities

- Keep API keys confidential
- Review agent outputs before acting on them
- Do not expose the Streamlit app to untrusted networks without authentication
- Monitor LangSmith traces for unexpected tool invocations

# Deployment

[← Back to README](../README.md) · [Getting Started](getting-started.md) · [Configuration](configuration.md)

## Docker

The included [Dockerfile](../Dockerfile) packages the Streamlit UI with all runtime dependencies.

### Build

```bash
docker build -t deep-researcher .
```

### Run

```bash
docker run --env-file .env -p 8501:8501 -v deep-researcher-data:/data deep-researcher
```

| Flag | Purpose |
|------|---------|
| `--env-file .env` | Inject API keys and configuration |
| `-p 8501:8501` | Expose Streamlit on port 8501 |
| `-v deep-researcher-data:/data` | Persist SQLite databases across restarts |

The container sets `DEEP_RESEARCHER_DATA_DIR=/data` so checkpoints and reports survive container restarts when the volume is mounted.

### Health check

The Dockerfile includes a health check that polls Streamlit's built-in endpoint:

```
GET http://127.0.0.1:8501/_stcore/health
```

Configure your orchestrator (Docker Compose, Kubernetes, etc.) to use this for liveness probes.

## Production considerations

### Authentication

The Streamlit app has **no built-in authentication**. Do not expose it directly to the public internet.

Recommended approaches:

| Approach | When to use |
|----------|-------------|
| Reverse proxy + OAuth2 (e.g. oauth2-proxy) | Team or public-facing deployment |
| VPN or internal network only | Internal research tool |
| Cloud provider IAP / identity-aware proxy | GCP/AWS managed deployments |

See [SECURITY.md](../SECURITY.md) for the full security model.

### Secrets management

- Never bake API keys into the Docker image
- Use `--env-file`, Docker secrets, or your platform's secret manager
- Rotate keys periodically; monitor usage via provider dashboards and LangSmith

### Resource limits

Research runs can be long-running and token-intensive. Consider:

- Setting `DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS` appropriately for your use case
- Running a single instance (Streamlit is not designed for high concurrency)
- Monitoring LLM and Tavily API spend

### Data persistence

Mount a volume at `/data` (or set `DEEP_RESEARCHER_DATA_DIR`) to retain:

- Conversation threads (`checkpoints.db`)
- Generated reports (`store.db`)

Back up this volume if reports need to survive infrastructure changes.

## CI/CD

The project includes a GitHub Actions workflow ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) that runs on push and pull requests:

- Ruff lint and format check
- Mypy strict type checking
- Pytest (35 tests, mocked external services)

Use this as a gate before deploying new images.

## Related docs

- [Configuration](configuration.md) — runtime limits and env vars
- [Security](../SECURITY.md) — tool boundaries and SSRF mitigations
- [Development](development.md) — local dev setup

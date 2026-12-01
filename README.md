# DocuMind

Document assistant for small Polish companies: ingests PDFs (contracts, invoices, offers),
extracts validated data with Claude and answers questions via hybrid RAG (pgvector + FTS),
an agent and an MCP server.

Status: day 0, project skeleton only. See [docs/progress.md](docs/progress.md).

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/), Docker, make, git (on Windows use Git Bash).

```bash
make setup                 # dependencies, git hooks, .env from .env.example
make up && make migrate    # Postgres with pgvector
uv run uvicorn documind.api.app:create_app --factory   # GET http://127.0.0.1:8000/health
```

Set `ANTHROPIC_API_KEY` in `.env` before using features that call Claude.

`make help` lists all commands; `make check` runs every quality gate.

## Documentation

- [Specification](docs/spec.md) (Polish)
- [Business context](docs/business.md) (Polish)
- [Conventions](docs/conventions.md) (Polish)
- [Architecture decisions](docs/adr/) (Polish)

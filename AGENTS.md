# DocuMind

Document assistant for small Polish companies: ingests PDFs (contracts, invoices,
offers), extracts typed data, answers questions via RAG, an agent and an MCP server.
Spec: docs/spec.md. Business context: docs/business.md. Rules: docs/conventions.md.
Decisions: docs/adr/. Current state of the plan: docs/progress.md (read it first).

## Commands

- make setup        install deps, pre-commit hooks, copy .env.example
- make up / down    start / stop Postgres (pgvector) in Docker
- make migrate      alembic upgrade head
- make fmt          ruff format + ruff check --fix
- make check        lock check + pre-commit + mypy + lint-imports + tests (needs make up; run before every push)
- make test-unit    fast unit tests only
- make evals        quality evals against evals/baseline.json (costs money, ask first)

Always run things through make or uv run. Never pip install, never activate a venv by hand.

## Where new code goes

- Endpoint, CLI command, MCP tool -> api/, cli.py, mcp_server.py. Parse input, call a service, format output. Nothing else.
- Use case (ingest a file, answer a question, list expiring contracts) -> services/
- Agent loop and tool definitions -> agent/
- PDF reading, classification, extraction graph -> extraction/
- Chunking, embeddings, hybrid search, RRF -> retrieval/
- Any call to Claude -> llm/ (only place that imports the anthropic SDK)
- Any SQL or ORM query -> db/repositories/ (only place that touches the session)
- Pydantic models shared across layers -> schemas/
- Prompt text -> prompts/*.md, loaded by prompts/loader.py. Never inline prompts in Python.

## Layers (enforced by lint-imports)

cli|api|mcp_server -> agent -> services -> extraction|retrieval -> llm|db -> schemas, config, errors, prompts, observability.
Higher layers import lower ones, never the reverse. extraction and retrieval do not import each other:
extraction declares the Indexer protocol in extraction/ports.py, services/ wires the implementation.
If lint-imports fails, move the code. Do not hide the import inside a function.

## Rules the linters do not check

- Every external input (HTTP, LLM output, files, env) goes through a Pydantic model before use.
- Errors: raise DocuMindError subclasses with an ErrorCode. Never HTTPException outside api/. Never bare except.
- Money is Decimal (NUMERIC(14,2) in DB), never float. Timestamps are datetime.now(UTC).
- Every LLM call goes through llm/ and logs purpose, model, tokens, cost_usd, latency_ms to llm_calls.
- Never log document text, personal data or API keys.
- Config only via documind.config.Settings. No os.environ anywhere else.
- The model never writes SQL. Agent tools take typed parameters; services build the queries.
- Heavy CPU work (Hugging Face models, embeddings) runs in asyncio.to_thread.

## Gotchas

- multilingual-e5 needs prefixes: "query: " for questions, "passage: " for chunks. Missing prefix = bad search.
- e5 input limit is 512 tokens; chunks are 400 tokens with 60 overlap and never cross a page.
- Postgres FTS uses the 'simple' config (no Polish stemmer). The tsv column is GENERATED, never written by Python.
- Evals are excluded from pytest by default (-m 'not evals'). Do not run them unless asked.
- Scanned PDF = fewer than 50 text characters per page on average.

## Tests

- Unit tests use fakes from tests/fakes/ (FakeLLMClient, FakeEmbedder), not mocks of our own classes.
- Tests of the real Anthropic client replay recordings from tests/cassettes/.
- A bug fix starts with a test that fails without the fix.
- Never add sleep, skip or retries to make a flaky test pass. Find the cause.

## Workflow

- One task = one branch (feat/..., fix/..., docs/...) = one PR, under ~400 changed lines.
- Show a plan and wait for approval before writing code.
- Commits: Conventional Commits in English, e.g. feat(extraction): add correction loop.
- After a task: update docs/progress.md and CHANGELOG.md (Unreleased). New architectural decision -> new ADR from docs/adr/template.md.
- Code, names, commits, PR titles and descriptions in English. docs/ and prompts in Polish.
- Never read or print .env. Never commit secrets or real customer documents.

## Learning mode

The owner is relearning Python with this project. Code he does not understand is not merged.

- Owner writes the core: Pydantic schemas with validators, PDF text extraction,
  ingest service, extraction graph nodes, RRF, agent loop and tools, /ask, /agent/chat.
  Claude writes the rest: scaffolding, CI, Docker, migrations, sample generators, fakes.
- For owner code: give the plan, write the tests first, create the module with
  signatures, docstrings and `raise NotImplementedError  # TODO(human): <hint>`.
  Do not write the body unless the owner explicitly says "write it for me".
  When he is stuck, escalate hints: concept -> which function or library -> pseudocode.
- Review owner code like a senior: point to the line, explain why, ask a question
  before giving the fix.
- After every task, before the commit command: explain the diff in Polish, in plain
  language, 5-10 sentences: what was built, why this way, one concept worth learning,
  one question to check my understanding.
- The owner writes the "Czego się nauczyłem" line in docs/progress.md himself. Leave it empty.
- Never push a branch that still has NotImplementedError; make check must pass.

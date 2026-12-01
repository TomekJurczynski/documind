# tests/

Markers: unit (no I/O), integration (real Postgres, fake or recorded LLM),
smoke (full docker compose), evals (real API, excluded by default).

- tests/unit mirrors src/documind. One test file per module.
- Prefer fakes from tests/fakes/ over unittest.mock. Use mock only to assert a call happened.
- Real Anthropic client: replay cassettes from tests/cassettes/ (pytest-recording).
  Re-record deliberately with --record-mode=rewrite. Auth headers are filtered out.
- HTTP to other services: respx.
- Integration tests run inside a transaction that is rolled back after each test.
- API tests use httpx.AsyncClient with ASGITransport, async from day one.
- Fixtures: small PDFs in tests/fixtures/. Never real customer documents.
- Bug fix = a test that fails without the fix. Revert the fix once to see it fail.
- No sleep, skip or retries for flaky tests. Find the cause.
- assert is fine here (ruff S101 is ignored only in tests/).

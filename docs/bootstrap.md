# DocuMind — pliki startowe repozytorium (dzień 0)

Dec 1, 2026 · @Tomasz

Ten dokument zawiera gotową treść wszystkich plików, które definiują zasady i narzędzia projektu. Dzięki niemu Claude Code w „dniu 0” niczego nie wymyśla, tylko przepisuje pliki i stawia szkielet, który od razu przechodzi `make check`. Źródłem prawdy pozostają [specyfikacja techniczna](https://claude.ai/artifact/SdKPm5DgdXv6D5eUJLmLPs) i [zasady budowy](https://claude.ai/artifact/RHz3TZf2HzYs9Kj2hkHGmR). Gdy coś tu jest z nimi sprzeczne, poprawiamy ten dokument.

## Jak użyć

**Dzień 0 to tylko szkielet:** narzędzia, zasady, puste pakiety, baza w Dockerze i działające CI. Bez logiki biznesowej, modeli bazy i ekstrakcji, bo to dzień 1 ze specyfikacji.

1. Utwórz puste repozytorium na GitHubie `documind` i sklonuj je. Zainstaluj lokalnie: uv, Docker, git, Claude Code.
2. Wyeksportuj do Markdown trzy dokumenty i zapisz je w repozytorium: specyfikację jako `docs/spec.md`, opis biznesowy jako `docs/business.md`, zasady budowy jako `docs/conventions.md`.
3. Wyeksportuj ten dokument jako `docs/bootstrap.md`. Po dniu 0 możesz go usunąć, bo jego treść będzie już w plikach.
4. Otwórz Claude Code w katalogu repozytorium, przełącz na tryb planu (Shift+Tab) i wklej polecenie z ostatniej sekcji.
5. Zatwierdź plan, poczekaj na wykonanie, przejrzyj diff i sprawdź kryteria gotowości. Potem pierwszy commit, push i włączenie ochrony gałęzi `main` w ustawieniach GitHuba.

**Co jest w dokumencie:** pełne `AGENTS.md`, trzy lokalne `AGENTS.md`, szablon i dziewięć ADR-ów, konfiguracja narzędzi (pyproject, Makefile, pre-commit, Claude Code, CI, Docker, `.env.example`) i polecenie startowe. Wersji bibliotek celowo nie przypinamy: `uv add` wybierze aktualne i zapisze je w `uv.lock`.

## AGENTS.md (katalog główny)

Pamięć projektu dla agentów AI. Po utworzeniu: `ln -s AGENTS.md CLAUDE.md`. Ma około 100 linii, tylko rzeczy prawdziwe dla całego projektu; szczegóły są w `docs/`.

```markdown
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
- make check        lock check + pre-commit + mypy + lint-imports + tests (run before every push)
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
- Code, names, commits in English. docs/ and prompts in Polish.
- Never read or print .env. Never commit secrets or real customer documents.
```

## Lokalne AGENTS.md

Krótkie pliki w katalogach z własnymi regułami, jak w pydantic-ai. Agent wczytuje je, gdy pracuje w danym katalogu, więc główny `AGENTS.md` może zostać krótki.

**`src/documind/llm/AGENTS.md`**

```markdown
# llm/

The only package that talks to Anthropic. Everything else depends on the LLMClient
protocol in client.py, never on anthropic_client.py directly.

- LLMClient protocol: async methods, typed inputs and outputs (Pydantic). Tests use
  tests/fakes/FakeLLMClient implementing the same protocol.
- Retries: tenacity, 5 attempts, exponential backoff 1-30 s, only on 429, 529 and 5xx.
  Never retry 4xx validation errors.
- Every call sets an explicit timeout and a `purpose` (classify, extract, answer, agent).
- Every call writes one llm_calls row: purpose, model, tokens_in, tokens_out, cost_usd,
  latency_ms, ok. Prices per million tokens live in pricing.py.
- Structured output = tool use with the Pydantic schema as the tool input schema; the
  response is validated with the same model.
- Map SDK exceptions to LLMUnavailable (with ErrorCode) at this boundary. No SDK
  exception types leak to callers.
- Model names come from Settings (CLASSIFY_MODEL, EXTRACT_MODEL, ANSWER_MODEL).
```

**`src/documind/extraction/AGENTS.md`**

```markdown
# extraction/

Ingest pipeline as a LangGraph StateGraph:
dedupe -> extract_text -> classify -> extract -> validate -> store_and_index.

- State is a typed model; nodes are small async functions in nodes.py, wiring in graph.py.
- classify: local zero-shot model first (local_classifier.py); call Claude Haiku only
  when confidence < LOCAL_CLASSIFIER_THRESHOLD.
- validate: on Pydantic ValidationError go back to extract with the error message,
  max 2 retries, then status needs_review with a readable reason.
- Checkpointer: Postgres, thread id = document sha256, so an interrupted import resumes.
- Do not import retrieval/. Indexing goes through the Indexer protocol in ports.py.
- The Hugging Face model is loaded once (lazy singleton) and run in asyncio.to_thread.
- Scans (< 50 chars per page on average) are sent to Claude as page images.
```

**`tests/AGENTS.md`**

```markdown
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
```

## Decyzje architektoniczne (ADR)

Każdy blok poniżej to osobny plik w `docs/adr/`. Wszystkie mają status `accepted` i datę dnia 0. Szablon to skrócony MADR 4.0.

**`docs/adr/template.md`**

```markdown
# NNNN. Tytuł decyzji jako krótkie zdanie

- Status: proposed | accepted | superseded by NNNN
- Data: RRRR-MM-DD

## Kontekst i problem
Dwa, trzy zdania: jaki problem rozwiązujemy i jakie mamy ograniczenia.

## Rozważane opcje
1. Opcja A
2. Opcja B

## Decyzja
Wybieramy opcję X, ponieważ ...

## Konsekwencje
- Plusy: ...
- Minusy i koszty: ...

## Potwierdzenie
Jak sprawdzimy, że decyzja działa (test, metryka evals, import-linter).
```

**`0000-uzywamy-adr.md`**

```markdown
# 0000. Zapisujemy decyzje architektoniczne jako ADR w formacie MADR

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Projekt powstaje szybko i z pomocą AI. Bez zapisu decyzji po tygodniu nie będzie wiadomo, dlaczego coś zrobiono tak, a nie inaczej, a AI zacznie „poprawiać” świadome wybory.

## Rozważane opcje
1. Decyzje tylko w opisach PR
2. Jeden plik DECISIONS.md
3. Osobny plik na decyzję w docs/adr/ (MADR)

## Decyzja
Opcja 3. Jeden plik na decyzję da się linkować, recenzować w PR i zastąpić nowym bez przepisywania historii.

## Konsekwencje
- Plusy: historia decyzji jest w repozytorium, AI czyta ją przed zmianami.
- Minusy i koszty: kilka minut na każdą decyzję.

## Potwierdzenie
Szablon PR ma punkt „ADR dodany lub niepotrzebny”. Zaakceptowanych ADR nie edytujemy; zmiana decyzji = nowy ADR ze statusem „supersedes”.
```

**`0001-uklad-src-i-uv.md`**

```markdown
# 0001. Układ src/ i uv jako menedżer projektu

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Potrzebujemy powtarzalnego środowiska dla mnie, AI i CI oraz układu, w którym testy działają na zainstalowanym pakiecie.

## Rozważane opcje
1. pip + requirements.txt, układ płaski
2. Poetry, układ src/
3. uv + pyproject.toml + uv.lock, układ src/

## Decyzja
Opcja 3. uv jest najszybszy, ma lockfile i zarządza wersją Pythona; układ src/ zapobiega przypadkowym importom z katalogu roboczego. Tak samo robią szablon FastAPI i cookiecutter-uv.

## Konsekwencje
- Plusy: jedno polecenie (uv sync) odtwarza środowisko; CI sprawdza uv lock --locked.
- Minusy i koszty: zależności dodajemy tylko przez uv add.

## Potwierdzenie
make check sprawdza zgodność uv.lock z pyproject.toml.
```

**`0002-postgres-pgvector.md`**

```markdown
# 0002. Postgres + pgvector zamiast osobnej bazy wektorowej

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Potrzebujemy danych z typami (faktury, umowy), wektorów i wyszukiwania pełnotekstowego. Mała firma nie utrzyma kilku baz.

## Rozważane opcje
1. Postgres + osobna baza wektorowa (Qdrant, Pinecone)
2. Postgres 16 + pgvector

## Decyzja
Opcja 2. Dane, wektory i pełnotekstowe w jednej bazie pozwalają na zapytania hybrydowe i filtry w jednym SQL, jedną kopię zapasową i jedne transakcje. Tak działa R2R.

## Konsekwencje
- Plusy: prostsza infrastruktura, spójność danych, filtry po metadanych za darmo.
- Minusy i koszty: przy milionach wektorów trzeba będzie stroić HNSW; dla MVP to nie problem.

## Potwierdzenie
Test integracyjny wyszukiwania hybrydowego na prawdziwym Postgresie w CI.
```

**`0003-warstwa-services-i-import-linter.md`**

```markdown
# 0003. Wspólna warstwa services/ i warstwy pilnowane przez import-linter

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Te same operacje (import pliku, pytanie, lista umów) są dostępne z CLI, API, agenta i MCP. Bez wspólnej warstwy logika rozjedzie się na cztery kopie.

## Rozważane opcje
1. Logika w endpointach i komendach
2. Warstwa services/ + układ warstw sprawdzany ręcznie w review
3. Warstwa services/ + kontrakty import-linter w pre-commit i CI

## Decyzja
Opcja 3. Wejścia (cli, api, mcp_server, agent) tylko tłumaczą wejście i wołają services/. Kolejność warstw i zakazy (SDK Anthropic tylko w llm/, FastAPI tylko w api/) sprawdza automat. Wzorce: Cosmic Python (service layer), Onyx (granice importów przy commicie).

## Konsekwencje
- Plusy: jedna implementacja przypadku użycia, łatwe testy serwisów z atrapami.
- Minusy i koszty: trochę więcej plików; extraction/ potrzebuje portu Indexer zamiast importu retrieval/.

## Potwierdzenie
lint-imports przechodzi w pre-commit i w CI.
```

**`0004-model-nie-pisze-sql.md`**

```markdown
# 0004. Model nigdy nie generuje SQL; tylko narzędzia z parametrami

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Agent odpowiada na pytania o liczby (faktury po terminie, suma za kwartał). Text-to-SQL jest kuszący, ale grozi wyciekiem danych, błędnymi wynikami i atakami przez treść dokumentów.

## Rozważane opcje
1. Model pisze SQL, uruchamiany na koncie tylko do odczytu
2. Model wybiera narzędzie i podaje parametry; SQL budują serwisy

## Decyzja
Opcja 2. Narzędzia mają schematy Pydantic (np. list_invoices(status, date_from, date_to)), a zapytania są w db/repositories/.

## Konsekwencje
- Plusy: przewidywalne, testowalne zapytania; brak SQL injection przez prompt.
- Minusy i koszty: pytanie spoza narzędzi dostaje odpowiedź „nie umiem”; nowe pytania wymagają nowego narzędzia.

## Potwierdzenie
Testy narzędzi agenta z nieprawidłowymi parametrami; evals agenta na pytaniach o liczby.
```

**`0005-wyszukiwanie-hybrydowe-rrf.md`**

```markdown
# 0005. Wyszukiwanie hybrydowe z RRF

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Dokumenty firmowe zawierają numery, NIP-y i nazwy własne, które wyszukiwanie wektorowe gubi, oraz sformułowania, których nie znajdzie wyszukiwanie po słowach.

## Rozważane opcje
1. Tylko wektorowe
2. Hybrydowe z ważoną sumą wyników
3. Hybrydowe z Reciprocal Rank Fusion

## Decyzja
Opcja 3: top 20 wektorowo (HNSW, cosinus) + top 20 pełnotekstowo (kolumna tsvector generowana przez Postgres, konfiguracja simple, websearch_to_tsquery), łączone RRF z k = 60; do modelu trafia 6 fragmentów. RRF nie wymaga normalizacji wyników. Ten sam układ stosuje R2R.

## Konsekwencje
- Plusy: dobre wyniki dla nazw i dla parafraz, bez strojenia wag.
- Minusy i koszty: dwa zapytania zamiast jednego; brak polskiego stemmera w Postgresie.

## Potwierdzenie
Testy jednostkowe RRF; evals wyszukiwania (trafienie w top 5) porównane z baseline.
```

**`0006-embeddingi-lokalne-e5.md`**

```markdown
# 0006. Embeddingi lokalne: intfloat/multilingual-e5-base

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Potrzebujemy embeddingów dla polskich dokumentów. Wysyłanie treści umów do kolejnego zewnętrznego API zwiększa koszt i ryzyko RODO.

## Rozważane opcje
1. Zewnętrzne API embeddingów
2. Lokalny model wielojęzyczny przez sentence-transformers

## Decyzja
Opcja 2: multilingual-e5-base (768 wymiarów, limit 512 tokenów, obowiązkowe prefiksy "query: " i "passage: "). Fragmenty po 400 tokenów z zakładką 60, bez przechodzenia przez granicę strony.

## Konsekwencje
- Plusy: zero kosztów, dane nie opuszczają serwera, dobra jakość dla polskiego.
- Minusy i koszty: model w pamięci (ok. 1 GB), wolniejsze indeksowanie na CPU. Embedder jest za protokołem, więc można go podmienić.

## Potwierdzenie
Test jednostkowy sprawdza prefiksy i wymiar 768; evals wyszukiwania.
```

**`0007-langgraph-i-dwa-agenty.md`**

```markdown
# 0007. LangGraph dla ingestu; agent w dwóch wersjach (SDK i LangChain)

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Ingest ma rozgałęzienia (skan albo tekst, lokalna albo LLM-owa klasyfikacja), pętlę poprawek i musi się wznawiać po awarii. Rynek pracy oczekuje znajomości LangGraph i LangChain, a ja chcę też rozumieć, co dzieje się pod spodem.

## Rozważane opcje
1. Własny kod asyncio dla ingestu, jeden agent na SDK
2. LangGraph dla ingestu, jeden agent na LangChain
3. LangGraph dla ingestu, dwa agenty: własna pętla na SDK i create_agent z LangChain, porównane w evals

## Decyzja
Opcja 3. Graf daje stan, krawędzie warunkowe i checkpointer w Postgresie. Dwa agenty z tymi samymi narzędziami pozwalają zmierzyć różnicę jakości i kosztu zamiast ją zakładać.

## Konsekwencje
- Plusy: wznawianie importu, porównanie w liczbach, oba frameworki w portfolio.
- Minusy i koszty: więcej zależności; narzędzia muszą być zdefiniowane raz i adaptowane do obu wersji.

## Potwierdzenie
Test przerwania i wznowienia importu; raport evals porównujący agentów.
```

**`0008-prompty-w-plikach-z-evals.md`**

```markdown
# 0008. Prompty w plikach, wersjonowane razem z evals

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Zmiana jednego zdania w prompcie może pogorszyć ekstrakcję bez żadnego błędu w testach.

## Rozważane opcje
1. Prompty jako stałe w kodzie
2. Prompty w zewnętrznym narzędziu
3. Prompty jako pliki .md w src/documind/prompts/, zmiany sprawdzane evals

## Decyzja
Opcja 3. Prompty są w repozytorium, przechodzą przez review, a każda zmiana w prompts/ uruchamia evals porównane z evals/baseline.json.

## Konsekwencje
- Plusy: historia zmian, review, regresje widoczne w liczbach.
- Minusy i koszty: evals kosztują, więc w CI uruchamiamy je tylko z etykietą run-evals.

## Potwierdzenie
PR zmieniający prompts/ bez wyniku evals nie spełnia Definition of Done.
```

## Konfiguracja narzędzi

### Inicjalizacja i zależności

Na dzień 0 instalujemy tylko to, czego używa szkielet i narzędzia. Biblioteki ML i frameworki dochodzą w dniu, w którym są potrzebne, żeby CI nie pobierało od pierwszego dnia kilku GB torcha.

```bash
uv init --package --name documind --python 3.12 .
uv add fastapi "uvicorn[standard]" pydantic pydantic-settings "sqlalchemy[asyncio]" asyncpg alembic pgvector typer structlog httpx anthropic
uv add --dev pytest pytest-asyncio pytest-cov pytest-recording respx mypy ruff import-linter pre-commit codespell
```

| Dzień | Dodajemy |
| --- | --- |
| 1 | `pymupdf`, `reportlab` (dev, generator próbek) |
| 2 | `tenacity`, `langgraph`, `langgraph-checkpoint-postgres`, `transformers`, `torch` |
| 3 | `sentence-transformers` |
| 5–6 | `langchain`, `langchain-anthropic` |
| 7 | `mcp` |

### pyproject.toml (sekcje narzędzi)

Dopisane pod tym, co wygeneruje `uv init`. Sekcja `[project.scripts]` zastępuje wygenerowaną.

```toml
[project.scripts]
documind = "documind.cli:app"

[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "UP", "SIM", "RUF", "ASYNC", "C4", "S", "T20", "DTZ", "TRY"]
ignore = [
    "E501",   # długość linii pilnuje ruff format
    "TRY003", # DocuMindError(code, detail) przyjmuje komunikat z założenia
]

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101"]
"scripts/**" = ["T20"]

[tool.mypy]
python_version = "3.12"
strict = true
files = ["src"]
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --strict-markers -m 'not evals'"
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
markers = [
    "unit: pure logic, no I/O",
    "integration: real Postgres, fake or recorded LLM",
    "smoke: full docker compose",
    "evals: real API, costs money, excluded by default",
]

[tool.coverage.run]
branch = true
source = ["src/documind"]

[tool.coverage.report]
fail_under = 85
skip_empty = true
show_missing = true

[tool.codespell]
skip = "tests/cassettes/*,uv.lock,docs/*,src/documind/prompts/*"

[tool.importlinter]
root_package = "documind"
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Warstwy DocuMind"
type = "layers"
layers = [
    "cli | api | mcp_server",
    "agent",
    "services",
    "extraction | retrieval",
    "llm | db",
    "schemas : config : errors : prompts : observability",
]

[[tool.importlinter.contracts]]
name = "SDK Anthropic tylko w llm/"
type = "forbidden"
source_modules = ["documind.services", "documind.agent", "documind.extraction", "documind.retrieval", "documind.api"]
forbidden_modules = ["anthropic"]

[[tool.importlinter.contracts]]
name = "FastAPI tylko w api/"
type = "forbidden"
source_modules = ["documind.services", "documind.agent", "documind.extraction", "documind.retrieval", "documind.db", "documind.llm"]
forbidden_modules = ["fastapi", "starlette"]
```

Próg pokrycia 85% na start obowiązuje dla całego pakietu. Polski tekst jest w `docs/` i `prompts/`, dlatego codespell (słownik angielski) je pomija.

**`tests/conftest.py`**: marker nadawany automatycznie według katalogu, żeby `-m unit` działało bez ręcznego oznaczania.

```python
from pathlib import Path

import pytest

LEVELS = ("unit", "integration", "smoke", "evals")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        parts = Path(item.path).parts
        for level in LEVELS:
            if level in parts:
                item.add_marker(getattr(pytest.mark, level))
```

### Makefile

```makefile
.DEFAULT_GOAL := help
.PHONY: help setup up down migrate fmt lint test-unit test check smoke evals

help: ## Lista komend
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: ## Zależności, hooki pre-commit, .env z przykładu
	uv sync
	uv run pre-commit install --install-hooks
	test -f .env || cp .env.example .env

up: ## Start Postgresa (pgvector)
	docker compose up -d db --wait

down: ## Stop kontenerów
	docker compose down

migrate: ## Migracje bazy
	uv run alembic upgrade head

fmt: ## Formatowanie i automatyczne poprawki
	uv run ruff format .
	uv run ruff check --fix .

lint: ## Lock, pre-commit, typy, warstwy
	uv lock --locked
	uv run pre-commit run --all-files
	uv run mypy
	uv run lint-imports

test-unit: ## Testy jednostkowe
	uv run pytest -m unit

test: ## Testy jednostkowe i integracyjne z pokryciem
	uv run pytest -m "unit or integration" --cov --cov-report=term-missing

check: lint test ## Obowiązkowe przed każdym pushem

smoke: ## Testy smoke na pełnym docker compose (od dnia 8)
	docker compose up -d --build --wait
	uv run pytest -m smoke

evals: ## Evals z porównaniem do baseline (od dnia 7, kosztuje)
	uv run python -m evals.run --compare evals/baseline.json
```

Uwaga: w Makefile wcięcia muszą być tabulatorami. Hook `no-commit-to-branch` sprawdzany w `make lint` przez `pre-commit run` na gałęzi `main` zgłosi błąd, więc `make check` uruchamiamy na gałęzi zadania.

### .pre-commit-config.yaml

```yaml
default_install_hook_types: [pre-commit, commit-msg]
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: no-commit-to-branch
        args: [--branch, main]
      - id: check-added-large-files
        args: [--maxkb=1024]
        exclude: ^(evals/golden/|tests/cassettes/|uv\.lock$)
      - id: check-merge-conflict
      - id: check-toml
      - id: check-yaml
      - id: detect-private-key
      - id: end-of-file-fixer
      - id: trailing-whitespace

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.15.7
    hooks:
      - id: ruff-check
        args: [--fix, --exit-non-zero-on-fix]
      - id: ruff-format

  - repo: https://github.com/codespell-project/codespell
    rev: v2.4.1
    hooks:
      - id: codespell

  - repo: https://github.com/zizmorcore/zizmor-pre-commit
    rev: v1.23.1
    hooks:
      - id: zizmor

  - repo: https://github.com/compilerla/conventional-pre-commit
    rev: v4.2.0
    hooks:
      - id: conventional-pre-commit
        stages: [commit-msg]

  - repo: local
    hooks:
      - id: lint-imports
        name: lint-imports (warstwy)
        entry: uv run lint-imports
        language: system
        types: [python]
        pass_filenames: false
```

Numery `rev` to punkt startowy. Po instalacji uruchamiamy `uv run pre-commit autoupdate`, które ustawi najnowsze wersje.

### .claude/settings.json

Uprawnienia w stylu pydantic-ai plus zakaz czytania `.env` i hook formatujący po każdej edycji.

```json
{
  "permissions": {
    "allow": [
      "Bash(uv run:*)",
      "Bash(uv sync:*)",
      "Bash(uv lock:*)",
      "Bash(make:*)",
      "Bash(docker compose:*)",
      "Bash(git status:*)",
      "Bash(git diff:*)",
      "Bash(git log:*)",
      "Bash(git show:*)",
      "Bash(ls:*)",
      "Bash(grep:*)",
      "Bash(rg:*)"
    ],
    "ask": [
      "Bash(uv add:*)",
      "Bash(git commit:*)",
      "Bash(git push:*)"
    ],
    "deny": [
      "Read(./.env)",
      "Bash(cat .env:*)"
    ]
  },
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|MultiEdit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "uv run ruff format --quiet . && uv run ruff check --fix --quiet . || true"
          }
        ]
      }
    ]
  }
}
```

### CI: .github/actions/setup-env/action.yml

```yaml
name: setup-env
description: Install uv and Python, sync locked dependencies
runs:
  using: composite
  steps:
    - uses: astral-sh/setup-uv@v7 # przypiąć do pełnego SHA tego taga
      with:
        enable-cache: true
    - run: uv sync --locked
      shell: bash
```

### CI: .github/workflows/ci.yml

Na dzień 0 dwa joby: `quality` i `tests`. Joby `smoke` i `evals` dochodzą w dniach 7–8.

```yaml
name: ci
on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  quality:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v5 # przypiąć do SHA
        with:
          persist-credentials: false
      - uses: ./.github/actions/setup-env
      - run: uv lock --locked
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy
      - run: uv run lint-imports

  tests:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    services:
      db:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_USER: documind
          POSTGRES_PASSWORD: documind
          POSTGRES_DB: documind
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U documind"
          --health-interval 5s --health-timeout 5s --health-retries 10
    env:
      DATABASE_URL: postgresql+asyncpg://documind:documind@localhost:5432/documind
      ANTHROPIC_API_KEY: sk-ant-ci-dummy
    steps:
      - uses: actions/checkout@v5 # przypiąć do SHA
        with:
          persist-credentials: false
      - uses: ./.github/actions/setup-env
      - run: uv run alembic upgrade head
      - run: uv run pytest -m "unit or integration" --cov --cov-report=term-missing
```

Przypięcie akcji do SHA: `git ls-remote https://github.com/actions/checkout refs/tags/v5`, a obok SHA zostawiamy komentarz z tagiem. Bez tego zizmor zgłosi błąd. Dependabot (`.github/dependabot.yml`, ekosystemy `uv` i `github-actions`, raz w tygodniu) aktualizuje oba miejsca.

### docker-compose.yml

```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: documind
      POSTGRES_PASSWORD: documind
      POSTGRES_DB: documind
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U documind"]
      interval: 5s
      timeout: 5s
      retries: 10

volumes:
  pgdata:
```

Rozszerzenie `vector` włącza pierwsza migracja w dniu 1 (`CREATE EXTENSION IF NOT EXISTS vector`). Obraz `pgvector/pgvector` ma je już zainstalowane.

### .env.example

Treść 1:1 ze specyfikacji (sekcja „Konfiguracja”). Plik `.env` jest w `.gitignore`.

```bash
# --- wymagane ---
ANTHROPIC_API_KEY=sk-ant-...

# --- baza ---
DATABASE_URL=postgresql+asyncpg://documind:documind@localhost:5432/documind

# --- modele ---
CLASSIFY_MODEL=claude-haiku-5-5
EXTRACT_MODEL=claude-sonnet-5-5
ANSWER_MODEL=claude-sonnet-5-5
LOCAL_CLASSIFIER=MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7
EMBEDDING_MODEL=intfloat/multilingual-e5-base
EMBEDDING_DIM=768

# --- parametry ---
LOCAL_CLASSIFIER_THRESHOLD=0.80
INGEST_CONCURRENCY=5
MAX_FILE_MB=20
CHUNK_TOKENS=400
CHUNK_OVERLAP=60
RETRIEVAL_TOP_K=6
NOT_FOUND_THRESHOLD=0.80
AGENT_MAX_STEPS=8

# --- logi ---
LOG_LEVEL=INFO
LOG_JSON=true
```

### Kod szkieletu (dzień 0)

Kod piszemy tylko tam, gdzie bez niego narzędzia nie miałyby czego sprawdzić:

- `config.py`: klasa `Settings(BaseSettings)` z polami odpowiadającymi każdej zmiennej z `.env.example` (`SecretStr` dla klucza`, progi jako float z walidacją zakresu 0–1`) i funkcja `get_settings()` z `lru_cache`.
- `errors.py`: `ErrorCode(StrEnum)` z wartościami `not_found`, `invalid_input`, `extraction_failed`, `validation_failed`, `llm_unavailable`, `internal` oraz `DocuMindError(code, detail)` i cztery podklasy z zasad.
- `observability.py`: `configure_logging(level, json)` dla structlog.
- `api/app.py`: `create_app()` z endpointem `GET /health` → `{"status": "ok"}` i handlerem `DocuMindError` w `api/errors.py`.
- `cli.py`: aplikacja typer z komendą `documind version`.
- `db/session.py`: async engine i `async_sessionmaker` z `Settings.database_url`; `alembic init -t async alembic`, `env.py` czyta URL z `Settings`, `file_template` z datą, brak migracji.
- Pozostałe pakiety z drzewa w zasadach: tylko `__init__.py` z jednozdaniowym docstringiem, `mcp_server.py` i `prompts/loader.py` jako puste moduły z docstringiem.
- Testy jednostkowe: `Settings` czyta zmienne środowiskowe, mapowanie `ErrorCode` → status HTTP, `/health` przez `httpx.AsyncClient` + `ASGITransport`, `documind version` przez `typer.testing.CliRunner`.

## Kryteria gotowości dnia 0

Dzień 0 jest skończony, gdy wszystkie punkty są spełnione na gałęzi `chore/bootstrap`, a po scaleniu także na `main`:

- [ ] `make setup` działa na czystym klonie, `make help` wypisuje komendy
- [ ] `make up` uruchamia Postgresa, a `make migrate` kończy się bez błędu (brak migracji to OK)
- [ ] `make check` przechodzi: lock, pre-commit (ruff, codespell, zizmor, lint-imports), mypy strict, testy z pokryciem ≥ 85%
- [ ] `uv run uvicorn documind.api.app:create_app --factory` odpowiada na `GET /health`
- [ ] `uv run documind version` wypisuje wersję
- [ ] Commit z wiadomością spoza Conventional Commits jest odrzucany przez hook
- [ ] `CLAUDE.md` jest symlinkiem do `AGENTS.md`; istnieją trzy lokalne `AGENTS.md`
- [ ] `docs/adr/` zawiera szablon i ADR 0000–0008
- [ ] Istnieją `docs/progress.md` (dzień 0 zrobiony, następny: dzień 1), `CHANGELOG.md` z sekcją Unreleased, `.gitignore` (m.in. `.env`, `.venv`, `__pycache__`, `.coverage`), `.github/pull_request_template.md` i `.github/dependabot.yml`
- [ ] CI na PR jest zielone: joby `quality` i `tests`
- [ ] Po squash merge: tag `v0.0.1`, ochrona gałęzi `main` w GitHubie (wymagany PR i zielone CI)

## Polecenie startowe dla Claude Code

Przed wklejeniem: repozytorium na GitHubie utwórz z plikiem README, żeby `main` istniał, i od razu przejdź na gałąź `git switch -c chore/bootstrap`. Hook `no-commit-to-branch` zablokuje commity na `main`, więc cały dzień 0 idzie przez PR, tak jak każde kolejne zadanie.

```
Przeczytaj docs/bootstrap.md, docs/conventions.md i docs/spec.md.

Zadanie: dzień 0 projektu DocuMind. Postaw szkielet repozytorium
dokładnie według docs/bootstrap.md. Pliki, których treść jest tam
podana (AGENTS.md, lokalne AGENTS.md, ADR-y, pyproject, Makefile,
pre-commit, .claude/settings.json, CI, docker-compose, .env.example),
przepisz 1:1. Nie zmieniaj ich treści; jeśli coś nie działa,
zatrzymaj się i opisz problem.

Strukturę katalogów weź z sekcji „Struktura repozytorium” w
docs/conventions.md. Kod napisz tylko ten z sekcji „Kod szkieletu
(dzień 0)” w bootstrap.md. Bez modeli bazy, ekstrakcji i innej
logiki biznesowej: to dzień 1.

Kolejność: uv init i zależności → pliki konfiguracyjne → pakiety
i kod szkieletu → testy → alembic → CI → dokumentacja (progress,
CHANGELOG, PR template, dependabot) → ln -s AGENTS.md CLAUDE.md.
Akcje w workflowach przypnij do pełnego SHA (git ls-remote).
Na koniec uruchom pre-commit autoupdate.

Najpierw przedstaw plan: lista plików i kolejność. Poczekaj na
akceptację.

Gotowe, gdy spełnione są wszystkie „Kryteria gotowości dnia 0”
z bootstrap.md (poza punktami o GitHubie, które zrobię sam).
Uruchom make check i pokaż wynik. Nie rób commita ani pusha:
przejrzę diff i zrobię to sam.
```

Po dniu 0 każdy kolejny dzień zlecamy tak samo, ale krócej: „Zrealizuj dzień N według docs/spec.md, zgodnie z AGENTS.md i docs/conventions.md. Najpierw plan, zatrzymaj się po spełnieniu kryteriów dnia N”.

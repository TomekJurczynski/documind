# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/), wersjonowanie: [SemVer](https://semver.org/).

## [Unreleased]

### Added

- `scripts/generate_samples.py`: 18 fikcyjnych faktur z pułapkami i `expected.jsonl`
  (na razie bez plików PDF).
- Dane próbne: 12 umów i 2 aneksy z pułapkami (terminy wypowiedzenia, kara umowna na stronie 4).
- Dane próbne: 4 oferty, regulamin, notatka i 2 skany (razem 40 dokumentów, pole `is_scan`),
  `questions_rag.jsonl` (15 pytań z plikiem i stroną) i `questions_agent.jsonl` (10 pytań
  z odpowiedziami wyliczonymi z danych).
- Modele bazy i pierwsza migracja: rozszerzenie `vector`, tabele `documents`, `invoices`,
  `contracts`, `chunks`, `llm_calls`, indeksy HNSW i GIN (ADR 0009).
- Testy integracyjne na osobnej bazie `documind_test`.

### Changed

- Próbna faktura korygująca pokazuje „Kwota do zwrotu” zamiast ujemnej kwoty zapłaconej.
- Tryb nauki: rdzeń pisze właściciel projektu, AI prowadzi i recenzuje; tytuły i opisy PR po angielsku.

### Removed

- `docs/bootstrap.md`: jego treść jest już w plikach repozytorium.

## [0.0.1] - 2026-12-01

### Added

- Szkielet repozytorium: układ `src/`, uv, Makefile, hooki pre-commit, CI (joby `quality` i `tests`).
- Pakiety warstw z kontraktami import-linter.
- `Settings`, błędy domenowe `DocuMindError`, konfiguracja structlog.
- API z `GET /health` i jednym handlerem błędów, komenda `documind version`.
- Asynchroniczny engine bazy i Alembic bez migracji, Postgres z pgvector w Docker Compose.
- Instrukcje dla agentów AI (`AGENTS.md`) i ADR 0000–0008.

# Stan projektu

## Dzień 1 (fundamenty): w trakcie

Zakres i kryteria akceptacji: `docs/spec.md`, sekcje „Plan 8 dni” i „Kryteria akceptacji”.

| # | Gałąź | Zakres | Kryterium akceptacji | Stan |
| --- | --- | --- | --- | --- |
| 1 | `feat/db-models` | Modele, pierwsza migracja, testy na Postgresie | rozszerzenie `vector`, 5 tabel | gotowe do PR |
| 2 | `feat/sample-data` | Fikcyjne dane z pułapkami i 3 pliki JSONL | dane do 40 dokumentów | do zrobienia |
| 3 | `feat/sample-pdf` | Renderowanie PDF-ów i skanów | 40 PDF-ów w `evals/golden/docs` | do zrobienia |
| 4 | `feat/pdf-text` | Tekst stron i wykrywanie skanów w `extraction/pdf.py` | 2 skany rozpoznane | do zrobienia |
| 5 | `feat/cli-ingest` | Repozytorium, serwis, `documind ingest` | 40 rekordów, ponowne uruchomienie dodaje 0 | do zrobienia |

Po zadaniu 5: sprawdzić kryteria dnia, przenieść `Unreleased` do `0.1.0`, tag `v0.1.0`.

### Do zrobienia w zadaniu 5 (`feat/cli-ingest`)

- [ ] `documents.created_at` i `llm_calls.created_at`: dodać `server_default=func.now()` obok
  `default=utc_now`, żeby wiersze wstawiane zwykłym SQL-em (testy, skrypty) też dostawały datę.
  Wymaga nowej migracji Alembic (`alter column ... server_default`), pierwszej nie edytujemy.
  Test: `INSERT` przez `text()` bez `created_at` → wartość nie jest `NULL`.

### Ustalenia do zadań 2–4

- PDF: `pypdfium2` (Apache/BSD) zamiast `pymupdf` (AGPL), także do renderowania stron. W zadaniu 4
  dodać ADR 0010 z porównaniem i poprawić `docs/spec.md` (wszystkie wzmianki o `pymupdf`).
- Zestaw wzorcowy: 40 plików, czyli 38 według tabeli w specyfikacji i 2 dodatkowe skany
  (obrazowe wersje istniejących dokumentów).
- Zależności generatora jako dev: `faker`, `reportlab`. Font DejaVu Sans w `scripts/fonts/`
  razem z plikiem licencji (`reportlab` nie obsłuży polskich znaków bez fontu TTF).
- Zapis strony wyrenderowanej przez `pypdfium2` jako obrazu wymaga Pillow.

## Zrobione: dzień 0 (szkielet), tag `v0.0.1`

Narzędzia, zasady, puste pakiety, kod szkieletu, Postgres w Dockerze i CI.

### Odchylenia od dokumentu startowego (usuniętego po dniu 0)

| Zmiana | Uzasadnienie |
| --- | --- |
| `containers = ["documind"]` w kontrakcie warstw (`pyproject.toml`, `docs/conventions.md`) | Bez tego `lint-imports` szuka modułów najwyższego poziomu i kończy się błędem „Missing layer” |
| `allow_indirect_imports = true` w obu kontraktach `forbidden` | Dozwolona ścieżka `services -> llm -> anthropic` łamałaby kontrakt w dniu 2 |
| `$/.github/actions/setup-env` zamiast `./...` w `ci.yml` | zizmor od 1.30 zgłasza `self-repository`; wymaga runnera 2.336.0 lub nowszego |
| `args` z listą typów w hooku `conventional-pre-commit` | `docs/conventions.md` definiuje własny typ `prompt:` |
| `version = "0.0.1"` w `pyproject.toml` | Zgodność z tagiem po dniu 0 |
| `authors` bez adresu e-mail | Repozytorium nie powinno publikować adresu |
| Akcje GitHub przypięte do SHA (tag w komentarzu) | Wymóg zizmor i `docs/conventions.md` |
| Nowsze `rev` w `.pre-commit-config.yaml` | `pre-commit autoupdate` |
| `CLAUDE.md` z linią `@AGENTS.md` zamiast symlinku | Windows; `AGENTS.md`, `conventions.md` i ADR-y nadal wspominają symlink |
| `ignore-words-list` w `[tool.codespell]` (od dnia 1): `tabele` | Polskie słowo w `CHANGELOG.md`, nie literówka |

## Znane problemy i uwagi

- `make check` wymaga działającego Postgresa (`make up`). Testy integracyjne same tworzą bazę
  `documind_test` i czyszczą jej schemat; bazy `documind` nie ruszają.
- Spec trzyma ceny modeli w `config.py`, a `llm/AGENTS.md` w `llm/pricing.py`. Rozstrzygnąć w dniu 2.

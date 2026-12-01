# DocuMind — zasady budowy i organizacja repozytorium

Dec 1, 2026 · @Tomasz

Ten dokument określa, **jak** budujemy DocuMind. Co budujemy, opisuje [specyfikacja techniczna](https://claude.ai/artifact/SdKPm5DgdXv6D5eUJLmLPs), a dlaczego — [opis biznesowy](https://claude.ai/artifact/VDYaJYMEHiE2181BsomBJ4). Gdy coś tu jest sprzeczne ze specyfikacją, pierwszeństwo ma specyfikacja, a sprzeczność naprawiamy w ADR.

## Wzorce z istniejących projektów

Zasady w tym dokumencie nie są składane z porad z artykułów. Każda ważniejsza reguła ma odpowiednik w jednym z siedmiu publicznych repozytoriów, które przejrzeliśmy plik po pliku (konfiguracja, CI, testy, instrukcje dla AI; stan z grudnia 2026). Wybraliśmy projekty, które rozwiązują ten sam rodzaj problemu co DocuMind (RAG, agenci, FastAPI + Postgres) albo są uznanymi szablonami.

| Repozytorium | Czym jest | Co od niego bierzemy |
| --- | --- | --- |
| pydantic/pydantic-ai | Framework agentów od twórców Pydantic | `AGENTS.md` (z `CLAUDE.md` jako symlinkiem), lokalne `AGENTS.md` w pakietach, `.claude/settings.json`, hooki pre-commit, nagrane odpowiedzi LLM w testach |
| onyx-dot-app/onyx | Produkcyjny system RAG i agentów dla firm (FastAPI, Postgres) | Granice importów sprawdzane przy commicie, błędy z kodem zamiast `HTTPException`, SQL tylko w `db/`, zasady testów regresji i niestabilnych testów |
| SciPhi-AI/R2R | Silnik RAG z API (Postgres + pgvector) | Wyszukiwanie hybrydowe: kolumna `tsvector` generowana przez bazę, `websearch_to_tsquery`, RRF; dostawcy (LLM, embeddingi, baza) za interfejsami, składani w fabryce |
| fastapi/full-stack-fastapi-template | Oficjalny szablon FastAPI | `Settings` w jednym pliku, mypy strict, próg pokrycia w CI, workflow z `persist-credentials: false` i limitem czasu |
| cosmicpython/code | Kod do książki „Architecture Patterns with Python” | Warstwy (domain → service\_layer → adapters → entrypoints), repozytorium jako abstrakcja, fałszywe implementacje w testach jednostkowych |
| fpgmaas/cookiecutter-uv | Popularny szablon projektu Python z uv | Makefile (`install`, `check`, `test`, `help`), `uv lock --locked` w kontroli, zestaw reguł ruff, wspólna akcja CI do instalacji środowiska |
| zhanymkanov/fastapi-best-practices | Praktyki z produkcyjnego monolitu FastAPI | Nazwy w bazie, statyczne i odwracalne migracje z czytelnymi nazwami plików, async vs sync, klient testowy async od pierwszego dnia |

**Reguła → gdzie to widać.** Konkretny plik albo sekcja w repozytorium wzorcowym:

| Nasza reguła | Dowód |
| --- | --- |
| `CLAUDE.md` wskazuje na `AGENTS.md`; pakiety z własnymi regułami mają krótkie lokalne `AGENTS.md` | pydantic-ai: `CLAUDE.md -> AGENTS.md` (symlink), osobne `AGENTS.md` m.in. w `tests/` i `pydantic_ai_slim/pydantic_ai/` |
| Zakaz commitów bezpośrednio na `main` | pydantic-ai `.pre-commit-config.yaml`: hook `no-commit-to-branch` |
| Reguły warstw sprawdzane automatycznie przy commicie | Onyx `backend/AGENTS.md`, sekcja Import Boundaries: hook `import-boundaries`, kontrakty w `lint/import_boundaries.toml` |
| SDK dostawcy LLM importowany tylko w adapterze | Onyx: importy SDK dostawców ograniczone do adapterów tym samym hookiem; R2R: dostawcy składani w `core/main/assembly/factory.py` |
| Testy jednostkowe na fałszywych implementacjach interfejsu | Cosmic Python `tests/unit/test_handlers.py`: `FakeRepository`, `FakeUnitOfWork`, `FakeNotifications` |
| Testy klienta LLM odtwarzane z nagrań | pydantic-ai: katalog `tests/cassettes/`, plugin nagrywający ruch (`@pytest.mark.vcr`) |
| Test regresji musi nie przechodzić bez poprawki | Onyx `AGENTS.md`, sekcja Testing |
| Bez `sleep`, `skip` i ponowień dla niestabilnych testów | Onyx `AGENTS.md`, sekcja Flaky tests |
| Próg pokrycia w CI | szablon FastAPI `.github/workflows/test-backend.yml`: `coverage report --fail-under=90`; pydantic-ai: `fail_under = 100` |
| Błąd domenowy z kodem, jeden handler HTTP | Onyx: `OnyxError` + `OnyxErrorCode`, zakaz `HTTPException` sprawdzany skryptem przy commicie |
| `assert` tylko w testach, timeout przy każdym żądaniu, daty ze strefą | Onyx `backend/AGENTS.md`, Key Rules (ruff S101, S113, DTZ) |
| SQL tylko w `db/` | Onyx: operacje bazy wyłącznie w `onyx/db`, pilnowane przez `lint/check_db_ops_outside_db.py` |
| Kolumna FTS generowana przez Postgres + RRF | R2R `py/core/providers/database/chunks.py`: `GENERATED ALWAYS AS (to_tsvector(...)) STORED`, `websearch_to_tsquery`, `rrf_k` |
| `make check` = zgodność locka + pre-commit + typy | cookiecutter-uv `Makefile`: `uv lock --locked`, `pre-commit run -a`, mypy |
| Workflow CI bez zapisanych poświadczeń i z limitem czasu | szablon FastAPI `test-backend.yml`: `persist-credentials: false`, `timeout-minutes` |
| Nazwy tabel i plików migracji | fastapi-best-practices: sekcje o konwencjach nazw w bazie i o Alembicu |

**Czego świadomie nie bierzemy:**

- **Pakietu na domenę** z fastapi-best-practices (`auth/`, `posts/`, każdy z własnym routerem, serwisem i modelami). To układ dla dużego monolitu z wieloma domenami. DocuMind ma jedną domenę i potok przetwarzania, więc dzielimy go na warstwy, jak Cosmic Python.
- **Pełnego Unit of Work i szyny zdarzeń** z Cosmic Python. Na tydzień pracy wystarczy repozytorium i jedna sesja bazy na żądanie.
- **100% pokrycia** z pydantic-ai. To biblioteka, od której zależy wiele projektów; w projekcie portfolio próg 85% dla rdzenia daje większość korzyści.
- **Testów integracyjnych bez żadnych atrap**, jak w Onyx. Onyx ma pełne środowisko testowe z prawdziwymi usługami; my uruchamiamy prawdziwą bazę, a LLM zastępujemy nagraniami.

## Zasady nadrzędne

Osiem reguł, które rozstrzygają wątpliwości, gdy nic innego w dokumencie ich nie rozstrzyga.

1. **`main` jest zawsze zielony.** Na `main` trafia tylko kod, który przechodzi lint, typy i testy. Zepsuty `main` naprawiamy przed jakąkolwiek inną pracą.
2. **Małe kroki.** Jedno zadanie to jedna gałąź i jeden pull request, celujemy w mniej niż 400 zmienionych linii. Duże zadanie dzielimy, zanim zaczniemy.
3. **Testy są częścią zadania.** Zadanie bez testów nie jest skończone. Zmiana promptu bez uruchomienia evals też nie.
4. **Prompty to kod.** Leżą w repozytorium, przechodzą przez review i mają swoje testy regresji (evals).
5. **Narzędzia pilnują zasad, nie pamięć.** Każdą regułę, którą da się sprawdzić automatycznie (styl, typy, zależności między warstwami, format commitów), sprawdza automat.
6. **Decyzje są zapisane.** Każda decyzja, którą ktoś mógłby później zakwestionować, ma swój ADR. Odpowiedź „bo tak wyszło” nie istnieje.
7. **Rozumiesz każdą linię, którą commitujesz.** Dotyczy to też kodu napisanego przez AI. Jeśli nie umiesz go wyjaśnić, nie trafia do repozytorium.
8. **Sekrety nigdy w repozytorium.** Konfiguracja pochodzi ze zmiennych środowiskowych; w repozytorium jest tylko `.env.example`.

## Struktura repozytorium

Układ `src/` (domyślny w `uv` i zalecany przez PyPA), bo testy uruchamiają się wtedy na zainstalowanym pakiecie, a nie na przypadkowych plikach z katalogu. Ta struktura zastępuje uproszczone drzewo ze specyfikacji.

```
documind/
├── AGENTS.md                  # instrukcje dla agentów AI (do ~150 linii)
├── CLAUDE.md -> AGENTS.md     # symlink, jak w pydantic-ai
├── README.md                  # problem, szybki start, wyniki evals
├── CHANGELOG.md               # Keep a Changelog
├── Makefile                   # jedyny sposób uruchamiania komend
├── pyproject.toml             # zależności + ruff, mypy, pytest, coverage, import-linter
├── uv.lock
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── .pre-commit-config.yaml
├── .claude/settings.json      # uprawnienia i hooki Claude Code
├── .github/
│   ├── actions/setup-env/     # wspólna instalacja uv + Pythona (jak cookiecutter-uv)
│   ├── workflows/ci.yml       # quality, tests, smoke
│   ├── workflows/evals.yml    # evals na PR z etykietą run-evals
│   ├── pull_request_template.md
│   └── dependabot.yml
├── docs/
│   ├── spec.md                # specyfikacja techniczna
│   ├── business.md            # opis biznesowy
│   ├── conventions.md         # ten dokument
│   ├── progress.md            # stan planu, przekazanie między sesjami
│   └── adr/                   # template.md, 0000-..., 0001-...
├── alembic.ini                # file_template = data_slug
├── alembic/versions/          # np. 2026-12-02_create_document.py
├── src/documind/
│   ├── config.py              # Settings (pydantic-settings)
│   ├── errors.py              # DocuMindError + ErrorCode
│   ├── observability.py       # konfiguracja structlog
│   ├── schemas/               # domain.py, api.py, tools.py
│   ├── prompts/               # *.md + loader.py
│   ├── db/                    # models.py, session.py, repositories/ (jedyne miejsce z SQL)
│   ├── llm/                   # client.py (protokół), anthropic_client.py, pricing.py, AGENTS.md
│   ├── extraction/            # graph.py, nodes.py, pdf.py, local_classifier.py, ports.py, AGENTS.md
│   ├── retrieval/             # chunking.py, embeddings.py, search.py, rrf.py, indexer.py
│   ├── services/              # ingest.py, documents.py, invoices.py, contracts.py, ask.py
│   ├── agent/                 # tools.py, custom_loop.py, langchain_agent.py
│   ├── api/                   # app.py, deps.py, errors.py (jedyny handler błędów), routers/
│   ├── mcp_server.py
│   └── cli.py
├── tests/
│   ├── AGENTS.md              # jak pisać testy: atrapy, nagrania, markery
│   ├── conftest.py
│   ├── fakes/                 # FakeLLMClient, FakeEmbedder
│   ├── cassettes/             # nagrane odpowiedzi API (VCR), bez kluczy
│   ├── fixtures/              # małe PDF-y
│   ├── unit/                  # struktura jak w src/documind/
│   ├── integration/
│   └── smoke/
├── evals/
│   ├── golden/                # docs/, expected.jsonl, questions_*.jsonl
│   ├── baseline.json          # wyniki odniesienia
│   ├── run.py
│   └── report.md
└── scripts/generate_samples.py
```

**Gdzie trafia nowy kod:**

| Jeśli piszesz… | …to trafia do |
| --- | --- |
| Endpoint, komendę CLI albo narzędzie MCP | `api/`, `cli.py`, `mcp_server.py`: tylko parsowanie wejścia i wywołanie funkcji z `services/`, zero logiki |
| Przypadek użycia („zaimportuj folder”, „zadaj pytanie”) | `services/` |
| Krok przetwarzania dokumentu | `extraction/` |
| Cokolwiek o wyszukiwaniu i embeddingach | `retrieval/` |
| Zapytanie SQL | `db/repositories/`, nigdy w serwisie ani endpointcie |
| Wywołanie modelu | wyłącznie przez `llm/client.py` |
| Model danych Pydantic | `schemas/` |
| Tekst promptu | `prompts/*.md` |

**Reguły warstw.** Wyższa warstwa może importować niższe, nigdy odwrotnie. Moduły w jednej warstwie oznaczone jako niezależne nie importują się nawzajem.

&#91;embedded content: warstwy DocuMind · 6 poziomów, importy tylko w dół\]

Gdy `extraction/` musi zapisać fragmenty do indeksu, nie importuje `retrieval/`. Definiuje protokół `Indexer` w `extraction/ports.py`, a `services/ingest.py` przekazuje mu implementację z `retrieval/` (odwrócenie zależności). Reguły sprawdza automat:

```toml
[tool.importlinter]
root_package = "documind"
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Warstwy DocuMind"
type = "layers"
containers = ["documind"]
layers = [
    "cli | api | mcp_server",
    "agent",
    "services",
    "extraction | retrieval",
    "llm | db",
    "schemas : config : errors : prompts : observability",
]

# SDK dostawcy tylko w adapterze llm/ (wzór: granice importów w Onyx)
[[tool.importlinter.contracts]]
name = "SDK Anthropic tylko w llm/"
type = "forbidden"
source_modules = ["documind.services", "documind.agent", "documind.extraction", "documind.retrieval", "documind.api"]
forbidden_modules = ["anthropic"]

# HTTP zna tylko warstwa api/ (wzór: zakaz HTTPException poza handlerem w Onyx)
[[tool.importlinter.contracts]]
name = "FastAPI tylko w api/"
type = "forbidden"
source_modules = ["documind.services", "documind.agent", "documind.extraction", "documind.retrieval", "documind.db", "documind.llm"]
forbidden_modules = ["fastapi", "starlette"]
```

`|` oznacza moduły niezależne (nie mogą się importować nawzajem), `:` — moduły tej samej warstwy, które mogą.

## Konwencje kodu

Wszystko, co się da, egzekwują `ruff` i `mypy`. Poniższe zasady dotyczą rzeczy, których narzędzia nie sprawdzą.

| Obszar | Zasada | Wzorzec |
| --- | --- | --- |
| Wersja i styl | Python 3.12, ruff format (linia 100 znaków). Reguły ruff: E, W, F, I, B, UP, SIM, RUF, ASYNC, C4, S (bezpieczeństwo), T20 (zakaz `print`), DTZ (daty ze strefą), TRY | cookiecutter-uv (S, TRY, SIM, C4, RUF), Onyx (S101, S113, DTZ) |
| Typy | `mypy --strict` dla `src/`. Każda publiczna funkcja ma pełne typy. `Any` tylko z komentarzem, dlaczego | szablon FastAPI (`strict = true`), pydantic-ai |
| Nazwy | Moduły i funkcje snake\_case, klasy PascalCase, stałe UPPER\_CASE. Nazwa pliku mówi, za co odpowiada. Zakaz `utils.py` i `helpers.py` jako „worka na wszystko” | fastapi-best-practices (stałe nazwy plików w module) |
| Granice systemu | Dane z zewnątrz (API, odpowiedzi LLM, konfiguracja, pliki) zawsze przechodzą przez model Pydantic. Wewnątrz operujemy na zwalidowanych obiektach | fastapi-best-practices („Excessively use Pydantic”) |
| Asercje | `assert` tylko w testach. W kodzie jawny `raise` z opisem, bo `python -O` usuwa asserty. Ruff S101 z wyjątkiem `tests/` | Onyx Key Rules, cookiecutter-uv (`per-file-ignores`) |
| Błędy | Hierarchia w `errors.py`: `DocuMindError(code: ErrorCode, detail)` → `ExtractionError`, `ValidationFailed`, `LLMUnavailable`, `NotFound`. Kody tylko z enuma `ErrorCode`. Warstwy poniżej `api/` nie znają HTTP; jeden handler w `api/errors.py` mapuje kod na status i zwraca `{"error_code", "detail"}`. Zakaz pustego `except:` i `except Exception: pass` | Onyx (`OnyxError` + `OnyxErrorCode`) |
| Wywołania zewnętrzne | Każde wywołanie HTTP i LLM ma jawny timeout. Ponawianie (tenacity) tylko w `llm/`, nigdy w serwisach | Onyx (S113), R2R (dostawcy) |
| Baza danych | SQL tylko w `db/repositories/`. Serwisy wołają repozytoria, nie sesję. Złożone łączenia i agregacje robi Postgres, nie Python | Onyx (operacje tylko w `db/`), Cosmic Python (repozytorium), fastapi-best-practices (SQL-first) |
| Nazwy w bazie | snake\_case, tabele w liczbie mnogiej jak w specyfikacji (`documents`, `chunks`; ADR 0009), `_at` dla znaczników czasu, `_date` dla dat. Jawna `naming_convention` w `MetaData` dla indeksów i kluczy | fastapi-best-practices |
| Migracje | Statyczne i odwracalne (`downgrade` działa). Nazwa pliku `RRRR-MM-DD_slug.py` przez `file_template` w `alembic.ini` | fastapi-best-practices |
| Logowanie | Tylko structlog, nigdy `print`. Zdarzenia snake\_case z polami, np. `log.info("document_processed", doc_id=..., cost_usd=...)`. Każde wywołanie LLM loguje operację, model, tokeny i koszt. Nigdy nie logujemy treści dokumentów ani kluczy API | Onyx (tagowanie każdego wywołania LLM operacją) |
| Konfiguracja | Jeden obiekt `Settings` (pydantic-settings), wstrzykiwany. `os.environ` nie występuje nigdzie poza `config.py` | szablon FastAPI (`app/core/config.py`) |
| Async | Operacje I/O (baza, HTTP, LLM) są asynchroniczne. Ciężkie obliczenia (model Hugging Face, embeddingi) i synchroniczne SDK idą przez `asyncio.to_thread`, żeby nie blokować pętli | fastapi-best-practices (sekcje o async i sync SDK) |
| Dane | Kwoty `Decimal`, daty `date`, znaczniki czasu `datetime.now(UTC)` | Onyx (DTZ) |
| Docstringi | Styl Google dla publicznych funkcji i klas. Komentarze wyjaśniają „dlaczego”, nie „co” | — |
| Zależności | Tylko przez `uv add` (lub `uv add --dev`). `uv.lock` jest w repozytorium, a `make check` sprawdza `uv lock --locked`. Nowa biblioteka produkcyjna wymaga uzasadnienia w opisie PR | cookiecutter-uv (`make check`) |
| Język | Kod, nazwy, commity i komentarze po angielsku. Dokumentacja (`docs/`) i prompty po polsku | — |

## Git: gałęzie, commity, pull requesty, wersje

Pracujemy w modelu GitHub Flow: jedna gałąź `main` i krótko żyjące gałęzie zadań, scalane przez pull request.

**Gałęzie:** `typ/krótki-opis`, np. `feat/extraction-graph`, `fix/nip-checksum`, `docs/adr-0004`. Gałąź żyje najwyżej 1–2 dni. Bezpośredni push na `main` jest zablokowany w ustawieniach repozytorium (branch protection), merge tylko po zielonym CI.

**Commity:** format [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/): `typ(zakres): opis` w trybie rozkazującym, po angielsku.

| Typ | Kiedy | Przykład |
| --- | --- | --- |
| `feat` | Nowa funkcja | `feat(extraction): add correction loop after validation` |
| `fix` | Poprawka błędu | `fix(retrieval): keep page number when splitting chunks` |
| `test` | Tylko testy | `test(schemas): cover invalid NIP checksum` |
| `refactor` | Zmiana bez zmiany zachowania | `refactor(services): extract invoice queries` |
| `prompt` | Zmiana promptu (typ własny projektu) | `prompt(extract): require ISO dates` |
| `docs` | Dokumentacja, ADR | `docs(adr): 0005 use RRF for hybrid search` |
| `chore`, `ci`, `build` | Narzędzia, CI, zależności | `ci: run import-linter on PR` |

Zakresy odpowiadają pakietom: `extraction`, `retrieval`, `services`, `agent`, `api`, `mcp`, `cli`, `db`, `llm`, `evals`. Zmiana łamiąca zgodność (np. schemat API) dostaje `!` po typie i stopkę `BREAKING CHANGE:`.

**Pull requesty:** merge przez *squash*, więc tytuł PR staje się commitem na `main` i musi być w formacie Conventional Commits. Szablon PR (`.github/pull_request_template.md`) zawiera:

- Co i dlaczego (2–3 zdania, link do zadania lub dnia z planu)
- Jak przetestowano (komendy i wynik)
- Wpływ na evals (jeśli dotyczy: przed i po)
- Lista kontrolna: testy dodane, ADR dodany lub niepotrzebny, CHANGELOG zaktualizowany, `CLAUDE.md` aktualny

**Wersje i CHANGELOG:** wersjonowanie semantyczne od `0.1.0`. Każdy ukończony dzień planu to wersja minor i tag (`v0.1.0` po dniu 1, `v0.8.0` po dniu 8). `CHANGELOG.md` w formacie [Keep a Changelog](https://keepachangelog.com/): sekcja `Unreleased` uzupełniana w każdym PR, przy tagu przenoszona do numeru wersji.

## Pętla budowy

Pracujemy w dwóch pętlach: małej (jedno zadanie, od kilkudziesięciu minut do kilku godzin) i dużej (jeden dzień planu).

&#91;embedded content: pętla budowy · od zadania do merge, z dwiema bramkami jakości\]

Evals uruchamiamy tylko wtedy, gdy zmiana dotyka promptów, ekstrakcji, wyszukiwania, agenta albo parametrów modelu. Spadek wyniku powyżej progu to sygnał, żeby wrócić do implementacji, tak samo jak czerwony test.

**Mała pętla (zadanie):**

1. Wybierz jedno zadanie z dnia planu. Jeśli zajmie więcej niż pół dnia albo dotknie więcej niż dwóch pakietów, podziel je.
2. Utwórz gałąź z aktualnego `main`.
3. Poproś AI o plan (sekcja „Praca z AI”) i zatwierdź go.
4. Napisz test, który opisuje oczekiwane zachowanie i na razie nie przechodzi.
5. Implementuj, aż test przejdzie. Uruchamiaj `make check`; czerwony wynik znaczy powrót do kroku 5.
6. Jeśli zmiana dotyczy zachowania modelu, uruchom `make evals` i porównaj z baseline.
7. Przeczytaj cały diff. Przy większych zmianach zrób review w osobnej sesji AI.
8. Zaktualizuj dokumentację: ADR, `CHANGELOG.md`, `docs/progress.md`.
9. Otwórz PR z szablonu. Po zielonym CI zrób squash merge i usuń gałąź.

**Duża pętla (dzień planu):**

- **Start dnia:** przeczytaj `docs/progress.md` i kryteria akceptacji dnia; rozpisz dzień na 3–6 zadań i dopisz je do `progress.md`.
- **W trakcie:** mała pętla dla każdego zadania. `main` po każdym merge jest zielony i działa.
- **Koniec dnia:** sprawdź wszystkie kryteria akceptacji dnia, przenieś `Unreleased` w `CHANGELOG.md` do nowej wersji, ustaw tag (`git tag v0.N.0`), zapisz w `progress.md`, co zostało i jakie są znane problemy.
- **Gdy dzień się nie domyka:** nieskończone zadania przechodzą na następny dzień z notatką w `progress.md`. Nie obniżamy kryteriów i nie pomijamy testów, żeby „zdążyć”.

## Pętla testów

Testy są podzielone na cztery poziomy, które różnią się szybkością, kosztem i tym, czego dotykają. Im niżej, tym więcej testów i tym częściej je uruchamiamy.

| Poziom | Marker `pytest` | Co testuje | Zależności | Czas | Kiedy uruchamiany |
| --- | --- | --- | --- | --- | --- |
| Jednostkowe | `unit` | Czyste funkcje: walidatory, chunking, RRF, parsowanie, reguły terminów | Żadne (bez I/O) | sekundy | Przy każdym zapisie (`make test-unit`), w CI na każdy push |
| Integracyjne | `integration` | Repozytoria bazy, endpointy API, graf ingestu, narzędzia agenta | Postgres w Dockerze; LLM zastąpiony atrapą | do 2 min | Przed pushem (`make test`), w CI na każdy PR |
| Smoke | `smoke` | Cała ścieżka: upload PDF → `/ask` → cytat | Pełny `docker compose`, atrapa LLM | kilka min | W CI przed merge do `main` |
| Evals | `evals` | Jakość zachowania: ekstrakcja, klasyfikacja, wyszukiwanie, agent | Prawdziwe API Claude, zestaw wzorcowy | 5–15 min, kosztuje | Ręcznie (`make evals`) i w CI na PR, który zmienia zachowanie (niżej) |

**Zasady:**

- **Evals są domyślnie wyłączone** w pytest (`addopts = "-m 'not evals'"`), żeby zwykłe testy nie kosztowały pieniędzy i nie zależały od sieci.
- **Atrapy zamiast mocków dla własnych interfejsów.** `FakeLLMClient` i `FakeEmbedder` w `tests/fakes/` implementują te same protokoły co prawdziwe klasy, tak jak `FakeRepository` w Cosmic Python. Kod produkcyjny dostaje zależność przez wstrzyknięcie i nie wie, z którą implementacją rozmawia. `unittest.mock` tylko tam, gdzie trzeba sprawdzić, że coś zostało wywołane.
- **Nagrania dla prawdziwego API.** Testy klienta Anthropic odtwarzają odpowiedzi z `tests/cassettes/` (pytest-recording / VCR.py), jak pydantic-ai. Nagranie odświeżamy świadomie (`--record-mode=rewrite`), a nagłówki z kluczami API są wycinane przed zapisem.
- **Test najpierw dla czystych funkcji.** Walidator NIP, reguły terminów i RRF piszemy w stylu TDD: test, implementacja, refaktor.
- **Każdy błąd to najpierw test, który bez poprawki nie przechodzi.** Cofnij poprawkę, zobacz czerwony test, przywróć poprawkę (zasada z Onyx).
- **Niestabilny test naprawiamy, nie ukrywamy.** Bez `sleep`, `skip` i ponowień; szukamy przyczyny: wyścigu, zależności od kolejności albo od czasu (Onyx).
- **Pokrycie:** min. 85% dla `services/`, `extraction/` i `retrieval/`, sprawdzane w CI (`coverage report --fail-under=85`; szablon FastAPI ma 90%). Pokrycie to dolna granica, nie cel.
- **Testy są niezależne:** każdy test integracyjny działa w transakcji wycofywanej po teście; kolejność uruchamiania nie ma znaczenia. Klient testowy API jest asynchroniczny od pierwszego dnia (`httpx.AsyncClient`), jak radzi fastapi-best-practices.

**Evals jako testy regresji.** Każda zmiana, która może zmienić zachowanie modelu, uruchamia zestaw wzorcowy, a nie tylko zmiany w kodzie. Dotyczy to katalogów `prompts/`, `extraction/`, `retrieval/` i `agent/`, nazw modeli i parametrów w `config.py`.

- Wynik porównujemy z zapisaną linią bazową `evals/baseline.json`, a nie z ideałem.
- Progi zamiast twardego „zaliczone / niezaliczone”: PR nie przechodzi, gdy trafność którejkolwiek metryki spadnie o więcej niż 3 punkty procentowe albo średni koszt na dokument wzrośnie o ponad 15%.
- Gdy zmiana świadomie poprawia wyniki, aktualizujemy `baseline.json` w tym samym PR, a porównanie trafia do opisu PR.
- Uwaga na dopasowanie do zestawu wzorcowego: co jakiś czas dodajemy nowe przypadki, których prompt „nie widział”.

## Praca z AI

AI (Claude Code) to wykonawca, a Ty jesteś architektem i recenzentem. AI szybko pisze kod, ale to Ty decydujesz, co trafia do repozytorium, i musisz umieć to obronić. W trybie nauki rdzeń piszesz sam, zobacz `AGENTS.md`, sekcja „Learning mode”.

**`AGENTS.md` w katalogu głównym** to pamięć projektu dla agentów AI. `CLAUDE.md` jest do niego symlinkiem, więc Claude Code i inne narzędzia czytają ten sam plik (tak robi pydantic-ai). Pakiety z własnymi regułami (`llm/`, `extraction/`, `tests/`) mają krótkie lokalne `AGENTS.md`, wczytywane, gdy agent pracuje w tym katalogu. Zasady pisania:

- Krótko: do ok. 150 linii. Tylko rzeczy prawdziwe dla całego projektu.
- Zawiera: komendy (`make check`, `make test`), mapę katalogów z regułą „gdzie trafia nowy kod”, reguły warstw, konwencje, których linter nie sprawdzi, oraz pułapki (np. prefiksy `query:` i `passage:` w embeddingach).
- Nie wkleja dokumentów, tylko na nie wskazuje: „szczegóły: `docs/spec.md`, decyzje: `docs/adr/`”.
- Nie powtarza tego, co egzekwuje `ruff` albo `mypy`.
- Jest wersjonowany i aktualizowany w PR, który zmienia zasady.

**Cykl pracy z AI na jednym zadaniu:**

1. **Kontekst.** Nowa sesja na nowe zadanie (`/clear`). AI czyta `CLAUDE.md`, `docs/progress.md` i wskazane fragmenty specyfikacji.
2. **Plan.** AI przedstawia plan: pliki do zmiany, testy do napisania, ryzyka. Zatwierdzasz go lub poprawiasz, zanim powstanie kod.
3. **Testy, potem implementacja.** Dla logiki: najpierw testy, potem kod, aż testy przejdą.
4. **Weryfikacja przez AI.** AI samo uruchamia `make check` i poprawia błędy.
5. **Twój przegląd.** Czytasz cały diff. Każdą linię, której nie rozumiesz, wyjaśniasz albo przepisujesz.
6. **Domknięcie.** AI aktualizuje `docs/progress.md`, `CHANGELOG.md` i, jeśli trzeba, tworzy ADR. Ty robisz commit i PR.

**Szablon polecenia dla zadania:**

```text
Zadanie: <jedno zdanie>.
Kontekst: specyfikacja, sekcja <X>; kryteria akceptacji dnia <N>.
Zakres: tylko <pakiety>. Nie zmieniaj <...>.
Najpierw przedstaw plan i poczekaj na akceptację.
Gotowe, gdy: make check przechodzi, kryteria <lista> spełnione, progress.md zaktualizowany.
```

**Druga para oczu.** Przed merge większego PR uruchamiamy osobną sesję, która nie widziała pisania kodu, z poleceniem: „Zrób review tego diffu względem `CLAUDE.md` i `docs/conventions.md`; wypisz naruszenia warstw, brakujące testy, ryzyka bezpieczeństwa”. Model nie ocenia wtedy własnej pracy.

**Ochrona:** w `.claude/settings.json` lista dozwolonych komend (`uv`, `make`, `pytest`, `git status/diff`), zakaz czytania `.env`. Hook po edycji pliku uruchamia `ruff format` i `ruff check --fix`, więc formatowanie nigdy nie zależy od pamięci modelu.

## Zapisywanie decyzji i zasad

Wiedza o projekcie żyje w czterech miejscach, każde z innym przeznaczeniem. Nic ważnego nie zostaje tylko w czacie z AI.

| Gdzie | Co zawiera | Jak się zmienia |
| --- | --- | --- |
| `docs/adr/NNNN-tytul.md` | Pojedyncze decyzje z uzasadnieniem i odrzuconymi opcjami | Zaakceptowanego ADR nie edytujemy; nowa decyzja tworzy nowy ADR, który zastępuje stary |
| `CLAUDE.md` + `docs/conventions.md` | Aktualne zasady (wynik decyzji) | Edytowane w PR razem ze zmianą, która je zmienia |
| `CHANGELOG.md` | Co się zmieniło w kolejnych wersjach | Sekcja `Unreleased` w każdym PR |
| `docs/progress.md` | Stan planu: który dzień, co zrobione, co otwarte, znane problemy | Aktualizowany na końcu każdej sesji; od niego zaczyna się następna |

**Kiedy piszemy ADR:** wybór biblioteki lub modelu, zmiana schematu danych lub kontraktu API, granice między modułami, strategia promptów, zmiana progów po evals. Zasada praktyczna: jeśli za miesiąc ktoś zapyta „dlaczego tak?”, potrzebny jest ADR.

**Szablon** (skrócony [MADR 4.0](https://adr.github.io/madr/)), plik `docs/adr/template.md`:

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

**Pierwsze ADR-y** (spisujemy je w dniu 1 na podstawie specyfikacji):

| Nr | Decyzja |
| --- | --- |
| 0000 | Używamy ADR w formacie MADR |
| 0001 | Układ `src/` i `uv` jako menedżer projektu |
| 0002 | Postgres + pgvector zamiast osobnej bazy wektorowej |
| 0003 | Wspólna warstwa `services/` dla CLI, API, agenta i MCP; warstwy pilnowane przez import-linter |
| 0004 | Model nigdy nie generuje SQL; tylko narzędzia z parametrami |
| 0005 | Wyszukiwanie hybrydowe z RRF |
| 0006 | Embeddingi lokalne (`multilingual-e5-base`) |
| 0007 | LangGraph dla ingestu; agent w dwóch wersjach (SDK i LangChain) |
| 0008 | Prompty w plikach i wersjonowane z evals |

## Automatyzacja jakości

Trzy poziomy kontroli: przy commicie (sekundy), przed pushem (minuty, lokalnie) i w CI (ostateczna bramka). Każdy kolejny sprawdza więcej.

**Komendy deweloperskie (`Makefile`)** — jedyny sposób uruchamiania rzeczy, ten sam dla Ciebie, AI i CI:

| Komenda | Co robi |
| --- | --- |
| `make setup` | `uv sync`, instalacja hooków `pre-commit`, kopia `.env.example` |
| `make up` / `make down` | Start i stop Postgresa w Dockerze |
| `make migrate` | `alembic upgrade head` |
| `make fmt` | `ruff format` + `ruff check --fix` |
| `make lint` | `ruff check`, `mypy src`, `lint-imports` (reguły warstw) |
| `make test-unit` | Testy jednostkowe |
| `make test` | Testy jednostkowe i integracyjne z pokryciem |
| `make check` | `lint` + `test`: obowiązkowe przed każdym pushem |
| `make smoke` | Pełny `docker compose` i testy smoke |
| `make evals` | Evals z porównaniem do `baseline.json` |

**Hooki `pre-commit`** (`.pre-commit-config.yaml`):

- `no-commit-to-branch`: blokuje commit bezpośrednio na `main` (pydantic-ai)
- ruff (lint z poprawkami, `--exit-non-zero-on-fix`) i ruff-format (cookiecutter-uv)
- `lint-imports` jako hook lokalny: reguły warstw sprawdzane przy każdym commicie, jak `import-boundaries` w Onyx
- kontrola formatu wiadomości commita (Conventional Commits), np. conventional-pre-commit
- `codespell` (literówki w kodzie i dokumentacji) i `zizmor` (bezpieczeństwo workflowów GitHub Actions), oba z pydantic-ai
- detect-private-key, check-added-large-files (blokada PDF-ów > 1 MB poza `evals/golden/`), check-merge-conflict, check-toml, check-yaml, end-of-file-fixer, trailing-whitespace
- mypy nie jest w hooku (za wolny); działa w `make check` i w CI

**CI (GitHub Actions):**

| Job | Kiedy | Kroki |
| --- | --- | --- |
| `quality` | Każdy push i PR | `uv sync --locked`, `ruff`, `mypy`, `lint-imports` |
| `tests` | Każdy push i PR | Postgres z pgvector jako service, migracje, `pytest -m "unit or integration"` z progiem pokrycia |
| `smoke` | PR do `main` | `docker compose up`, testy smoke |
| `evals` | PR zmieniający `prompts/`, `extraction/`, `retrieval/`, `agent/` lub `config.py` i oznaczony etykietą `run-evals` | Evals z kluczem API z sekretów repozytorium, raport jako komentarz w PR, porównanie z baseline |

Workflowy wzorujemy na szablonie FastAPI i cookiecutter-uv: każdy job ma `timeout-minutes`, `actions/checkout` działa z `persist-credentials: false`, akcje są przypięte do pełnego SHA (zizmor tego pilnuje), a instalacja uv i Pythona siedzi w jednej wspólnej akcji `.github/actions/setup-env`. Cache uv skraca CI do 1–2 minut. Dependabot raz w tygodniu proponuje aktualizacje zależności i akcji; każda przechodzi pełne CI. Etykieta `run-evals` istnieje po to, żeby nie płacić za evals przy każdym pushu w trakcie pracy nad PR.

## Definition of Done

Zadanie (PR) jest skończone, gdy spełnia wszystkie punkty. Dzień planu jest skończony, gdy dodatkowo spełnia swoje kryteria akceptacji ze specyfikacji i ma tag wersji.

- [ ] `make check` przechodzi lokalnie, CI jest zielone
- [ ] Nowa logika ma testy; naprawiony błąd ma test regresji, który bez poprawki nie przechodzi
- [ ] Zmiana zachowania modelu ma wynik evals porównany z baseline w opisie PR
- [ ] Brak nowych naruszeń warstw (`lint-imports`)
- [ ] Publiczne funkcje mają typy i docstringi
- [ ] Decyzja architektoniczna ma ADR
- [ ] `CHANGELOG.md` (sekcja `Unreleased`) i `docs/progress.md` zaktualizowane
- [ ] `CLAUDE.md` i `docs/conventions.md` odzwierciedlają zmienione zasady
- [ ] Brak sekretów, danych osobowych i prawdziwych dokumentów w diffie
- [ ] Umiesz wyjaśnić każdą linię tego PR

## Źródła

- [Anthropic: Claude Code — best practices for agentic coding](https://www.anthropic.com/engineering/claude-code-best-practices)
- [Claude Code docs: Best practices](https://code.claude.com/docs/en/best-practices.md)
- [Using CLAUDE.md files](https://www.claude.com/blog/using-claude-md-files)
- [PyPA: src layout vs flat layout](https://packaging.python.org/discussions/src-layout-vs-flat-layout/)
- [pydevtools: src layout vs flat layout (domyślny układ w uv)](https://pydevtools.com/handbook/explanation/src-layout-vs-flat-layout/)
- [Import Linter: kontrakt Layers](https://import-linter.readthedocs.io/en/stable/contract_types/layers/)
- [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)
- [Keep a Changelog](https://keepachangelog.com/)
- [MADR — Markdown Architectural Decision Records](https://adr.github.io/madr/)
- [Confident AI: LLM regression testing w CI/CD](https://www.confident-ai.com/knowledge-base/guides/llm-regression-testing)
- [DZone: Evals in CI](https://dzone.com/articles/ai-agent-evals-ci)

**Repozytoria wzorcowe** (przejrzane w grudniu 2026):

- [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai): `AGENTS.md`, `.pre-commit-config.yaml`, `.claude/settings.json`, `Makefile`, `tests/cassettes/`
- [onyx-dot-app/onyx](https://github.com/onyx-dot-app/onyx): `AGENTS.md`, `backend/AGENTS.md` (Key Rules, Import Boundaries, Testing Strategy, Error Handling)
- [SciPhi-AI/R2R](https://github.com/SciPhi-AI/R2R): `py/core/providers/database/chunks.py`, `py/core/main/assembly/factory.py`
- [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template): `backend/pyproject.toml`, `.github/workflows/test-backend.yml`, `backend/app/core/config.py`
- [cosmicpython/code](https://github.com/cosmicpython/code): `src/allocation/`, `tests/unit/test_handlers.py`
- [fpgmaas/cookiecutter-uv](https://github.com/fpgmaas/cookiecutter-uv): szablon `Makefile`, `pyproject.toml`, `.pre-commit-config.yaml`
- [zhanymkanov/fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices): `README.md`

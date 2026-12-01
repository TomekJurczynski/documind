# Stan projektu

## Dzień 1 (fundamenty): w trakcie

Zakres i kryteria akceptacji: `docs/spec.md`, sekcje „Plan 8 dni” i „Kryteria akceptacji”.

| #   | Gałąź                   | Zakres                                                                                | Kryterium akceptacji                       | Stan            |
| --- | ----------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------ | --------------- |
| 1   | `feat/db-models`        | Modele, pierwsza migracja, testy na Postgresie                                        | rozszerzenie `vector`, 5 tabel             | scalone (PR #4) |
| 2a  | `feat/sample-invoices`  | Model dokumentu, firmy i NIP-y, 18 faktur, `expected.jsonl`                           | 3 faktury po terminie                      | scalone (PR #5) |
| 2b  | `feat/sample-contracts` | Poprawka faktury korygującej, 12 umów, 2 aneksy                                       | 2 umowy do wypowiedzenia w 60 dni          | scalone (PR #6) |
| 2c  | `feat/sample-questions` | 4 oferty, 2 inne, 2 skany, 2 pliki z pytaniami                                        | 40 dokumentów, 3 pliki JSONL               | do przeglądu    |
| 3   | `feat/sample-pdf`       | Renderowanie PDF-ów i skanów                                                          | 40 PDF-ów w `evals/golden/docs`            | do zrobienia    |
| 4   | `feat/pdf-text`         | Tekst stron i wykrywanie skanów w `extraction/pdf.py` (piszę ja)                      | 2 skany rozpoznane                         | do zrobienia    |
| 5   | `feat/cli-ingest`       | Serwis ingestu (piszę ja); repozytorium, komenda `documind ingest`, migracja (Claude) | 40 rekordów, ponowne uruchomienie dodaje 0 | do zrobienia    |

Dzień ma 7 zadań, więcej niż 3–6 z `docs/conventions.md`. Powód: rozmiar PR (generator danych
podzielony na trzy części: 2a, 2b, 2c). PR 2c ma ok. 740 linii zamiast zakładanych ok. 500
(w tym ok. 285 to testy); bez dalszego dzielenia.

Po zadaniu 5: sprawdzić kryteria dnia, przenieść `Unreleased` do `0.1.0`, tag `v0.1.0`.

### Czego się nauczyłem

- 1 `feat/db-models`. Czego się nauczyłem:
- 2a `feat/sample-invoices`. Czego się nauczyłem:
- 2b `feat/sample-contracts`. Czego się nauczyłem: jawne errory w niezaimplementowanych testach przy raise NotImplementedError oraz to że pass cicho będzie przepuszczać None i kod błedu może nie byc jasny
- 2c `feat/sample-questions`. Czego się nauczyłem: różnice w walidatorach, dla walidacji pojedynczego pola korzystam z field_validator bo mam jedno pole i nie musze przejmować się kolejnością jak jest ich więcej. Dla większej ilości pól skorzystam z model_validator(mode="after") żebym mógł skorzystac z wielu pól na raz poprzes self, nie jest istotna kolejność pól
- 3 `feat/sample-pdf`. Czego się nauczyłem:
- 4 `feat/pdf-text`. Czego się nauczyłem:
- 5 `feat/cli-ingest`. Czego się nauczyłem:

### Do zrobienia w zadaniu 5 (`feat/cli-ingest`)

- [ ] `documents.created_at` i `llm_calls.created_at`: dodać `server_default=func.now()` obok
      `default=utc_now`, żeby wiersze wstawiane zwykłym SQL-em (testy, skrypty) też dostawały datę.
      Wymaga nowej migracji Alembic (`alter column ... server_default`), pierwszej nie edytujemy.
      Test: `INSERT` przez `text()` bez `created_at` → wartość nie jest `NULL`.

### Do zrobienia w dniu 2

- [ ] Pole `paid: bool` w `InvoiceData` i ADR na ten temat. Specyfikacja nie ma tego pola, a bez niego
      każda faktura po dacie płatności byłaby „po terminie”. W treści faktury: „Zapłacono: X zł” i
      „Pozostało do zapłaty: Y zł” (zagraniczne: „Amount paid”, „Amount due”); `paid` oznacza Y = 0.
- [ ] W tym samym ADR reguła dla korekt: korekta zmniejszająca ma „Kwota do zwrotu: X zł” i
      „Pozostało do zapłaty: 0,00 zł”, więc `paid = true`, bo nabywca nie ma nic do zapłacenia.
      Nie oznacza to, że zwrot już wpłynął.

### Ustalenia o danych próbnych

- Wygenerowane pliki nie są commitowane (`.gitignore`), bo daty zależą od dnia uruchomienia.
  Zestaw dla evals zamrozić w dniu 7 przez `--today`.
- Powtarzalność: to samo `--seed` i `--today` (oraz ta sama wersja `faker` z `uv.lock`).
- Pytanie do agenta (2c): „Jaka jest suma brutto opłaconych faktur od Bitwise wystawionych w
  {rok}?”. Zastępuje przykład ze specyfikacji („Ile zapłaciliśmy…”), bo nie znamy dat płatności.
  Rok wyliczany z danych.
- Skany (2c): jedna opłacona faktura i jedna umowa bez auto-przedłużenia, od firm, o które nie
  pytamy, żeby nie zmieniać wyników „3 faktury po terminie” i „2 umowy”.
- Umowy: terminy liczone od ostatniego dnia wypowiedzenia; alert „2 umowy” (Bitwise, ACME)
  jest stabilny przez 20 dni od daty generowania.
- Aneksy to osobne wiersze w `contracts`; ich dane nie mogą wpadać w alert 60 dni.
- `expected.jsonl` ma w każdym wierszu pole `is_scan` (poza przykładem w specyfikacji). Skan ma te
  same dane co oryginał, więc testy liczące faktury i umowy pomijają wiersze z `is_scan`.
- Oferty są od 4 firm spoza listy kontrahentów, żeby nie konkurowały w wyszukiwaniu z umowami
  i fakturami, o które pytamy.
- Pytania RAG omijają skany i ich oryginały (dwie poprawne odpowiedzi). Stronę wylicza generator
  z treści; fragment musi występować na dokładnie jednej stronie.
- Pytania do agenta: każdy wiersz ma pole `today` (poza formatem ze specyfikacji), także gdy
  odpowiedź nie zależy od daty. Eval w dniu 7 przekazuje tę datę agentowi.
- Odpowiedzi agenta liczone są z dokumentów bez `expect_review`; skany wchodzą do danych jak
  każdy plik, ale są od firm, o które nie pytamy. Odpowiedź typu lista: tablica napisów,
  `"match": "list"`.

### Ustalenia do zadań 2–4

- PDF: `pypdfium2` (Apache/BSD) zamiast `pymupdf` (AGPL), także do renderowania stron. W zadaniu 4
  dodać ADR 0010 z porównaniem i poprawić `docs/spec.md` (wszystkie wzmianki o `pymupdf`).
- Zestaw wzorcowy: 40 plików, czyli 38 według tabeli w specyfikacji i 2 dodatkowe skany
  (obrazowe wersje istniejących dokumentów).
- Zależności generatora jako dev: `faker`, `reportlab`. Font DejaVu Sans w `scripts/fonts/`
  razem z plikiem licencji (`reportlab` nie obsłuży polskich znaków bez fontu TTF).
- Zapis strony wyrenderowanej przez `pypdfium2` jako obrazu wymaga Pillow.
- Zadanie 3 (`sample-pdf`): 1 strona generatora (element `SampleDocument.pages`) = 1 strona PDF.
  Bez przelewania tekstu na następną stronę: gdy tekst się nie mieści, renderowanie kończy się
  błędem. Inaczej `expected_page` w `questions_rag.jsonl` przestanie się zgadzać.
- Zadanie 3: dokumenty z `is_scan` renderować jako sam obraz strony, lekko obrócony.

## Zrobione: dzień 0 (szkielet), tag `v0.0.1`

Narzędzia, zasady, puste pakiety, kod szkieletu, Postgres w Dockerze i CI.

### Odchylenia od dokumentu startowego (usuniętego po dniu 0)

| Zmiana                                                                                    | Uzasadnienie                                                                                  |
| ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `containers = ["documind"]` w kontrakcie warstw (`pyproject.toml`, `docs/conventions.md`) | Bez tego `lint-imports` szuka modułów najwyższego poziomu i kończy się błędem „Missing layer” |
| `allow_indirect_imports = true` w obu kontraktach `forbidden`                             | Dozwolona ścieżka `services -> llm -> anthropic` łamałaby kontrakt w dniu 2                   |
| `$/.github/actions/setup-env` zamiast `./...` w `ci.yml`                                  | zizmor od 1.30 zgłasza `self-repository`; wymaga runnera 2.336.0 lub nowszego                 |
| `args` z listą typów w hooku `conventional-pre-commit`                                    | `docs/conventions.md` definiuje własny typ `prompt:`                                          |
| `version = "0.0.1"` w `pyproject.toml`                                                    | Zgodność z tagiem po dniu 0                                                                   |
| `authors` bez adresu e-mail                                                               | Repozytorium nie powinno publikować adresu                                                    |
| Akcje GitHub przypięte do SHA (tag w komentarzu)                                          | Wymóg zizmor i `docs/conventions.md`                                                          |
| Nowsze `rev` w `.pre-commit-config.yaml`                                                  | `pre-commit autoupdate`                                                                       |
| `CLAUDE.md` z linią `@AGENTS.md` zamiast symlinku                                         | Windows; `AGENTS.md`, `conventions.md` i ADR-y nadal wspominają symlink                       |
| `ignore-words-list` w `[tool.codespell]` (od dnia 1): `tabele`, `foto`                    | Polskie słowa (`CHANGELOG.md`, nazwa firmy w danych próbnych), nie literówki                  |

## Pomysły na później

- Hook `pygrep` w pre-commit blokujący `TODO(human)` (tylko pliki Pythona, bo ten napis jest
  też w `AGENTS.md`). Żeby CI też to łapało, trzeba dodać krok w `ci.yml`: job `quality` nie
  uruchamia pre-commit. Uwaga: hook zablokuje też lokalne commity robocze ze szkieletem funkcji.

## Znane problemy i uwagi

- `make check` wymaga działającego Postgresa (`make up`). Testy integracyjne same tworzą bazę
  `documind_test` i czyszczą jej schemat; bazy `documind` nie ruszają.
- Spec trzyma ceny modeli w `config.py`, a `llm/AGENTS.md` w `llm/pricing.py`. Rozstrzygnąć w dniu 2.

# 0009. Schemat bazy: pięć tabel, tekst stron w documents

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Specyfikacja wymaga w dniu 1 zapisu tekstu dokumentu, ale w modelu danych `documents` nie ma na niego kolumny, a `chunks` (z embeddingami) powstają dopiero w dniu 3. Dodatkowo `conventions.md` każe nazywać tabele w liczbie pojedynczej, a specyfikacja używa mnogiej.

## Rozważane opcje
1. Osobna, szósta tabela na strony dokumentu
2. Zapis `chunks` bez embeddingów już w dniu 1
3. Kolumna `documents.page_texts` (JSONB, lista tekstów stron)

## Decyzja
Opcja 3. Zostaje pięć tabel z modelu danych, a numery stron są zachowane do dzielenia tekstu i cytatów.

Pozostałe ustalenia:
- Nazwy tabel w liczbie mnogiej, jak w specyfikacji (ma pierwszeństwo przed `conventions.md`).
- Dodane kolumny: `documents.is_scan`, `documents.page_texts`, `documents.status_reason` (powód dla `documind review`), `llm_calls.created_at`.
- `doc_type` i `status` to `text` z ograniczeniem `CHECK`, nie typ `ENUM`: listę wartości łatwiej zmienić migracją. `doc_type` jest pusty do czasu klasyfikacji.
- Klucze główne to liczby całkowite (`IDENTITY`), wygodne w CLI i w `document://{id}`.
- `llm_calls.cost_usd` to `NUMERIC(12,6)`: jedno wywołanie kosztuje ułamki centa, więc `NUMERIC(14,2)` zapisałby zero. Kwoty z dokumentów to `NUMERIC(14,2)`.
- Usunięcie dokumentu usuwa jego dane i fragmenty; wiersze `llm_calls` zostają z pustym `document_id`, żeby suma kosztów się nie zmieniała.
- Wymiar embeddingu (768) jest częścią schematu. Zmiana `EMBEDDING_DIM` w konfiguracji wymaga migracji.

## Konsekwencje
- Plusy: prosty schemat, zapis i odczyt tekstu bez dodatkowych złączeń.
- Minusy i koszty: po tekście stron nie wyszukujemy (od tego są `chunks`); cały tekst dokumentu czyta się razem; listy dozwolonych wartości są w dwóch miejscach (enum w `schemas/domain.py` i migracja).

## Potwierdzenie
Testy integracyjne: migracja w górę i w dół, zgodność modeli z migracją, ograniczenia `CHECK`, kaskady, `Decimal`, generowana kolumna `tsv`.

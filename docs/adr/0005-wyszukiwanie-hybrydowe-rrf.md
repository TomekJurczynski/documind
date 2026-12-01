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

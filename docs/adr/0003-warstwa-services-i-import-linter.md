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

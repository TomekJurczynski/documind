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

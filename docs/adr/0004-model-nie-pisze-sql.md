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

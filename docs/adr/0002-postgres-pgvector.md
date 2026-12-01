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

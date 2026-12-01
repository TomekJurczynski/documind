# 0006. Embeddingi lokalne: intfloat/multilingual-e5-base

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Potrzebujemy embeddingów dla polskich dokumentów. Wysyłanie treści umów do kolejnego zewnętrznego API zwiększa koszt i ryzyko RODO.

## Rozważane opcje
1. Zewnętrzne API embeddingów
2. Lokalny model wielojęzyczny przez sentence-transformers

## Decyzja
Opcja 2: multilingual-e5-base (768 wymiarów, limit 512 tokenów, obowiązkowe prefiksy "query: " i "passage: "). Fragmenty po 400 tokenów z zakładką 60, bez przechodzenia przez granicę strony.

## Konsekwencje
- Plusy: zero kosztów, dane nie opuszczają serwera, dobra jakość dla polskiego.
- Minusy i koszty: model w pamięci (ok. 1 GB), wolniejsze indeksowanie na CPU. Embedder jest za protokołem, więc można go podmienić.

## Potwierdzenie
Test jednostkowy sprawdza prefiksy i wymiar 768; evals wyszukiwania.

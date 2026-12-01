# 0000. Zapisujemy decyzje architektoniczne jako ADR w formacie MADR

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Projekt powstaje szybko i z pomocą AI. Bez zapisu decyzji po tygodniu nie będzie wiadomo, dlaczego coś zrobiono tak, a nie inaczej, a AI zacznie „poprawiać” świadome wybory.

## Rozważane opcje
1. Decyzje tylko w opisach PR
2. Jeden plik DECISIONS.md
3. Osobny plik na decyzję w docs/adr/ (MADR)

## Decyzja
Opcja 3. Jeden plik na decyzję da się linkować, recenzować w PR i zastąpić nowym bez przepisywania historii.

## Konsekwencje
- Plusy: historia decyzji jest w repozytorium, AI czyta ją przed zmianami.
- Minusy i koszty: kilka minut na każdą decyzję.

## Potwierdzenie
Szablon PR ma punkt „ADR dodany lub niepotrzebny”. Zaakceptowanych ADR nie edytujemy; zmiana decyzji = nowy ADR ze statusem „supersedes”.

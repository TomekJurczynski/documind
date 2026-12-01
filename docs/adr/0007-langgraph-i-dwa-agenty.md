# 0007. LangGraph dla ingestu; agent w dwóch wersjach (SDK i LangChain)

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Ingest ma rozgałęzienia (skan albo tekst, lokalna albo LLM-owa klasyfikacja), pętlę poprawek i musi się wznawiać po awarii. Rynek pracy oczekuje znajomości LangGraph i LangChain, a ja chcę też rozumieć, co dzieje się pod spodem.

## Rozważane opcje
1. Własny kod asyncio dla ingestu, jeden agent na SDK
2. LangGraph dla ingestu, jeden agent na LangChain
3. LangGraph dla ingestu, dwa agenty: własna pętla na SDK i create_agent z LangChain, porównane w evals

## Decyzja
Opcja 3. Graf daje stan, krawędzie warunkowe i checkpointer w Postgresie. Dwa agenty z tymi samymi narzędziami pozwalają zmierzyć różnicę jakości i kosztu zamiast ją zakładać.

## Konsekwencje
- Plusy: wznawianie importu, porównanie w liczbach, oba frameworki w portfolio.
- Minusy i koszty: więcej zależności; narzędzia muszą być zdefiniowane raz i adaptowane do obu wersji.

## Potwierdzenie
Test przerwania i wznowienia importu; raport evals porównujący agentów.

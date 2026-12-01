# DocuMind — opis biznesowy

Nov 26, 2026 · @Tomasz

## Problem

W małej firmie najdroższe dokumenty to nie faktury, tylko umowy, których nikt nie pamięta. Nikt nie wie, kiedy mija termin wypowiedzenia, co grozi za opóźnienie ani ile realnie płacimy danemu dostawcy. Informacje leżą w PDF-ach rozrzuconych po mailach, dyskach i folderach, a odpowiedź na proste pytanie wymaga szukania ręcznie.

**Typowe sytuacje:**

- Umowa na oprogramowanie lub usługi automatycznie przedłuża się o rok, bo nikt nie zauważył terminu wypowiedzenia.
- Szef pyta „ile wydajemy na podwykonawców?”, a odpowiedź wymaga eksportu z księgowości i ręcznego liczenia.
- Przy sporze z klientem nikt nie pamięta, co umowa mówi o reklamacjach i karach. Trzeba czytać 30 stron.
- Nowa osoba w zespole nie wie, z kim firma ma podpisane umowy i na jakich warunkach.

**Jak to wygląda dziś:** foldery na dysku, arkusz z terminami prowadzony ręcznie (zwykle nieaktualny) i pamięć jednej osoby. Systemy księgowe dobrze obsługują faktury, ale nie odpowiadają na pytania o treść umów.

## Grupa docelowa i persony

Celem są firmy od 5 do 100 osób, które mają dziesiątki lub setki aktywnych umów, ale nie mają działu prawnego ani systemu do zarządzania umowami. Przykłady: software house, agencja marketingowa, biuro projektowe, firma usługowa z podwykonawcami.

| Persona | Rola | Czego potrzebuje | Jak używa DocuMind |
| --- | --- | --- | --- |
| Ania | Właścicielka agencji, 15 osób | Kontroli kosztów i terminów bez czytania dokumentów | Pyta Claude przez MCP: „co wygasa w tym kwartale i ile to kosztuje?” |
| Tomek | Office manager | Szybkiego znalezienia zapisu w umowie, porządku w dokumentach | Wrzuca PDF-y do folderu, przegląda kolejkę do weryfikacji |
| Biuro rachunkowe | Obsługuje 30–50 klientów | Przeglądu dokumentów klienta bez wymiany maili | Osobna instancja na klienta, wyszukiwanie po kontrahencie i dacie |
| Deweloper w firmie | Buduje wewnętrzne narzędzia | Danych z umów w innych systemach | Korzysta z REST API |

Pierwsze trzy persony to użytkownicy, którzy płacą. Ostatnia pokazuje, że system da się zintegrować.

## Konkretne przypadki użycia

Każdy przypadek ma przypisaną funkcję systemu. Dzięki temu wiadomo, że nic nie jest budowane „na zapas”.

| # | Pytanie lub zadanie użytkownika | Co robi system | Moduł |
| --- | --- | --- | --- |
| 1 | „Które umowy muszę wypowiedzieć w ciągu 60 dni, żeby się nie przedłużyły?” | Liczy termin: `end_date` minus okres wypowiedzenia, filtruje `auto_renewal` | Dane + agent |
| 2 | „Co umowa z ACME mówi o karach za opóźnienie?” | Wyszukuje w treści i odpowiada z cytatem: strona i fragment | RAG |
| 3 | „Ile zapłaciliśmy firmie X w tym roku i czy coś jest po terminie?” | Suma z tabeli `invoices` i lista nieopłaconych | Dane |
| 4 | „Porównaj warunki płatności w umowach z trzema największymi dostawcami” | Agent łączy zapytanie o dane (którzy najwięksi) z wyszukiwaniem w treści | Agent |
| 5 | Wrzucenie 200 zaległych PDF-ów | Klasyfikacja, ekstrakcja, kolejka do weryfikacji tam, gdzie dane się nie zgadzają | Ingest |
| 6 | Zagraniczna faktura w PDF (np. SaaS z USA) | Ekstrakcja kwoty, waluty i terminu, bo takie faktury nie przychodzą przez KSeF | Ingest |

Przypadki 1, 2 i 4 to główna wartość produktu. To one najlepiej sprawdzą się na demo.

## Propozycja wartości i mierzalne korzyści

**Jednym zdaniem:** DocuMind odpowiada na pytania o umowy i koszty firmy w kilka sekund, zawsze ze źródłem, i ostrzega przed terminami, zanim staną się kosztem.

| Korzyść | Jak ją zmierzyć w pilotażu |
| --- | --- |
| Brak przegapionych terminów wypowiedzenia | Liczba umów wykrytych z terminem w ciągu 90 dni oraz ich roczna wartość |
| Krótszy czas szukania informacji | Czas odpowiedzi na 10 typowych pytań: ręcznie i z DocuMind |
| Uporządkowane archiwum | Odsetek dokumentów przetworzonych automatycznie bez weryfikacji |
| Zaufanie do odpowiedzi | Każda odpowiedź ma cytat; trafność mierzona w evals |

Liczby do tej tabeli powinny pochodzić z pilotażu na prawdziwych (lub realistycznych) dokumentach, a nie z założeń. W README i na rozmowie wystarczy jedna dobra liczba, np. „w 120 umowach testowych system znalazł 14 z terminem wypowiedzenia w ciągu 90 dni”.

## Konkurencja i wyróżniki

DocuMind wypełnia lukę między programem księgowym (liczby, bez treści umów) a czatem z PDF-em (treść, bez pamięci i bez liczb).

| Alternatywa | Co robi dobrze | Czego brakuje małej firmie |
| --- | --- | --- |
| Arkusz z terminami + folder na dysku | Darmowe, znane | Prowadzone ręcznie, szybko się dezaktualizuje |
| Program księgowy lub do fakturowania z OCR | Faktury, KSeF, rozliczenia | Nie rozumie treści umów, nie odpowiada na pytania |
| Systemy CLM (zarządzanie umowami) dla korporacji | Pełny cykl życia umowy | Drogie, długie wdrożenie, za duże dla firmy z 15 osobami |
| Wrzucenie PDF-a do czatu z AI | Szybka odpowiedź o jednym dokumencie | Brak pamięci całego archiwum, brak alertów, brak sum i filtrów |

**Wyróżniki DocuMind:**

- Liczby i treść w jednym miejscu: agent sam decyduje, czy pytać bazę, czy szukać w tekstach
- Każda odpowiedź ma źródło (dokument i strona)
- Działa tam, gdzie użytkownik już pracuje: w Claude przez MCP, bez nowej aplikacji do nauki
- Możliwość uruchomienia na własnym serwerze (Docker), co jest ważne przy poufnych umowach

## Wymagania biznesowe: RODO, bezpieczeństwo, polskie realia

**KSeF zmienia rolę faktur w produkcie.** Od 1 lutego 2026 wszyscy podatnicy muszą odbierać faktury w KSeF. Od 1 kwietnia 2026 obowiązek wystawiania obejmuje prawie wszystkie firmy, a od 1 stycznia 2027 także najmniejsze (sprzedaż na fakturach do 10 tys. zł miesięcznie) ([MF: etapy wdrożenia KSeF](https://ksef.podatki.gov.pl/etapy-wdrozenia-ksef)). Krajowe faktury B2B przychodzą więc jako ustrukturyzowany XML i nie trzeba ich odczytywać z PDF-ów. Wnioski dla produktu:

- Główną wartością są **umowy, oferty i aneksy**, czyli treść, której KSeF nie obejmuje.
- Ekstrakcja faktur z PDF ma sens dla faktur zagranicznych, paragonów i dokumentów archiwalnych sprzed KSeF.
- Import XML z KSeF to naturalne pierwsze rozszerzenie: dane bez LLM, za darmo i bez błędów odczytu.

**RODO i poufność:**

- Umowy zawierają dane osobowe (imiona, nazwiska, adresy, PESEL w umowach z osobami fizycznymi). Firma jest administratorem danych, a dostawca modelu przetwarza je w jej imieniu, więc potrzebna jest umowa powierzenia (DPA) z dostawcą API.
- Embeddingi liczone lokalnie: treść nie trafia do kolejnej firmy.
- Możliwość usunięcia dokumentu wraz ze wszystkimi fragmentami i danymi (prawo do usunięcia).

**Bezpieczeństwo:**

- Agent i MCP mają dostęp tylko do odczytu; model nie pisze SQL.
- Treść dokumentów traktowana jako dane, nie polecenia (ochrona przed prompt injection w PDF-ach od kontrahentów).
- Klucze API w zmiennych środowiskowych, limit rozmiaru plików, logi bez treści dokumentów.

**Polskie realia w danych:** walidacja NIP (suma kontrolna), kwoty netto, VAT i brutto, waluty i kursy, polskie formaty dat, dokumenty w języku polskim (dlatego wielojęzyczny model embeddingów).

## Model biznesowy i dalszy rozwój

Na etapie portfolio wystarczy pokazać, że produkt ma sens ekonomiczny. Koszt przetworzenia dokumentu mierzymy w `llm_calls`, a cenę ustalamy z dużym zapasem ponad ten koszt.

**Możliwe modele:**

- **Instancja na własnym serwerze** (Docker) z opłatą za wdrożenie i wsparcie. Pasuje do firm wrażliwych na poufność i do biur rachunkowych.
- **Abonament SaaS** zależny od liczby dokumentów miesięcznie. Wymaga wielu użytkowników i uprawnień, czyli pracy po MVP.
- **Usługa wdrożeniowa**: DocuMind jako baza do automatyzacji robionych na zamówienie. Najbardziej realne dla freelancera AI i dobra historia na rozmowę.

**Kolejność rozwoju po MVP:**

1. Alerty: codzienny mail lub wiadomość na Slacku o zbliżających się terminach (zaplanowane zadanie)
2. Import faktur XML z KSeF
3. Automatyczny import z poczty (załączniki PDF) i z Google Drive
4. Prosty interfejs webowy z kolejką weryfikacji
5. Wielu użytkowników, role, logowanie (warunek SaaS)

## Ryzyka i ograniczenia

| Ryzyko | Skutek | Jak ograniczamy |
| --- | --- | --- |
| Błędnie odczytana data lub kwota | Fałszywy alarm albo przegapiony termin | Walidacja, `needs_review`, cytat ze źródłem przy każdej wartości, evals |
| Halucynacja w odpowiedzi | Użytkownik działa na podstawie nieprawdy | Odpowiedź tylko z odnalezionych fragmentów, „nie znalazłem” zamiast zgadywania |
| Złożone zapisy prawne (aneksy zmieniające umowę) | Odpowiedź nieuwzględniająca aneksu | MVP: wyraźne ostrzeżenie; później powiązanie aneksów z umową |
| Poufność dokumentów | Brak zgody firmy na wysyłanie umów do API | Instancja lokalna, DPA z dostawcą modelu, lokalne embeddingi |
| Koszt przy dużym archiwum | Drogi pierwszy import | Klasyfikacja tańszym modelem, deduplikacja, raport kosztów przed importem |

**Ważne zastrzeżenie:** DocuMind pomaga znaleźć i zrozumieć zapisy, ale nie zastępuje porady prawnej. Ten komunikat powinien być w README i w odpowiedziach dotyczących interpretacji umów.

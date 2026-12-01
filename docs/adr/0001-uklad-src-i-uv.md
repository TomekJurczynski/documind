# 0001. Układ src/ i uv jako menedżer projektu

- Status: accepted
- Data: 2026-12-01

## Kontekst i problem
Potrzebujemy powtarzalnego środowiska dla mnie, AI i CI oraz układu, w którym testy działają na zainstalowanym pakiecie.

## Rozważane opcje
1. pip + requirements.txt, układ płaski
2. Poetry, układ src/
3. uv + pyproject.toml + uv.lock, układ src/

## Decyzja
Opcja 3. uv jest najszybszy, ma lockfile i zarządza wersją Pythona; układ src/ zapobiega przypadkowym importom z katalogu roboczego. Tak samo robią szablon FastAPI i cookiecutter-uv.

## Konsekwencje
- Plusy: jedno polecenie (uv sync) odtwarza środowisko; CI sprawdza uv lock --locked.
- Minusy i koszty: zależności dodajemy tylko przez uv add.

## Potwierdzenie
make check sprawdza zgodność uv.lock z pyproject.toml.

# Stan projektu

## Zrobione: dzień 0 (szkielet)

Narzędzia, zasady, puste pakiety, kod szkieletu, Postgres w Dockerze i CI.
Zostało po stronie GitHuba: PR z `chore/bootstrap`, zielone CI, squash merge, tag `v0.0.1`,
ochrona gałęzi `main`.

## Następny: dzień 1 (fundamenty)

Zakres i kryteria akceptacji: `docs/spec.md`, sekcje „Plan 8 dni” i „Kryteria akceptacji”.

## Odchylenia od `docs/bootstrap.md`

| Zmiana | Uzasadnienie |
| --- | --- |
| `containers = ["documind"]` w kontrakcie warstw (`pyproject.toml`, `docs/conventions.md`) | Bez tego `lint-imports` szuka modułów najwyższego poziomu i kończy się błędem „Missing layer” |
| `allow_indirect_imports = true` w obu kontraktach `forbidden` | Dozwolona ścieżka `services -> llm -> anthropic` łamałaby kontrakt w dniu 2 |
| `$/.github/actions/setup-env` zamiast `./...` w `ci.yml` | zizmor od 1.30 zgłasza `self-repository`; wymaga runnera 2.336.0 lub nowszego |
| `args` z listą typów w hooku `conventional-pre-commit` | `docs/conventions.md` definiuje własny typ `prompt:` |
| `version = "0.0.1"` w `pyproject.toml` | Zgodność z tagiem po dniu 0 |
| `authors` bez adresu e-mail | Repozytorium nie powinno publikować adresu |
| Akcje GitHub przypięte do SHA (tag w komentarzu) | Wymóg zizmor i `docs/conventions.md` |
| Nowsze `rev` w `.pre-commit-config.yaml` | `pre-commit autoupdate`, zgodnie z planem |
| `CLAUDE.md` z linią `@AGENTS.md` zamiast symlinku | Windows; `AGENTS.md`, `conventions.md` i ADR-y nadal wspominają symlink |

## Znane problemy i uwagi

- `docs/bootstrap.md` można usunąć po scaleniu dnia 0.
- Spec trzyma ceny modeli w `config.py`, a `llm/AGENTS.md` w `llm/pricing.py`. Rozstrzygnąć w dniu 2.

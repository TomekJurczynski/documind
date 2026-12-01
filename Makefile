.DEFAULT_GOAL := help
.PHONY: help setup up down migrate fmt lint test-unit test check smoke evals

help: ## Lista komend
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: ## Zależności, hooki pre-commit, .env z przykładu
	uv sync
	uv run pre-commit install --install-hooks
	test -f .env || cp .env.example .env

up: ## Start Postgresa (pgvector)
	docker compose up -d db --wait

down: ## Stop kontenerów
	docker compose down

migrate: ## Migracje bazy
	uv run alembic upgrade head

fmt: ## Formatowanie i automatyczne poprawki
	uv run ruff format .
	uv run ruff check --fix .

lint: ## Lock, pre-commit, typy, warstwy
	uv lock --locked
	uv run pre-commit run --all-files
	uv run mypy
	uv run lint-imports

test-unit: ## Testy jednostkowe
	uv run pytest -m unit

test: ## Testy jednostkowe i integracyjne z pokryciem
	uv run pytest -m "unit or integration" --cov --cov-report=term-missing

check: lint test ## Obowiązkowe przed każdym pushem

smoke: ## Testy smoke na pełnym docker compose (od dnia 8)
	docker compose up -d --build --wait
	uv run pytest -m smoke

evals: ## Evals z porównaniem do baseline (od dnia 7, kosztuje)
	uv run python -m evals.run --compare evals/baseline.json

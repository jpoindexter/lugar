.PHONY: help install dev-install test lint format type-check clean docker-up docker-down docker-rebuild migrate db-shell run-api run-bot run-scraper

# Variables
PYTHON := python3.11
VENV := venv
BIN := $(VENV)/bin
DOCKER_COMPOSE := docker-compose

# Default target
help:
	@echo "Lugar - Development Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install          Install production dependencies"
	@echo "  make dev-install      Install dev dependencies + setup pre-commit"
	@echo ""
	@echo "Development:"
	@echo "  make run-api          Run FastAPI server"
	@echo "  make run-bot          Run Telegram bot"
	@echo "  make run-scraper      Run scraper worker"
	@echo ""
	@echo "Testing:"
	@echo "  make test             Run all tests"
	@echo "  make test-cov         Run tests with coverage report"
	@echo "  make test-watch       Run tests in watch mode"
	@echo ""
	@echo "Code Quality (Modern Stack - Ruff):"
	@echo "  make lint             Run Ruff linter"
	@echo "  make format           Format code with Ruff"
	@echo "  make type-check       Run mypy type checking"
	@echo "  make dead-code        Find unused code with Vulture"
	@echo "  make docstring-coverage Check docstring coverage"
	@echo "  make security         Run security checks (Ruff)"
	@echo "  make quality          Run ALL quality checks"
	@echo "  make pre-commit       Run pre-commit hooks"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up        Start all services"
	@echo "  make docker-down      Stop all services"
	@echo "  make docker-rebuild   Rebuild and restart services"
	@echo "  make docker-logs      View container logs"
	@echo "  make docker-clean     Remove containers and volumes"
	@echo ""
	@echo "Database:"
	@echo "  make migrate          Run database migrations"
	@echo "  make migrate-create   Create new migration (msg='description')"
	@echo "  make migrate-down     Rollback last migration"
	@echo "  make db-shell         Open PostgreSQL shell"
	@echo "  make db-reset         Reset database (DANGEROUS)"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean            Remove build artifacts and caches"
	@echo "  make clean-all        Clean everything including venv"

# ============================================================================
# Setup
# ============================================================================

install:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -r requirements.txt

dev-install: install
	$(BIN)/pip install -e '.[dev]'
	$(BIN)/pre-commit install
	$(BIN)/playwright install chromium
	@echo "✓ Development environment ready"

# ============================================================================
# Testing
# ============================================================================

test:
	$(BIN)/pytest tests/ -v

test-cov:
	$(BIN)/pytest tests/ -v --cov=src --cov-report=html --cov-report=term
	@echo "Coverage report: htmlcov/index.html"

test-watch:
	$(BIN)/pytest-watch tests/ -- -v

test-unit:
	$(BIN)/pytest tests/ -v -m "unit"

test-integration:
	$(BIN)/pytest tests/ -v -m "integration"

test-scraper:
	$(BIN)/pytest tests/ -v -m "scraper"

# ============================================================================
# Code Quality
# ============================================================================

# Modern stack with Ruff (recommended)
format:
	$(BIN)/ruff check src/ tests/ scripts/ --fix
	$(BIN)/ruff format src/ tests/ scripts/

lint:
	$(BIN)/ruff check src/ tests/ scripts/

# Legacy tools (kept for compatibility)
format-legacy:
	$(BIN)/black src/ tests/ --line-length=100
	$(BIN)/isort src/ tests/ --profile black --line-length=100

lint-legacy:
	$(BIN)/flake8 src/ tests/
	$(BIN)/black src/ tests/ --check --line-length=100
	$(BIN)/isort src/ tests/ --check --profile black --line-length=100

# Additional code quality checks
type-check:
	$(BIN)/mypy src/ --python-version=3.11

dead-code:
	$(BIN)/vulture src/

docstring-coverage:
	$(BIN)/interrogate src/

security:
	$(BIN)/ruff check src/ --select=S

# Run all quality checks
quality: lint type-check dead-code docstring-coverage
	@echo "✓ All quality checks passed"

pre-commit:
	$(BIN)/pre-commit run --all-files

# ============================================================================
# Docker
# ============================================================================

docker-up:
	$(DOCKER_COMPOSE) up -d
	@echo "✓ Services started. API: http://localhost:8000"

docker-down:
	$(DOCKER_COMPOSE) down

docker-rebuild:
	$(DOCKER_COMPOSE) up -d --build

docker-logs:
	$(DOCKER_COMPOSE) logs -f

docker-clean:
	$(DOCKER_COMPOSE) down -v
	@echo "✓ Containers and volumes removed"

docker-ps:
	$(DOCKER_COMPOSE) ps

# ============================================================================
# Database
# ============================================================================

migrate:
	$(BIN)/alembic upgrade head

migrate-create:
	@if [ -z "$(msg)" ]; then \
		echo "Error: msg parameter required. Usage: make migrate-create msg='your migration message'"; \
		exit 1; \
	fi
	$(BIN)/alembic revision --autogenerate -m "$(msg)"

migrate-down:
	$(BIN)/alembic downgrade -1

migrate-history:
	$(BIN)/alembic history

db-shell:
	psql postgresql://postgres:postgres@localhost:5432/lugar

db-reset:
	@echo "WARNING: This will DELETE all data. Press Ctrl+C to cancel."
	@sleep 3
	dropdb --if-exists lugar
	createdb lugar
	$(BIN)/alembic upgrade head
	@echo "✓ Database reset complete"

# ============================================================================
# Development Servers
# ============================================================================

run-api:
	$(BIN)/uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

run-bot:
	$(BIN)/python -m src.telegram.bot

run-scraper:
	$(BIN)/python -m src.scheduler

run-scrape-once:
	$(BIN)/python -c "from src.scrapers.manager import ScraperManager; import asyncio; asyncio.run(ScraperManager().run_all())"

# ============================================================================
# Utilities
# ============================================================================

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/ .coverage dist/ build/
	@echo "✓ Cleaned build artifacts and caches"

clean-all: clean
	rm -rf $(VENV)
	@echo "✓ Removed virtual environment"

update-deps:
	$(BIN)/pip list --outdated
	@echo ""
	@echo "To update all: make update-deps-force"

update-deps-force:
	$(BIN)/pip install --upgrade -r requirements.txt
	$(BIN)/pip freeze > requirements.txt

# ============================================================================
# CI Simulation
# ============================================================================

ci: format lint type-check test
	@echo "✓ All CI checks passed"

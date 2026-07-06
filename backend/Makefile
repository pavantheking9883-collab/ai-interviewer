.PHONY: help install dev test lint format type-check clean docker-build docker-up docker-down docker-logs

help:
	@echo "AI Interview Platform - Backend Development Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install       Install dependencies using uv"
	@echo "  make dev           Run development server with hot reload"
	@echo ""
	@echo "Quality:"
	@echo "  make test          Run all tests with coverage"
	@echo "  make lint          Run ruff linter"
	@echo "  make format        Format code with ruff"
	@echo "  make type-check    Run mypy type checker"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build  Build Docker image"
	@echo "  make docker-up     Start containers"
	@echo "  make docker-down   Stop containers"
	@echo "  make docker-logs   View container logs"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean         Remove cache and build artifacts"

install:
	pip install uv
	uv pip install -e ".[dev]"

dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v --cov=app --cov-report=html --cov-report=term

lint:
	ruff check app/ tests/

format:
	ruff format app/ tests/

type-check:
	mypy app/

docker-build:
	docker build -t ai-interview-backend:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete

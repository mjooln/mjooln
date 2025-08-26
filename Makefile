.PHONY: format typecheck lint test all

# Format code with Ruff (auto-fix style issues)
format:
	poetry run ruff format .
	poetry run ruff check . --fix

# Type-check with mypy
typecheck:
	poetry run mypy mjooln tests

# Quick lint check without fixing
lint:
	poetry run ruff check .
	poetry run ruff format --check .

# Run tests
test:
	poetry run pytest tests -q

# Run everything
all: format typecheck test
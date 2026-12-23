.PHONY: help sync test e2e lint format typecheck typecheck-and-commit clean ensure-clean-git lint-and-commit ci-lint format-and-commit ci-format lft repl mr

ensure-clean-git:
	@echo "Checking for clean git working tree..."
	@if ! git diff --quiet || ! git diff --cached --quiet; then \
		echo "Error: working tree not clean. Commit or stash changes before running 'make lft', or any of its subscripts: lint-and-commit, format-and-commit, typecheck-and-commit."; \
		exit 1; \
	fi

help:
	@echo "Usage: make <target>"
	@echo "Common targets:"
	@echo "  sync                - create/update .venv and install dev deps (uses uv)"
	@echo "  test                - run pytest (uses uv-runner)"
	@echo "  lint                - run ruff (with --fix) over src and tests"
	@echo "  lint-and-commit     - run lint, then commit fixes if any (requires clean git tree)"
	@echo "  ci-lint             - run ruff in CI style (no --fix)"
	@echo "  format              - format code (uses ruff/black via uv)"
	@echo "  format-and-commit   - format then commit fixes if any (requires clean git tree)"
	@echo "  ci-format           - check formatting (CI mode)"
	@echo "  typecheck           - run mypy"
	@echo "  e2e                 - run the end-to-end example (examples/end-to-end.sh)"
	@echo "  typecheck-and-commit - run typecheck, then commit if any changes (requires clean git tree)"
	@echo "  lft                 - run sync, lint-and-commit, format-and-commit, and typecheck-and-commit (dev convenience)"
	@echo "  repl                - start an ipython session with mjooln pre-imported"
	@echo "  mr                  - create a GitLab merge request from .mr-draft.md (run outside the devcontainer; ARGS=\"--dry-run\")"
	@echo "  clean               - remove python build/test artifacts and .venv (commented out)"
	@echo "  ensure-clean-git    - helper: fail if git working tree has uncommitted changes"
	@echo "Examples:"
	@echo "  make sync"
	@echo "  make test"
	@echo "  make lint-and-commit"

sync:
	@echo "Syncing dependencies with uv..."
	uv sync

e2e:
	uv run bash examples/end-to-end.sh

repl:
	uv run ipython -i scripts/_repl.py

mr:
	scripts/create_mr.sh $(ARGS)

test: sync
	@echo "Running tests..."
	uv run pytest

lint:
	@echo "Running ruff linter with fix..."
	uv run ruff check src tests --fix

lint-and-commit: ensure-clean-git lint
	@echo "Committing ruff linter fixes if any..."
	@git diff --quiet || git commit -am "Apply Ruff linter fixes"

ci-lint:
	@echo "Running ruff linter (CI mode)"
	uv run ruff check src tests

format:
	@echo "Running ruff black formatting"
	uv run ruff format src tests

format-and-commit: ensure-clean-git format
	@echo "Committing ruff black formatting fixes if any..."
	@git diff --quiet || git commit -am "Apply Ruff black formatting fixes"

ci-format:
	@echo "Running ruff black formatting (CI mode)"
	uv run ruff format --check src tests

typecheck-and-commit: ensure-clean-git typecheck
	@echo "Committing mypy typecheck fixes if any..."
	@git diff --quiet || git commit -am "Apply mypy typecheck fixes"

typecheck:
	@echo "Running mypy..."
	uv run mypy src

lft: sync ensure-clean-git lint-and-commit format-and-commit typecheck-and-commit

clean-pytest:
	@echo "Clean pytest cache"
	rm -rf .pytest_cache

clean-ruff:
	@echo "Clean ruff cache"
	rm -rf .ruff_cache

clean-mypy:
	@echo "Clean mypy cache"
	rm -rf .mypy_cache

clean-artifacts:
	@echo "Cleaning artifacts (build dist .venv)..."
	rm -rf build dist .venv

clean: clean-ruff clean-mypy

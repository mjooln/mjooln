# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

This project uses `uv` as the package manager and `make` for automation.

```bash
make sync          # Create/update .venv and install dev dependencies
make test          # Run all tests with pytest
make lint          # Run ruff linter with auto-fix
make format        # Format code with ruff/black
make ci-lint       # Lint check only (no fixes, for CI)
make ci-format     # Format check only (no fixes, for CI)
```

Run a single test file:
```bash
uv run pytest tests/primitives/test_word.py
```

Run a single test:
```bash
uv run pytest tests/primitives/test_word.py::TestWord::test_something
```

## Architecture

**mjooln** is a Python file-handling toolbox. The public API is exported entirely from `src/mjooln/__init__.py`.

### Core patterns (`core/`)
- **Glass**: Idempotent constructor pattern — `MyClass(instance_of_MyClass)` returns the instance unchanged
- **Seed**: Protocol for regex-based string serialization/deserialization; classes implement `REGEX`, `from_seed()`, `find_seed()`, `find_seeds()`
- **Serializable**: Abstract base with `to_dict()` / `from_dict()` for JSON/YAML round-trips

### Primitives (`primitives/`)
Immutable types that inherit from `str` or `datetime`:
- **Word**: Lowercase letters and digits only (`a-z`, `0-9`)
- **Sentence**: Ordered collection of Words
- **Strand**: Higher-level text abstraction built on Words
- **Atom**: Class-based identifier with configurable separators
- **Identity**: UUID wrapper in mjooln format (underscores instead of hyphens)
- **Zulu**: UTC datetime with Seed format `20200512T000000u000000Z`

### Filesystem (`filesystem/`)
- **Path**: Extends `pathlib.Path` with cross-platform helpers and Zulu-based time accessors (`modified`, `created`, `accessed`)
- **File**: Read/write with optional compression (gzip) and encryption; JSON/YAML serialization
- **Folder**: Directory operations, glob patterns, temp folders via context manager
- **Archive**: Archive file handling
- **Serializer**: JSON/YAML utilities used by File

### Encryption (`encryption/`)
- **Crypt**: AES-128 via Fernet; `generate_key()` and `key_from_password()` (PBKDF2/SHA256)

### Environment (`environment/`)
Configuration priority: env vars → TOML config → defaults. Home folder defaults to `~/.mjooln` (override with `MJOOLN__HOME`).

### Exceptions (`exception/`)
All custom exceptions inherit from `MjoolnException`. Module-specific exceptions: `FileError`, `FolderError`, `PathError`, `CryptError`, `BadSeed`, `ZuluError`, `BadWord`, etc.

### Utils (`utils/`)
- **Tic**: Stopwatch/timing
- **Waiter**: Retry/wait utilities
- **Text**, **Math**: General helpers

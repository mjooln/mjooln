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

**mjooln** is a Python file-handling toolbox. The public API is exported entirely from
`src/mjooln/__init__.py`. Version is `0.11.0`; license is Apache-2.0.

### Core patterns (`core/`)
- **Glass**: Idempotent constructor — `MyClass(instance_of_MyClass)` returns the
  instance unchanged
- **Serializable**: Abstract base with `to_dict()` / `from_dict()` for JSON/YAML
  round-trips
- **Toml**: Simple TOML read/write wrapper (`Toml.read(path)`, `Toml.write(path, data)`)
- **Settings**: Home folder defaults to `~/.mjooln`; override with `MJOOLN__HOME` env var
- **Exceptions**: All custom exceptions inherit from `MjoolnException`. Module-specific
  exceptions: `FileError`, `FolderError`, `PathError`, `CryptError`, `ZuluError`,
  `WordError`, `StrandError`, `WayError`, `AtomError`, `TrunkError`, `IdentityError`

### Primitives (`primitives/`)
Immutable types that inherit from `str` or `datetime`:
- **Word**: Lowercase letters and digits only (`a-z`, `0-9`)
- **Strand**: Ordered sequence of Words joined by double-underscores
- **Way**: Hierarchical path-like identifier built on Words
- **Identity**: UUID wrapper in mjooln format (underscores instead of hyphens)
- **Zulu**: UTC datetime; serializes as `20200512T000000u000000Z`

### Atom (`atom/`)
- **Atom**: Composite identifier combining `Way`, `Zulu`, and `Identity`. Immutable
  string subclass. Constructor accepts a `Way`, a serialized atom string, or an existing
  `Atom` (glass pattern).
  - `Atom.matches(s)` — True if *s* is a valid serialized atom
  - `Atom.found_in(text)` — True if any atom appears in *text*
  - `Atom.find(text)` → `list[Atom]`
  - `Atom.find_one(text)` → `Atom`
  - `Atom.from_dict(di)` — deserialize from dict
- **Atoms**: Collection of `Atom` instances with `filter()`, `unique()`, `keys()`

### Filesystem (`filesystem/`)
- **Path**: Extends `pathlib.Path` with Zulu-based time accessors (`modified`,
  `created`, `accessed`)
- **File**: Read/write with optional gzip compression and optional encryption; JSON and
  optional YAML serialization (`pip install mjooln[yaml]`)
- **Folder**: Directory operations, glob patterns, temp folders via context manager
- **Serializer**: JSON/YAML utilities used by `File`

### Encryption (`encryption/`)
- **Crypt**: AES-128 via Fernet; requires `pip install mjooln[encryption]`
  - `Crypt.generate_key()`, `Crypt.key_from_password()` (PBKDF2/SHA256)
  - Methods raise `ImportError` with install hint if `cryptography` is not installed

### Trunk (`trunk/`)
Self-describing local storage with atom-based file organisation:
- `Trunk.create(strand, folder, extension, structure=None)` → `Trunk`
- `Trunk.get(strand)` → `Trunk | None`
- `Trunk.search(folder)` → `list[Trunk]`
- `Trunk.branch(atom)` → `Folder` (directory for that atom)
- `Trunk.twig(atom)` → `str` (relative path fragment)
- `Trunk.leaf(atom)` → `File` (may not exist yet)
- `Trunk.latest(way)` → `File | None` (most recent file for a way)
- `Trunk.add(file, way, delete_original)` → `File`

### Optional dependencies
| Extra | Package | Enables |
|---|---|---|
| `[cli]` | `click>=8.0` | `mj` / `mjooln` CLI entry points |
| `[encryption]` | `cryptography>=46.0.3` | `Crypt` class |
| `[yaml]` | `pyyaml>=6.0.3` | `File.read_yaml()` / `File.write_yaml()` |

### CLI (`cli.py`)
Entry points `mj` and `mjooln` (requires `pip install mjooln[cli]`):
- `mj --version`
- `mj atom new <way>` — print a new atom for *way*
- `mj trunk list` — list all trunks in the home folder
- `mj trunk search [PATH]` — find trunks under a directory
- `mj trunk create <strand> [--folder PATH] [--extension EXT]`

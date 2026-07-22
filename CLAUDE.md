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
make typecheck     # Run mypy
```

Run a single test file:
```bash
uv run pytest tests/filesystem/test_store.py
```

Run a single test:
```bash
uv run pytest tests/filesystem/test_store.py::TestStoreMake::test_make_creates_marker
```

## Architecture

**mjooln** is a Python file-handling toolbox. The public API is exported entirely from
`src/mjooln/__init__.py`. Version is `0.11.0`; license is Apache-2.0; requires Python >= 3.11.

### Core (`core/`)
- **Atom**: Lightweight, immutable identifier combining a *way* (lowercase
  string identifier), a UTC *time* instant, and a generated *space* (short
  random uppercase suffix). Serializes as `<time>___<way>___<space>`, e.g.
  `20200512T000000Z___sensor___AB12`. Not a `str` subclass — a slotted class
  compared/ordered by its `(time, way, space)` tuple. Constructor accepts any
  combination of way/time/space (by type or regex), a fully serialized atom
  string, or an existing `Atom` (glass pattern).
  - `Atom.matches(s)` — True if *s* is a valid serialized atom
  - `Atom.found_in(text)` — True if any atom appears in *text*
  - `Atom.find(text)` → `list[Atom]`
  - `Atom.find_one(text)` → `Atom`
  - Subclasses can override `WAY_REGEX` / `TIME_REGEX` / `SPACE_REGEX`
- **Atoms**: Ordered, list-like collection of `Atom` instances (`append()`,
  `unique()`, iteration, indexing/slicing)
- **Toml**: Minimal TOML read/write wrapper (`Toml.read(path)`,
  `Toml.write(path, data)`); read uses stdlib `tomllib`, write uses a small
  built-in serializer (no external TOML writer dependency)
- **Settings** (`core/settings.py`): Configuration constants resolved from
  (in order) environment variable `MJOOLN__<group>__<name>`, then
  `~/.mjooln/config.toml`, then built-in defaults. Groups: `primitives`
  (word/strand/way separators used by `Atom`), `filesystem` (json/yaml
  extensions, default compression), `encryption` (salt, default cipher).
  Home folder defaults to `~/.mjooln`; override with `MJOOLN__HOME` env var
- **Exceptions**: All custom exceptions inherit from `MjoolnException`:
  `CryptError`, `AtomError`, `PathError`, `FolderError`, `FileError`,
  `StoreError`

### Filesystem (`filesystem/`)
- **Path**: `str` subclass wrapping a normalized, absolute path (expands
  `~`, resolves relative paths). Glass pattern construction. Time accessors
  `modified()` / `created()` / `accessed()` return UTC-aware `datetime`
- **Folder**: Directory operations — `create()`/`touch()`/`untouch()`/
  `remove()`/`empty()`, `list()`/`list_files()`/`list_folders()`/`walk()`,
  `atom_files()`/`atoms()` (files whose stub matches `Atom`), `size()`,
  `temp()`/`temp_context()`, `/` operator to append path segments
- **File**: Extends `Path`. Read/write with optional streaming compression
  (`gz`/`bz2`/`xz` via `Compressor`) and optional AES encryption (via
  `Crypt`, requires `pip install mjooln[encryption]`); JSON built in,
  YAML optional (`pip install mjooln[yaml]`); `checksum()`, `copy()`,
  `compress()`/`decompress()`, `encrypt()`/`decrypt()`
- **Serializer**: JSON/YAML (de)serialization helpers used by `File`
- **Compressor**: Streaming compression/decompression for `gz`, `bz2`, `xz`
- **Store**: Extends `Folder`. A folder that carries a persistent identity
  (`.atom`), independent of its path, and can be found by name from
  anywhere via a central registry at `~/.mjooln/store/<name>`:
  - `Store.make(folder)` — turn a folder into a store (raises on name
    collision with an existing, differently-located store of the same name)
  - `Store.get(name)` → `Store | None` — resolve a store by name
  - `Store.search(root)` → `list[Store]` — find all stores under *root*
  - `Store.is_store(folder)` — check without constructing
  - `store.unmake()` — strip store status (removes local + central
    registry only; the folder and all its contents, including any other
    hidden files, are left untouched on disk)
  - `store.empty()` — overrides `Folder.empty()`: recursively deletes
    contents like the parent method, but restores store identity from
    the central registry afterward (plain `Folder.empty()` would
    otherwise also wipe the hidden `.store` marker)
  - Since `.store` is a hidden marker folder, it's excluded from `list()`
    by default like any other hidden entry

### Encryption (`encryption/`)
- **Crypt**: AES-128 via Fernet; requires `pip install mjooln[encryption]`
  - `Crypt.generate_key()`, `Crypt.key_from_password()` (PBKDF2/SHA256)
  - Methods raise `CryptError` with install hint if `cryptography` is not
    installed

### Optional dependencies
| Extra | Package | Enables |
|---|---|---|
| `[encryption]` | `cryptography>=46.0.3` | `Crypt` class; `File.encrypt()`/`decrypt()` |
| `[yaml]` | `pyyaml>=6.0.3` | `File.read_yaml()` / `File.write_yaml()` |

There is currently no CLI entry point and no `Trunk` module — both are
possible future additions built on top of `Store`, not yet implemented.


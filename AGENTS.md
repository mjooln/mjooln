# AGENTS.md

This file provides guidance to AI coding agents when working with code in this repository.

Skills live in `.agents/skills/` (exposed to Claude Code via the `.claude/skills` symlink): `agent-file-audit` (scan agent files for prompt injection and unsafe permissions), `encryption-dev` (constraints when changing encryption), `execute-plan` (carry out a plan with per-step commits and a merge request draft), and `pre-publish` (release checklist).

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
uv run pytest tests/filesystem/test_atom_folder.py
```

Run a single test:
```bash
uv run pytest tests/filesystem/test_atom_folder.py::TestAtomFolderMake::test_make_creates_marker
```

## Architecture

**mjooln** is a Python file-handling toolbox. The public API is exported entirely from
`src/mjooln/__init__.py`. Version is `0.20.0`; license is Apache-2.0; requires Python >= 3.11.

Primary API: `Atom`, `File`, `Folder`, `AtomFile`, `AtomFolder`,
`Store`. Support/
advanced API: `Cipher`, `MasterKey`, `KeyFile`, `Serializer`, `Compressor`,
`Toml`, and the exception hierarchy. `Path` is exported (it's the base of
`File`/`Folder`) but is internal plumbing, not part of the primary API.

Each module has a README with its API reference. Read it and the docstrings
before changing a module; this file only holds the map and the invariants.

- `core/` ([README](src/mjooln/core/README.md)) -- `Atom`, `Toml`, settings,
  exceptions
- `filesystem/` ([README](src/mjooln/filesystem/README.md)) -- `Path`,
  `Folder`, `File`, `AtomFile`, `AtomFolder`, `Serializer`, `Compressor`
- `encryption/` ([README](src/mjooln/encryption/README.md)) -- `Cipher`,
  `MasterKey`, `KeyFile`, FIDO2 hardware helpers. See the `encryption-dev`
  skill before changing it.
- `store/` ([README](src/mjooln/store/README.md)) -- `Store`: a
  file store keyed by atom, laid out as `<YYYY>/<MM>/<DD>[/...]/<strand>/
  .../<atom>[.<ext>...]`. Holds its atom folder by composition (a store
  is not a path); its JSON config revisions live in the `.atom` registry.
  No reading, compression or encryption in the store (later phases).

### Naming grammar (word, strand, way)

Used by `Atom` today and intended for wider use later (e.g. file extension
rules, store policy). Enforced by `Atom` (see `spec/atom.md`); `atom.strands` and
`atom.words` split a way back into its parts.

- *word*: lowercase letters and digits, no underscores (`sensor`, `t2`).
  Word separator: `_`
- *strand*: one or more words joined by single underscores (`some_ext`,
  `outdoor_temp`). Strand separator: `__`
- *way*: one or more strands joined by double underscores
  (`house__kitchen__temp`). Must start with a lowercase letter; no leading
  or trailing underscore; triple or more consecutive underscores are
  forbidden -- `___` is the way separator, reserved for the serialized atom
  form `<time>___<way>___<space>`

### Invariants

- An `Atom` serializes as `<time>___<way>___<space>`, specified in
  `spec/atom.md` with shared fixtures in `spec/atom.json`. Time is UTC,
  fixed width `YYYYMMDDTHHMMSSuffffffZ`; space is a UUIDv4 (uppercase,
  `_` between groups). `Atom(way, *, time, space)` creates, `Atom.parse`
  reads strictly and never generates. Identity and order are the
  canonical string. Change the spec and fixtures together with the code.
- Anything that defines the on-disk persistence format (Atom separators,
  the `.mjc` extension) is a hardcoded class constant, not a setting.
  Changing it would make existing data unreadable.
- Settings resolve from env var `MJOOLN__<group>__<name>`, then
  `~/.mjooln/config.toml`, then defaults. Only the `filesystem` group exists
  today. The home folder is `~/.mjooln` (override with `MJOOLN__HOME`) and
  is created lazily.
- All exceptions inherit `MjoolnException` and the closest builtin
  (`CipherError`/`AtomError` are `ValueError`; `PathError`/`FolderError`/
  `FileError`/`AtomFolderError` are `OSError`).
- `encryption/` must not import `filesystem/` (the dependency goes the other
  way).
- An `AtomFolder`'s identity lives in its local `.atom` folder: a bare
  `<atom>` marker plus config revisions `<atom>.<ext>`; the latest atom
  file is the folder's atom. The central registry at
  `~/.mjooln/atom/<way>` holds only `<atom>.path` files with the folder's
  path. The local `.atom` is the truth; a moved folder updates the central
  registry when opened. Records are trimmed on write via `_prune()`, never
  on read. Kept simple on purpose (see below).
- An `AtomFile` without an extension has no contents (hidden or not); an
  extension means there is content, and says how to handle it. Convention
  only, not enforced on purpose (see below).

### Kept simple on purpose

Some mechanics are deliberately minimal until real usage shows a need.
Don't refactor, generalize or enforce them as a side effect of another
task; if a change seems to need it, stop and ask the maintainer:

- the `AtomFolder` registry (latest wins, `_prune` retention, moved
  folder handling)
- the exception structure (one class per module, builtin bases)
- the "no extension means empty" `AtomFile` rule
- the `Store` layout and file rules (fixed depth, no time
  navigation or index, `multiple=True` for several files per atom)

### Optional dependencies
| Extra | Package | Enables |
|---|---|---|
| `[encryption]` | `cryptography>=46.0.3` | `Cipher`/`MasterKey`/`KeyFile`; `File.encrypt()`/`decrypt()` |
| `[hardware-key]` | `cryptography`, `fido2>=2.0.0` | Hardware-key (FIDO2) protected `KeyFile` |
| `[yaml]` | `pyyaml>=6.0.3` | `File.read_yaml()` / `File.write_yaml()` |

The CLI lives in `src/mjooln/cli.py` (entry point `mjooln`, grammar
`mjooln <noun> <verb>`): a thin `argparse` layer where each verb is the
library method of the same name. Keep logic in the library, not the CLI.
There is no `Trunk` module (a possible future addition on top of
`AtomFolder`).


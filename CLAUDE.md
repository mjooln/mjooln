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
uv run pytest tests/filesystem/test_atom_folder.py
```

Run a single test:
```bash
uv run pytest tests/filesystem/test_atom_folder.py::TestAtomFolderMake::test_make_creates_marker
```

## Architecture

**mjooln** is a Python file-handling toolbox. The public API is exported entirely from
`src/mjooln/__init__.py`. Version is `0.16.2`; license is Apache-2.0; requires Python >= 3.11.

Primary API: `Atom`, `File`, `Folder`, `AtomFile`, `AtomFolder`. Support/
advanced API: `Cipher`, `MasterKey`, `KeyFile`, `Serializer`, `Compressor`,
`Toml`, and the exception hierarchy. `Path` is exported (it's the base of
`File`/`Folder`) but is internal plumbing, not part of the primary API.

### Core (`core/`)
- **Primitives — word, strand, way**: the core naming grammar, used by
  `Atom` today and intended for wider use later (e.g. file extension
  rules, store policy). Separators are configurable via the settings
  `primitives` group; defaults below:
  - *word*: lowercase letters and digits, no underscores (`sensor`,
    `t2`). Word separator: `_`
  - *strand*: one or more words joined by single underscores
    (`some_ext`, `outdoor_temp`). Strand separator: `__`
  - *way*: one or more strands joined by double underscores
    (`house__kitchen__temp`). Must start with a lowercase letter; no
    leading or trailing underscore; triple or more consecutive
    underscores are forbidden — `___` is the way separator, reserved
    for the serialized atom form `<time>___<way>___<space>`
  - Enforced by `Atom.WAY_REGEX`; `atom.strands` and `atom.words` split
    a way back into its parts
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
- **Toml**: Minimal TOML read/write wrapper (`Toml.read(path)`,
  `Toml.write(path, data)`, `Toml.dumps(data)`); read uses stdlib `tomllib`, write uses a small
  built-in serializer (no external TOML writer dependency)
- **Settings** (`core/settings.py`): Configuration constants resolved from
  (in order) environment variable `MJOOLN__<group>__<name>`, then
  `~/.mjooln/config.toml`, then built-in defaults. Groups: `primitives`
  (word/strand/way separators used by `Atom`), `filesystem` (json/yaml
  extensions, default compression), `encryption` (default cipher).
  Home folder defaults to `~/.mjooln`; override with `MJOOLN__HOME` env var
- **Exceptions**: All custom exceptions inherit from `MjoolnException`:
  `CipherError`, `AtomError`, `PathError`, `FolderError`, `FileError`,
  `AtomFolderError`

### Filesystem (`filesystem/`)
- **Path**: `str` subclass wrapping a normalized, absolute path (expands
  `~`, resolves relative paths). Glass pattern construction. Time accessors
  `modified()` / `created()` / `accessed()` return UTC-aware `datetime`
- **Folder**: Directory operations — `create()`/`touch()`/`untouch()`/
  `remove()`/`empty()`, `list()`/`list_files()`/`list_folders()`/`walk()`,
  `atom_files()`/`atoms()` (`atom_files()` returns `AtomFile` instances --
  files whose full name matches the `AtomFile` grammar), `size()`,
  `temp()`/`temp_context()`, `file(name)`/`folder(name)` for single path
  segments, `/` operator to append path segments (multi-segment joins),
  `encrypt()`/`decrypt()` (recursive in-place file encryption, skipping
  hidden entries and already-processed files)
- **File**: Extends `Path`. Read/write with optional streaming compression
  (`gz`/`bz2`/`xz` via `Compressor`) and optional AES encryption (requires
  `pip install mjooln[encryption]`); JSON built in,
  YAML optional (`pip install mjooln[yaml]`); `checksum()`, `copy()`,
  `compress()`/`decompress()`, `encrypt()`/`decrypt()`. Encryption uses
  `Cipher` envelopes (`.mjc`); `key` accepts raw/base64 bytes or an
  unlocked `MasterKey`, `read()`/`write()` also take `password=`.
- **Serializer**: JSON/YAML (de)serialization helpers used by `File`
- **Compressor**: Streaming compression/decompression for `gz`, `bz2`, `xz`
- **AtomFile**: Extends `File`. A file whose name is structurally an `Atom`,
  optionally followed by a data extension, a compression extension
  (`gz`/`bz2`/`xz`), and an encryption extension (`mjc`), in strict order
  (e.g. `<atom>`, `<atom>.json`, `<atom>.json.gz.mjc`). A bare `<atom>` with
  no extensions is valid but cannot carry compression/encryption.
  Construction from a name that doesn't match the grammar raises
  `FileError`.
  - `atom_file.extension` — the data extension only (overrides
    `File.extension`, which would otherwise return the last extension
    regardless of whether it's compression/encryption)
  - `atom_file.compression` / `atom_file.encryption` — the compression/
    encryption extension, or `None`
  - `AtomFile.matches(name)` — validity check without constructing
  - `AtomFile.build(folder, atom, data_extension=None, compression=None, encrypted=False)`
    — build an `AtomFile` path
- **AtomFolder**: Extends `Folder`. A folder that carries a persistent identity
  (`.atom`), independent of its path, and can be found by its *way* from
  anywhere via a central registry at `~/.mjooln/atom/<way>`:
  - `AtomFolder.make(folder, way=None)` — turn a folder into an atom folder;
    *way* defaults to the folder's name (raises on way collision with an
    existing, differently-located atom folder of the same way)
  - `atom_folder.way` — the atom folder's identity (its atom's way), which
    may differ from `atom_folder.name` (the path basename)
  - `AtomFolder.get(way)` → `AtomFolder | None` — resolve an atom folder by way
  - `AtomFolder.search(root)` → `list[AtomFolder]` — find all atom folders under *root*
  - `AtomFolder.is_atom_folder(folder)` — check without constructing
  - `atom_folder.unmake()` — strip atom folder status (removes local + central
    registry only; the folder and all its contents, including any other
    hidden files, are left untouched on disk)
  - `atom_folder.empty()` — overrides `Folder.empty()`: recursively deletes
    contents like the parent method, but restores atom folder identity from
    the central registry afterward (plain `Folder.empty()` would
    otherwise also wipe the hidden `.atom` marker)
  - Since `.atom` is a hidden marker folder, it's excluded from `list()`
    by default like any other hidden entry

### Encryption (`encryption/`)
- **Cipher**: Versioned AES-256-GCM envelope encryption (recommended);
  requires `pip install mjooln[encryption]`. Each call encrypts with a
  fresh random DEK, wrapped by the caller's key and stored in a
  self-describing, authenticated envelope header (magic `MJCE`, format
  version, algorithm/KDF ids, salt, nonces)
  - `Cipher.generate_key()`, `Cipher.encrypt()`/`decrypt()` (raw or
    base64 32-byte key), `Cipher.encrypt_with_password()`/
    `decrypt_with_password()` (scrypt, random per-encryption salt
    stored in the envelope)
- **MasterKey / KeyFile**: Enterprise-style key management. `KeyFile`
  stores a master key encrypted in a TOML file, protected by a password
  (scrypt) or a FIDO2 hardware key (YubiKey 5, `hmac-secret` extension,
  requires `pip install mjooln[hardware-key]`). `unlock()` returns a
  `MasterKey` whose `encrypt()`/`decrypt()` embed the key id in every
  envelope so mismatches are reported clearly
- **hardware** (`encryption/hardware.py`): FIDO2 helpers (`enroll()`,
  `derive()`, `is_available()`); prompts for touch/PIN on the device
- All methods raise `CipherError` with an install hint if the optional
  dependency is not installed
- scrypt cost read from untrusted envelopes/key files is capped (1 GiB
  memory, `log2_n <= 20`); `KeyFile.unlock()` falls back to the next slot
  when one is malformed (all malformed input raises `CipherError`)

### Optional dependencies
| Extra | Package | Enables |
|---|---|---|
| `[encryption]` | `cryptography>=46.0.3` | `Cipher`/`MasterKey`/`KeyFile`; `File.encrypt()`/`decrypt()` |
| `[hardware-key]` | `cryptography`, `fido2>=2.0.0` | Hardware-key (FIDO2) protected `KeyFile` |
| `[yaml]` | `pyyaml>=6.0.3` | `File.read_yaml()` / `File.write_yaml()` |

There is currently no CLI entry point and no `Trunk` module — both are
possible future additions built on top of `AtomFolder`, not yet implemented.


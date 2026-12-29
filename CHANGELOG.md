# CHANGELOG

## [Unreleased]

### Removed

- The encryption module: `Cipher`, `MasterKey`, `KeyFile`,
  `CipherError`, `File.encrypt()`/`decrypt()`, `Folder.encrypt()`/
  `decrypt()`, `File.is_encrypted`, the `key=`/`password=` arguments of
  `File.read()`/`write()` and the JSON/YAML helpers, and the
  `encryption` and `hardware-key` extras. Use a dedicated tool such as
  [age](https://age-encryption.org) instead. To decrypt existing `.mjc`
  files, install `mjooln[encryption]==0.22.0`.
- `Compressor.tool_for_path()` no longer looks past a trailing `.mjc`.

### Changed

- `File.read()`, `write()`, `read_json()`, `write_json()`, `read_yaml()`
  and `write_yaml()` no longer accept unknown keyword arguments: an old
  call with `key=` or `password=` raises `TypeError` instead of writing
  or reading plaintext silently.

## [v0.22.0]

### Added

- `Store.between(start=None, end=None)`: the stored atoms with
  `start <= atom < end`, in time order. A bound is an `Atom`, an atom
  string or a timezone-aware `datetime`; time folders outside the range
  are skipped without being read.
- `Store.path(atom, extension=None, multiple=False)`: the stored file in
  place, without copying it.
- `Atom.replace(*, way=None, time=None, space=None)`: a new atom with
  some parts replaced, for example a reply that keeps the space.
- CLI: `mjooln store list --start/--end` (an atom, a date or an ISO 8601
  time with a timezone) and `mjooln store path`.

## [v0.21.1]

No changes to the library.

### Changed

- Development moved to GitHub: https://github.com/mjooln/mjooln. The
  repository URL and the README links point there.
- Releases are published from GitHub Actions with PyPI trusted
  publishing; CI runs on Python 3.11-3.14 (Linux).
- README: the pipeline badge is removed. GitLab shows it only to
  project members, so it was broken on PyPI.
- Development dependencies updated (cryptography 51, mypy 2.5, pytest
  9.2, ruff 0.17, pygments 2.21).

## [v0.21.0]

### Breaking changes

- `AtomStore` is renamed `Store`, `AtomStoreConfig` `StoreConfig` and
  `AtomStoreError` `StoreError`; the module is `mjooln.store.store`. No
  alias is kept. Stores on disk are unchanged.
- `Store.make` is renamed `Store.create`. `AtomFolder.make` and
  `unmake` are renamed `AtomFolder.register` and `unregister`: giving a
  folder an identity is a light tag, and `create` would clash with
  `Folder.create`.
- A store holds several files per atom with different extensions
  (`<atom>.csv`, `<atom>.json`); `add` no longer refuses them.
  `get(atom, target=None, extension=None, move=False, multiple=False)`:
  *target* defaults to the current folder and may be a `File` (exact
  path); *extension* picks one file by its whole extension part.
  `remove` and `exists` take *extension* too. `remove`'s second
  positional argument is now *extension*.
- `File.compress`, `decompress`, `encrypt` and `decrypt` keep the
  original by default: pass `delete_original=True` to remove it (only
  after the new file is complete). They no longer replace an existing
  output file: pass `overwrite=True` (the same rule as `copy`/`move`).
  `decompress(replace_if_exists=...)` is replaced by `overwrite`.
  `Folder.encrypt`/`decrypt` still replace the originals.
- `Atom` is strict, specified in `spec/atom.md` with shared test cases in
  `spec/atom.json`. Atoms written by earlier versions with a short time,
  the `ZS` marker or a custom space are not read.
  - Time is always `YYYYMMDDTHHMMSSuffffffZ` (fixed width, microseconds),
    so string order is time order, midnight included. The auto/set
    marker (`ZS`) and `Atom.auto` are gone.
  - Space is a UUIDv4 only: generated when omitted, or given as the
    canonical string (`39A238F6_83FE_40DB_BDA5_FABDE915016A`) or a
    `uuid.UUID`.
  - The constructor is `Atom(way, *, time=None, space=None)`: way
    positional, time (aware `datetime`) and space keyword-only. It no
    longer guesses argument roles and takes no time strings, epochs or
    full atom strings. `Atom(existing_atom)` no longer returns the same
    instance.
  - New `Atom.parse(text)` reads a complete atom string and raises
    `AtomError` otherwise; it never generates a part.
  - Atoms are equal, hash and sort by their canonical string.
  - `Atom.find`/`find_one` find atoms only at token boundaries (not next
    to ASCII letters, digits or `_`), and skip text with an impossible
    date with a warning instead of raising. `Atom.found_in` is removed.
  - Subclass hooks are removed: `WAY_REGEX`, `TIME_REGEX`,
    `SPACE_REGEX`, `TIME_FORMATS`, `SET_MARKER`, `_ERROR`,
    `_default_space` and the `_coerce_*` methods.
  - `Atom` raises `AtomError` (a `ValueError`) for invalid values and
    `TypeError` for wrong types.
- `AtomFile.new` and `Store` methods take an `Atom` or a complete
  atom string; a way string no longer makes a new atom.
- `Path`, `Folder`, `File`, `AtomFile` and `AtomFolder` raise when given
  an instance of the same class (`File(existing_file)`), instead of
  returning it. Pass the object itself, or `str()` of it to build a new
  one. An instance of another class still converts (`File(atom_file)`,
  `Path(folder)`). The error is the class's own (`PathError`,
  `FolderError`, `FileError`, `AtomFolderError`). Methods that take a
  folder or a path string keep accepting both.

### Added

- Command line interface `mjooln` (entry point `mjooln.cli:main`),
  grammar `mjooln <noun> <verb>`: `atom new|parse|find` and
  `store create|search|add|list|get|remove`. A store is given by way or
  by path. Results on stdout one per line, `--json` for JSON lines;
  logs and errors on stderr; exit codes 0/1/2; never interactive;
  destructive actions need `--overwrite`, `--move` or `--multiple`.
  `store get` treats TARGET like `cp`: an existing folder or a path
  ending in `/` is a folder, anything else the file to write.
- `examples/end-to-end.sh`: store a file under an atom, find the atom
  in a Markdown note, get the same bytes back, each step a separate
  process. Runs in CI against the built wheel (job `end-to-end`) and
  in the test suite; `make e2e` runs it locally.

### Changed

- README leads with `Atom` and `Store`, a short example, and when to
  use mjooln (plain files, SQLite as a rebuildable index). The package
  description is the new tagline. README links are absolute, so they
  work on PyPI.
- `Store` takes its time folder names from the atom's time string,
  so years below 1000 are zero-padded on every platform.
- `Store.add` without `overwrite` where the same file name is
  already stored: identical content returns the stored file with a
  warning (a retry; the source is kept, also with `move=True`);
  different content raises `StoreError`.

### Fixed

- README and store README: the `Store` examples passed a way to `add`, which takes an
  atom.
- `File.copy` and `File.move` without `overwrite` create the target
  exclusively (hard link, or an exclusive create where hard links are not
  supported). Two concurrent writers to the same name, including two
  `Store.add` calls for the same atom, no longer both succeed: exactly
  one writes, and the other's source is kept. A symbolic link at the
  target counts as taken.
- Writing a compressed file with `mode="a"` appends instead of replacing
  the content. Appending to an encrypted file raises `FileError` instead
  of replacing the content.


## [v0.20.0]

### Breaking changes

- `AtomStore` is a file store. Files are added and got by atom and laid
  out as `<YYYY>/<MM>/<DD>[/<hh>[/<mm>[/<ss>]]]/<strand1>/.../<atom>[.<ext>...]`
  (UTC, from the atom's time). New: `add(file, atom=None, move=False,
  overwrite=False)`, `get(atom, target, move=False, multiple=False)`,
  `remove(atom, multiple=False)`; `remove` prunes empty folders.
  `overwrite` only replaces a file with the same name; an atom stored
  under other extensions must be removed first. Several files under one
  atom make `get` and `remove` raise unless `multiple=True`. `get` raises
  if the target folder is inside the store, and `add` if the source file
  is.
  `make(folder, way=None, depth="day")` takes a time `depth` (`year` to
  `second`) instead of `extension`/`compression`. Removed: `put()`,
  `fetch()`, the flat layout, `AtomStoreConfig.extension`/`compression`
  and the TOML config (now JSON with `version` and `depth`). Old stores
  are not read.
- `AtomStore.get(way)` is renamed `AtomStore.named(way)`; `get` now gets
  a file out of the store.

- `AtomFile` only requires the stub to be an atom: `[.]<atom>[.<ext>...]`
  with any extensions. Removed: `AtomFile.build()` (use `AtomFile.new()`),
  `AtomFile.is_data_extension()`, `AtomFile.compression`,
  `AtomFile.encryption`, and the `extension` override (`extension` is now
  the inherited `File.extension`, the last extension).
- `File.rename()` is removed; use `move()`.
- `File.move()` and `File.copy()` take the full new path (str or `File`)
  as the first argument instead of a folder, plus keyword-only `folder`,
  `stub`, `extensions`, `hidden` and `overwrite`. `new_name` is gone.
- `AtomFolder.write_config()` accepts any extension in strand grammar
  except `path` (compression extensions are no longer special there).

- `AtomFolder` records are split: the local `.atom` folder holds an empty
  bare `<atom>` identity marker and configuration revisions; `.path`
  files live only in the central registry (`~/.mjooln/atom/<way>/`).
  Existing atom folders are not migrated.
- `AtomFolder.write_config()` no longer writes a central `.path` record.
- `AtomFolder.get()` raises `AtomFolderError` if the registered path no
  longer holds the atom folder, instead of failing on open.

### Security

From an independent security review before this release.

- `File.encrypt()`, `decrypt()`, `compress()`, `decompress()`, `copy()`
  and `move()`, and `AtomStore.add()`, refuse a source that is a symbolic
  link, and `Folder.encrypt()`/`decrypt()` skip symlinked files with a
  warning, so a planted link can no longer pull a file from elsewhere
  into a folder or store. The source is opened with `O_NOFOLLOW` where
  available, so it cannot be swapped for a link after the check.
- The same methods and `File.copy()` (and so `AtomStore.add()`/`get()`)
  write through a temporary file with a random name, created
  exclusively and owner-only, then rename it into place. A symlink
  planted at the target or the temporary name is never followed. The
  new file keeps the source's permissions, so decrypting a `0o600` file
  no longer gives a world-readable one.
- The central registry (`~/.mjooln`, `atom/` and each way) is created
  owner-only, and `.path` records are written `0o600` the same way. A
  warning is logged, on write and on read, if the mjooln home, the
  registry root or a way's folder is writable by others or owned by
  another user. Records that are not a single absolute path are
  skipped.
- `AtomFolder.search()` (and `AtomStore.search()`) no longer registers
  the folders it finds or restores their markers, so searching an
  untrusted tree cannot take over a way.
- `AtomFolder.get(way)` and `AtomStore.named(way)` raise
  `AtomFolderError` for an invalid way instead of building a path from
  it.
- `File.decrypt()` removes only the trailing `.mjc` from the file name;
  `.mjc` elsewhere in the path is kept. `File.is_encrypted` requires
  `.mjc` as the last extension.
- `Toml.dumps()` quotes keys that are not bare TOML keys and escapes
  every control character in strings. A key file whose slot label held
  `]` or a newline could be unlocked but became invalid TOML on the next
  `add_protector()`/`remove_protector()`, locking out every slot.
  `KeyFile.unlock()` skips a slot with an invalid label, like any other
  malformed slot.
- Malformed hardware slot data (unparseable credential, wrong salt
  length) raises `CipherError` instead of a raw `fido2`/`ValueError`, so
  `KeyFile.unlock()` falls back to the next slot.
- `Atom.matches()` (and so `AtomFile.matches()`) is false for a name with
  the atom form but an impossible time, such as month 99. Such files are
  skipped by store iteration and `.atom` lookups instead of making them
  raise.

### Added

- `AtomFolder.read_config()` and `AtomFolder.config_files()`.

- `File.new(folder, stub, *extensions, hidden=False)` and
  `AtomFile.new(folder, atom, *extensions, hidden=False)`.

### Fixed

- A moved atom folder (or store) works again once opened at its new path:
  the central registry is updated if the old path no longer holds the
  same way. A copy of an atom folder is reported as a collision.
- A newer path record can no longer hide an atom folder's configuration.

### Changed

- Config revisions in `.atom` are trimmed together, whatever their
  extension, so switching extension doesn't leave old revisions behind.

- `File.copy()` writes to a temporary file and renames it into place.
  `File.move()` falls back to that when moving across file systems.
- A moved or copied `AtomFile` stays an `AtomFile` when its new stub is
  an atom, and becomes a plain `File` otherwise.

- Registry records are trimmed on write, not on read. Retention is chosen
  by `AtomFolder._prune()`, which subclasses can override.
- `AtomFolder.make()` takes over a way whose registered folder no longer
  exists, instead of raising.
- `AtomFolder.unmake()` leaves the central registry alone if it points to
  another folder.
- `AtomFolder.get_all()` skips stale registry entries with a warning.

### Packaging

- The sdist and wheel include `LICENSE`; `license` is the SPDX expression
  `Apache-2.0` (PEP 639), replacing the license classifier.
- The build backend is pinned to `uv_build>=0.14,<0.15`, and CI to
  `uv==0.14.0`. The TestPyPI check installs only this version of mjooln
  from TestPyPI, with `--no-deps`, and the extras' dependencies from PyPI.

## [v0.19.0]

### Added

- `Atom.auto` and the `ZS` time marker. A time generated when no time
  argument is given ends in `Z` (auto); a time passed as a separate
  argument ends in `ZS` (set by the caller). The marker is part of the
  atom's identity.

### Breaking changes

- An atom built with an explicit time (datetime, epoch or time string)
  now serializes with `ZS` and is no longer equal to the same atom built
  from a plain `Z` string. Old atoms with plain `Z` are still read, as
  auto.

## [v0.18.0]

### Added

- `AtomStore` (new `mjooln.store` module): an atom folder with a TOML
  configuration (`extension`, optional `compression`) kept as revisions
  in its `.atom` registry. So far `make`, `get`, `search`, `config`,
  `put`, `fetch`, `exists`, `remove` and time-ordered iteration.
- `AtomStoreError`.
- `AtomFile.is_data_extension()`.
- `AtomFolder.config_file` and `AtomFolder.write_config()`.

### Breaking changes

- `AtomFolder` registry files (local `.atom/` and central
  `~/.mjooln/atom/<way>/`) are now `<atom>.path` instead of a bare
  `<atom>`. Existing registries are not migrated; an `.atom` folder with
  old-format files is repaired from the folder name on open, and old
  central entries are ignored.
- Atom folder identity is the way. A way collision is detected by the
  central registry pointing at a different path, not by a differing atom.

### Changed

- `AtomFolder.empty()` restores all local registry files, not just the
  latest. A local registry file with a non-`path` extension is treated as
  opaque configuration.
- Convention: an `AtomFile` without an extension has no contents.
- `AtomStore` and `AtomFolder.write_config()` log at debug level.
- README: `AtomStore` in the intro and a quickstart.
- Docstrings for `settings.create_default_config_file()` and
  `settings.create_default_env_file()`.

## [v0.17.0]

### Breaking changes

- Hardware slots in key files must now carry a `hardware.uv` field
  (`"discouraged"` for all slots enrolled so far). Slots without it fail
  to unlock with a `CipherError`; add `uv = "discouraged"` to the slot's
  `hardware` table or re-enroll. Password slots are unaffected.

## [v0.16.2]

### Security

- scrypt parameters read from envelopes and key files are now capped at
  1 GiB memory and 16x the default work (`log2_n <= 20`); previously up
  to 64 GiB was accepted.
- Key file writes use an exclusive random `0o600` temp file and fsync
  both data and directory.
- All malformed key files raise `CipherError`; a corrupt slot no longer
  prevents unlocking via another slot.
- Hardware assertions are verified server-side, device errors raise
  `CipherError`, and hardware slots record their user-verification mode.

### Added

- `Toml.dumps(data)`.

## [v0.16.1]

### Added

- `AtomFolder.ways()`: classmethod listing all ways currently registered
  in the central registry.
- `AtomFolder.get_all()`: classmethod returning all registered atom
  folders as `AtomFolder` objects.

## [v0.16.0]

### Breaking changes

- `AtomFolder`: the "name" concept is renamed to **way** — it is the
  atom's way, and no longer has to match the folder's path name, so the
  old term was misleading and collided with `Folder.name`.
  `AtomFolder.make(folder, name=)` is now `make(folder, way=)`,
  `AtomFolder.get()`'s parameter is renamed to `way`, and the new
  `atom_folder.way` property exposes the identity (distinct from
  `atom_folder.name`, the path basename). No aliases; error messages
  updated accordingly. On-disk registry format is unchanged.

## [v0.15.1]

### Added

- `AtomFolder.make()` accepts an optional `name`, used as the atom's
  way and central registry key instead of always deriving it from the
  folder's path name. Enables tagging folders (e.g. hidden folders, or
  folders whose path name doesn't need to follow way naming) with an
  independent identity. Defaults to the folder's name, so existing
  calls are unaffected.
- `Atom._coerce_time()`: an overridable hook for post-processing a
  parsed time value, called from all four time-parsing paths
  (datetime, epoch, time string, serialized atom string) but not the
  default-to-now fallback. Mirrors the existing `_coerce_way()` /
  `_coerce_space()` hooks.

### Changed

- All custom exceptions now additionally inherit from the
  closest-matching builtin, so callers can catch either the mjooln
  hierarchy or the idiomatic builtin: `CipherError`/`AtomError` also
  inherit `ValueError`; `PathError`/`FolderError`/`FileError`/
  `AtomFolderError` also inherit `OSError`.
- `AtomFolder.make()` raises a clearer `AtomFolderError` when the name
  is invalid, distinguishing whether it came from the folder's path
  name (suggesting either renaming the folder or passing an explicit
  `name=`) or from an explicitly-supplied `name`.

## [v0.15.0]

### Breaking changes

- Removed the `primitives` and `encryption` settings groups, and the
  `filesystem.json_extension` / `filesystem.yaml_extension` settings.
  `Atom`'s word/strand/way separators (`_`/`__`/`___`) and the Cipher
  envelope extension (`.mjc`) now live as hardcoded constants
  (`Atom.WORD_SEPARATOR`/`STRAND_SEPARATOR`/`WAY_SEPARATOR`,
  `Cipher.EXTENSION`) rather than settings -- they define the on-disk
  persistence format, so changing them per-environment silently broke
  reading previously-written data. `filesystem.default_compression`
  is the only remaining setting.
- Unknown groups/keys in `~/.mjooln/config.toml` now log a warning
  instead of being silently ignored.

### Changed

- Importing `mjooln` no longer creates `~/.mjooln` on disk as a side
  effect. The home folder is created lazily, on first actual use
  (e.g. an `AtomFolder` registry write, or
  `settings.create_default_config_file()`).

## [v0.14.0]

### Breaking changes

- Removed `Crypt` (legacy Fernet-based `.aes` encryption), the
  `crypt_key` alias, `CryptError`, and the `ENCRYPTION__SALT` /
  `ENCRYPTION__DEFAULT` settings. Use `Cipher` (`.mjc`) instead; there
  is no automatic migration path for old `.aes` files.
- Removed `Atoms` (the thin `list[Atom]` wrapper). Use a plain
  `list[Atom]`, or the scanner classmethods on `Atom`
  (`Atom.find()`/`Atom.find_one()`) directly.
- Renamed `Store` to `AtomFolder`, and `StoreError` to
  `AtomFolderError`. The hidden marker folder is now `.atom` (was
  `.store`), and the central registry moved from
  `~/.mjooln/store/<name>` to `~/.mjooln/atom/<name>`. There is no
  fallback for old `.store` markers or registry entries -- existing
  stores must be re-`make()`d.
  - `Store.is_store()` renamed to `AtomFolder.is_atom_folder()`.
- Removed `Folder.__mul__` (the `folder * "name"` shorthand). Use
  `folder.file("name")` instead.
- Removed `Folder.__sub__` (the `folder - other` shorthand, which had
  a path-boundary bug). Use `folder.relative_to(other)` instead.
- Removed `Folder.children()` (it incorrectly returned the parent's
  subfolders, not this folder's children).

### Added

- `AtomFile`: a `File` extending `Folder.atom_files()`'s discovery,
  whose name is structurally an `Atom` optionally followed by a data
  extension, a compression extension (`gz`/`bz2`/`xz`), and an
  encryption extension (`mjc`), in strict order. `AtomFile.matches()`
  and `AtomFile.build()` round out the API.
  `Folder.atom_files()` now returns `AtomFile` instances (stricter
  than the previous stub-only check).
- `Atom.is_way(value)`: public classmethod to validate a way string,
  replacing reach-ins into the private `Atom._WAY_RE`.
- `Folder.folder(name)`: explicit single-segment counterpart to
  `Folder.file(name)`.
- `Folder.relative_to(other)`: path-boundary-safe replacement for the
  removed `__sub__` operator.

### Fixed

- `AtomFolder`'s registry trimming no longer crashes (previously
  called a nonexistent `File.remove()`; now uses `File.delete()`).
- `File.decompress()` now correctly routes to the `bz2`/`xz` tools
  (previously always used `gzip`, regardless of the file's actual
  compression extension).
- All `File` compression code paths (`compress()`, `write()`, `read()`)
  now consistently route through `Compressor.tool_for_path()`, a
  single source of truth for which compression tool a given path
  implies.

## [v0.13.0]

### Added

- `KeyFile`: multi-protector key slots -- a key file can now be
  protected by several independent protectors at once (e.g. two
  YubiKeys plus a recovery password), any one of which unlocks the
  same master key
  - `create(..., label=...)` names the first slot
  - `add_protector()`/`remove_protector()`/`list_protectors()` manage
    additional slots; the last remaining slot cannot be removed
  - `unlock(..., label=...)` can target one named slot, or try all
    matching slots in turn
  - key files are now written atomically (temp file + `os.replace()`)
  - format bumped to `format_version = 2`; existing `format_version = 1`
    key files are still read transparently as a single implicit slot

## [v0.12.0]

### Added

- `Cipher`: versioned AES-256-GCM envelope encryption (fresh DEK per
  call, self-describing authenticated header) with raw-key and
  password (scrypt, random per-encryption salt) modes
- `MasterKey` and `KeyFile`: enterprise-style key management -- a
  master key stored encrypted in a TOML key file, protected by a
  password or a FIDO2 hardware key (e.g. YubiKey 5) via `hmac-secret`
- `hardware-key` extra (`pip install mjooln[hardware-key]`) bundling
  `fido2`; also added to the `all` extra
- `CipherError` exception
- `File.encrypt()`/`decrypt()` and `read()`/`write()` now use `Cipher`
  envelopes (`.mjc` extension); `key` accepts raw/base64 bytes or an
  unlocked `MasterKey`, and password mode stores a random salt in the
  envelope instead of using the shared built-in salt
- `Folder.encrypt()`/`decrypt()`: recursive in-place folder encryption,
  skipping hidden entries (e.g. `.git`, `.store`) and already-processed
  files
- `encryption.cipher` setting (`mjc`) for the new file extension

### Deprecated

- `Crypt` (use `Cipher`); all methods emit `DeprecationWarning`
- Legacy `.aes` files: still read/decrypted by `File`, with a
  `DeprecationWarning`; new encryption always writes `.mjc`
- The `crypt_key` argument on `File` methods (use `key`)

## [v0.11.2]

### Added

- Apache-2.0 license headers added to all Python files (src/ and tests/)
- Python 3.14 support (classifier added, CI test matrix expanded)

### Changed

- CI now tests against Python 3.11, 3.12, 3.13, 3.14, and latest (3)

## [v0.11.1]

### Added

- `all` extra (`pip install mjooln[all]`), bundling `encryption` and `yaml`
- `Store.unmake()` (renamed from `remove()`) and `Store.empty()`, which
  preserves store identity across a full content wipe
- Module READMEs for `core`, `filesystem`, `encryption`, referenced from
  the main README
- Proactive name-collision check in `Store.make()`

### Changed

- `Store` now extends `Folder` directly instead of composing one
- Docstrings across the codebase rewritten as plain prose (Sphinx syntax
  removed, since Sphinx docs are no longer part of this project)

## [v0.11.0] [BREAKING]

Considerable rewrite.
## [v0.10.1]

### Added

- Classes `Keys` and `Atoms` for simplified list handling of the primitives

## [v0.10.0] [BREAKING]

### Changed

- Refactored folder structure and moved classes into separate files
- Moved constants to separate environment module

### Removed

- [BREAKING] Deleted classes `Dic` and `Doc`. Use `dataclass` or `pydantic`
- [BREAKING] Removed unnecessary imports from main module. Mainly exceptions and constants
- Deleted `experimental` module with tests

### Added

- Abstract class `Serializable` with basic `to_dict` and `from_dict` methods
- Class `Serializer` with methods for `loads`/`dumps` JSON/YAML

## [v0.9.0] [BREAKING]

### Added

- CHANGELOG

### Changed

- [BREAKING] Required python version changed from >=3.9 to >=3.11
- Switched to `uv` and reorganized folder structure
- Ignored typecheck for some packages
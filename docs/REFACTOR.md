# mjooln Refactor Plan

Status: not started
Target version: 0.14.0

This document is the single source of truth for the refactor. It is
self-contained: each phase lists its changes, affected files, and
verification steps. Phases are ordered by dependency — complete and
verify each phase (including a green `make test`, `make ci-lint`,
`make ci-format`, `make typecheck`) before starting the next. Each phase
should land as one commit (or one small series) so the history stays
reviewable.

## Decisions (fixed, not up for re-discussion during implementation)

1. **No backward compatibility.** This is a 0.x library with no external
   users. Renames are clean breaks: no aliases, no fallback reading of
   old marker names, no deprecation shims.
2. **Legacy `Crypt` (Fernet, `.aes`) is removed entirely**, including
   `.aes` read support in `File` and the `crypt_key` argument alias.
   `Cipher` (`.mjc`) is the only encryption format.
3. **Naming ladder:** plain layer `Atom`, `File`, `Folder`; atom-aware
   layer `AtomFile`, `AtomFolder` (renamed from `Store`). A strict
   `AtomStore` (composition around `AtomFolder`, not inheritance) is a
   future concept and **out of scope** here.
4. **Marker folder is `.atom`** (was `.store`); central registry moves
   to `~/.mjooln/atom/<name>` (was `~/.mjooln/store/<name>`).
5. **Registry maintenance stays inline** in the atom-folder class
   (latest-atom-file resolution + deterministic trimming). It is the
   identity mechanism, not a pluggable feature. Do not extract a
   registry class/module. The extraction seam (`_latest_atom_file()`,
   `_write_atom()` as statics taking a `Folder`) must be preserved.
6. **Registry stays strict.** A moved folder fails resolution loudly.
   No automatic repair/relink.
7. **Operators:** keep `folder / "name"` (pathlib-familiar path join,
   always returns `Folder`). Remove `folder * "name"` and
   `folder - other` from the public story; `-` is replaced by an
   explicit method with correct boundary handling.
8. **Compression:** the file extension is the single source of truth
   for which tool to use when reading/decompressing.
   `FILESYSTEM__DEFAULT_COMPRESSION` applies only when creating new
   compressed output without an explicit tool.
9. **`AtomFile` validates structurally, not by whitelist:** the stem
   must be a valid `Atom`, optionally followed by at most one data
   extension (first, open but constrained to the word/strand grammar:
   lowercase, digits, single underscores — `txt` and `some_ext` are
   valid), then optionally one registered compression extension
   (strict: `gz`/`bz2`/`xz`), then optionally `mjc` last. A bare
   `<atom>` with no extension is valid, but an extensionless file can
   be neither compressed nor encrypted. The file may be hidden
   (leading dot) or not. The data extension is otherwise completely
   open — allowed-extension whitelists are future `AtomStore` policy,
   not file grammar. The payoff is predictability: `extension`,
   `is_compressed`, and `is_encrypted` have one reliable meaning on an
   `AtomFile`.

---

## Phase 1 — Bug fixes (no API changes)

All are latent correctness bugs in existing behavior. Fix on current
names; do not mix with renames.

### 1.1 Store registry trimming calls nonexistent method
- [src/mjooln/filesystem/store.py](../src/mjooln/filesystem/store.py):
  `_latest_atom_file()` calls `fi.remove()`, but `File` has `delete()`
  and no `remove()`. The trim path raises `AttributeError` the first
  time a registry folder exceeds `_MAX_REGISTRY_FILES` (10).
- Fix: `fi.delete()`.
- Test (new, in [tests/filesystem/test_store.py](../tests/filesystem/test_store.py)):
  write `_MAX_REGISTRY_FILES + 3` atom files into a registry folder,
  call `_latest_atom_file()`, assert the oldest files are deleted, the
  newest is returned, and exactly `_MAX_REGISTRY_FILES` remain.

### 1.2 `Folder.__sub__` path-boundary false positive
- [src/mjooln/filesystem/folder.py](../src/mjooln/filesystem/folder.py):
  uses `str_self.startswith(str_other)`, so
  `Folder("/a/bc") - Folder("/a/b")` silently returns `"c"` instead of
  raising.
- Fix: implement with `os.path.commonpath` /`os.path.relpath` semantics
  and raise `FolderError` when not a true descendant. Per Decision 7,
  move the logic into an explicit method (e.g.
  `folder.relative_to(other) -> str`) and delete `__sub__`.
- Tests: descendant returns relative path; sibling with shared prefix
  (`/a/bc` vs `/a/b`) raises; identical folders — define and test the
  result (empty string or raise, pick one).

### 1.3 `File.decompress()` ignores detected tool and mangles names
- [src/mjooln/filesystem/file.py](../src/mjooln/filesystem/file.py):
  the method detects the compression extension but calls
  `Compressor.decompress_file(self, new_file)` without `tool=`, so bz2/
  xz fall back to the default tool. The target name is computed with
  `str(self).replace("." + comp_ext, "")` on the full path, which can
  corrupt paths containing the substring in a folder segment.
- Fix: pass `tool=comp_ext`; compute the target by stripping the
  trailing `.{comp_ext}` suffix only (the compression extension must be
  the last extension on a non-encrypted file).
- Full read/write routing is Phase 3; this phase only fixes
  `decompress()` so the pair `compress()`/`decompress()` is honest.
- Tests: `.bz2` and `.xz` files decompress correctly; a file living
  under a folder named e.g. `data.gz.backup/` decompresses to the right
  path.

### 1.4 `Folder.children()` is misnamed
- [src/mjooln/filesystem/folder.py](../src/mjooln/filesystem/folder.py):
  `children()` returns `self.parent.list_folders()` — siblings plus
  itself, not children.
- Fix: delete `children()` (its behavior is `siblings() + [self]`,
  which nobody should need under that name). `list_folders()` already
  covers actual children.
- Check for internal/test usages and migrate them.

### Verification
`make test && make ci-lint && make ci-format && make typecheck`

---

## Phase 2 — Remove legacy Crypt

Do this before compression work: it deletes several legacy read/write
paths in `File` and makes Phase 3 much smaller.

### 2.1 Delete the Crypt module
- Delete [src/mjooln/encryption/crypt.py](../src/mjooln/encryption/crypt.py)
  and [tests/encryption/test_crypt.py](../tests/encryption/test_crypt.py).
- Remove `Crypt` from
  [src/mjooln/encryption/__init__.py](../src/mjooln/encryption/__init__.py)
  and [src/mjooln/__init__.py](../src/mjooln/__init__.py) (imports and
  `__all__`).

### 2.2 Strip legacy paths from `File`
In [src/mjooln/filesystem/file.py](../src/mjooln/filesystem/file.py):
- Remove: `_crypt_key()`, `_resolve_key()`, `_warn_legacy()`,
  `_write_encrypted()`, `_write_compressed_and_encrypted()`,
  `_read_encrypted()`, `_read_compressed_and_encrypted()`, the
  `_salt` class attribute, and every `crypt_key=` parameter on
  `read()`, `write()`, `read_json()`, `write_json()`, `read_yaml()`,
  `write_yaml()`, `encrypt()`, `decrypt()`.
- `is_encrypted` becomes a pure `.mjc` check; fold `_is_cipher` into it
  (keep one property).
- Remove imports of `Crypt`, `ENCRYPTION__SALT`, `ENCRYPTION__DEFAULT`.

### 2.3 Settings and exceptions
- [src/mjooln/core/settings.py](../src/mjooln/core/settings.py): remove
  `ENCRYPTION__SALT` and `ENCRYPTION__DEFAULT` (and their defaults/
  docs). Keep `ENCRYPTION__CIPHER`.
- [src/mjooln/core/exception.py](../src/mjooln/core/exception.py):
  remove `CryptError`; keep `CipherError`. Update exports in core and
  top-level `__init__`.

### 2.4 Docs
- Update [CLAUDE.md](../CLAUDE.md), [README.md](../README.md),
  [src/mjooln/encryption/README.md](../src/mjooln/encryption/README.md),
  [src/mjooln/filesystem/README.md](../src/mjooln/filesystem/README.md):
  no mention of `Crypt`, `.aes`, `crypt_key`, or legacy read support.

### Verification
Full test suite green; `grep -ri "crypt\b\|\.aes\|crypt_key"` over
`src/` and `tests/` returns only `cryptography` (the package name) and
`CipherError` internals.

---

## Phase 3 — Consistent compression routing

Goal: `gz`, `bz2`, and `xz` all round-trip through every `File` path,
including combined compression + encryption.

### 3.1 `Compressor.tool_for_path()`
- Add to [src/mjooln/filesystem/compressor.py](../src/mjooln/filesystem/compressor.py):
  `tool_for_path(path) -> str | None` returning the compression tool
  for the path's trailing compression extension (looking past a
  trailing `.mjc` if present), else `None`. This is the single source
  of truth (Decision 8).

### 3.2 Route all `File` paths through `Compressor`
In [src/mjooln/filesystem/file.py](../src/mjooln/filesystem/file.py):
- `read()`/`write()`: replace direct `gzip.compress`/`gzip.decompress`
  and `gzip.open` (`_read_compressed`, `_write_compressed`) with
  `Compressor` byte/stream methods using `tool_for_path(self)`.
- The encrypted+compressed path (`.mjc` with a compression extension in
  the chain) must use the detected tool, not gzip.
- `compress(tool=FILESYSTEM__DEFAULT_COMPRESSION)`: the tool argument
  drives both the `Compressor` call and the new extension (`.gz`,
  `.bz2`, or `.xz`) — no hard-coded `.gz`.
- Remove the now-unused `import gzip`.

### 3.3 Tests
In [tests/filesystem/test_file.py](../tests/filesystem/test_file.py):
- Parametrize compression round-trips over `gz`/`bz2`/`xz`: plain
  `read`/`write`, `compress()`/`decompress()`, and
  compressed-then-encrypted (`.txt.{ext}.mjc`) with both key and
  password.
- `write_json`/`read_json` through a compressed extension.

### Verification
Full suite green; `grep -n "gzip" src/mjooln/filesystem/file.py` is
empty.

---

## Phase 4 — Remove `Atoms`

- Delete [src/mjooln/core/atoms.py](../src/mjooln/core/atoms.py) and
  [tests/core/test_atoms.py](../tests/core/test_atoms.py); remove
  exports from core and top-level `__init__`.
- Check usages first (e.g. `Folder.atoms()`): plain `list[Atom]` is the
  replacement everywhere.
- Only if a real caller needs it, add conservative `Atom` classmethods
  over `Iterable[Atom]` (e.g. `Atom.unique()` preserving insertion
  order). Do not add speculative helpers.
- Update [CLAUDE.md](../CLAUDE.md), [README.md](../README.md), and
  [src/mjooln/core/README.md](../src/mjooln/core/README.md).

### Verification
Full suite green; no references to `Atoms` outside docs history.

---

## Phase 5 — Small public API additions and operator cleanup

### 5.1 `Atom.is_way()`
- Add `Atom.is_way(value: str) -> bool` (public classmethod over the
  way regex, subclass-aware via `WAY_REGEX`) in
  [src/mjooln/core/atom.py](../src/mjooln/core/atom.py).
- Replace the `Atom._WAY_RE.fullmatch(...)` call in
  [src/mjooln/filesystem/store.py](../src/mjooln/filesystem/store.py)
  with it.
- Tests: valid/invalid ways, and that `Store.make()` (later
  `AtomFolder.make()`) rejects invalid names through the public method.

### 5.2 `Folder.folder(name)`
- Add `Folder.folder(name) -> Folder` as the explicit counterpart of
  `Folder.file(name)` (single segment, mirrors `file()`; `append()` and
  `/` remain for multi-segment joins).

### 5.3 Remove `Folder.__mul__`
- Migrate internal usages of `folder * name` in
  [src/mjooln/filesystem/file.py](../src/mjooln/filesystem/file.py)
  (`rename()`, `move()`, `copy()`) to `folder.file(name)`, then delete
  `__mul__`.
- Keep `__truediv__` as documented plain path join returning `Folder`
  (Decision 7). `__sub__` was already removed in Phase 1.2.

### Verification
Full suite green; no `*` or `-` folder-operator usages in `src/` or
`tests/`.

---

## Phase 6 — Identity rename: `Store` → `AtomFolder`, `.store` → `.atom`

One coherent breaking change. No aliases (Decision 1).

### 6.1 Class and module rename
- Rename class `Store` → `AtomFolder`; rename
  [src/mjooln/filesystem/store.py](../src/mjooln/filesystem/store.py)
  → `atom_folder.py` and
  [tests/filesystem/test_store.py](../tests/filesystem/test_store.py)
  → `test_atom_folder.py`.
- Rename `StoreError` → `AtomFolderError` in
  [src/mjooln/core/exception.py](../src/mjooln/core/exception.py).
- Update all imports/exports (`filesystem/__init__.py`, top-level
  `__init__.py`, `__all__`).
- Method surface is unchanged: `make()`, `get()`, `search()`,
  `unmake()`, `empty()` (identity-preserving), `atom`,
  `is_store()` → rename to `is_atom_folder()`.

### 6.2 Marker and central registry paths
- `_MARKER = ".atom"`; central registry root becomes
  `~/.mjooln/atom/<name>` (adjust the `WORD` constant or replace it
  with two explicit constants — marker name and registry subfolder —
  whichever reads cleaner; both are `"atom"` now).
- No fallback for `.store` markers or `~/.mjooln/store/` entries
  (Decision 1). Existing local test/dev stores must be re-`make()`d by
  hand.

### 6.3 Message and docstring sweep
- Update all error messages, log messages, and docstrings that say
  "store" where they mean the atom-folder concept.
- Update [CLAUDE.md](../CLAUDE.md), [README.md](../README.md),
  [src/mjooln/filesystem/README.md](../src/mjooln/filesystem/README.md),
  and [docs/GIT_STORE.md](GIT_STORE.md) references.

### Verification
Full suite green; `grep -rn "\.store\|Store\b" src/ tests/` returns
nothing (excluding "AtomStore" mentions in docs describing future
work).

---

## Phase 7 — Introduce `AtomFile`

New class in `filesystem` (own module, `atom_file.py`), extending
`File`.

### 7.1 Grammar (Decision 9)
A filename is a valid `AtomFile` iff, in order:
- an optional leading dot (the file may be hidden or not; hiddenness
  is orthogonal to the rest of the grammar);
- the stem (name up to the first `.` after any leading dot) parses as
  an `Atom`;
- optionally **one** data extension, which must come first: matching
  the word/strand grammar (starts with a lowercase letter; lowercase
  letters, digits, and single underscores; no leading/trailing/double
  underscores — `txt`, `json`, `some_ext` are valid). It must not be a
  registered compression or encryption extension (that would make
  parsing ambiguous);
- then optionally **one** registered compression extension (strict:
  `gz`/`bz2`/`xz`) — only allowed if a data extension is present;
- then optionally the encryption extension `mjc`, which must be last —
  only allowed if a data extension is present.

A bare `<atom>` (or hidden `.<atom>`) with no extensions is valid; an
extensionless file can be neither compressed nor encrypted.

Parse deterministically from the end: strip `mjc` if last, then one
compression extension if next; if anything was stripped, exactly one
extension must remain and satisfy the word/strand grammar; otherwise
zero or one such extension may remain.

Canonical forms: `<atom>`, `<atom>.<data>`, `<atom>.<data>.<comp>`,
`<atom>.<data>.mjc`, `<atom>.<data>.<comp>.mjc` — each optionally with
a leading dot.

Rejected: compression or encryption without a data extension
(`<atom>.gz`, `<atom>.mjc`, `<atom>.gz.mjc`), reserved data extension
(`<atom>.gz.gz`, `<atom>.mjc.gz`), two data extensions
(`<atom>.json.txt`), two compression extensions, compression after
encryption (`<atom>.json.mjc.gz`), data extension violating word/strand
grammar (`<atom>.JSON`, `<atom>._txt`, `<atom>.some__ext`), non-atom
stem. Construction of an invalid name raises `FileError` (or a new
`AtomFileError` — decide once, at implementation).

Rationale for the open-but-structured data extension: a future
`AtomStore` can impose requirements on it (whitelists, per-store
policy), while `AtomFile` itself stays policy-free yet fully
predictable.

### 7.2 API
- Properties: `atom` (an `Atom`), `extension` (the data extension, or
  `None` if extensionless — overriding `File.extension` so it reliably
  means the payload type, never `gz`/`mjc`), `compression`
  (`str | None`), `encryption` (`str | None`); `extensions` keeps the
  full chain; `is_hidden` inherited; `is_compressed`/`is_encrypted`
  must agree with the parsed grammar (positional, not scan-anywhere;
  always False when extensionless).
- Classmethods: `AtomFile.matches(name) -> bool` (validity check
  without constructing) and a builder
  `AtomFile.build(folder, atom, data_extension, compression=None,
  encrypted=False)` or similar — keep minimal.
- No folder policy in `AtomFile` (allowed data extensions etc. are a
  future `AtomFolder`/`AtomStore` concern).

### 7.3 Integration
- `Folder.atom_files()` returns `AtomFile` instances (skipping files
  whose full name fails the grammar — note this is stricter than the
  current stub-only check; adjust tests accordingly).
- `AtomFolder` registry internals may stay on plain `File`, but note
  that bare `<atom>` registry files are now valid `AtomFile`s under the
  extensionless rule — no special exclusion is needed.

### 7.4 Tests
New `tests/filesystem/test_atom_file.py`: each canonical form parses
with correct properties (including bare `<atom>` and hidden variants);
each rejected form raises (including compression/encryption without a
data extension, word/strand grammar violations, and reserved-as-data
extensions); `matches()` agrees with the constructor;
`Folder.atom_files()` returns `AtomFile`s and skips near-misses
(`<atom>.gz`, non-atom stems).

### Verification
Full suite green.

---

## Phase 8 — API tiering, docs, release

- Top-level `__all__` and README present the API in tiers:
  - **Primary:** `Atom`, `File`, `Folder`, `AtomFile`, `AtomFolder`.
  - **Support/advanced:** `Cipher`, `MasterKey`, `KeyFile`,
    `Serializer`, `Compressor`, `Toml`, exceptions.
  - `Path` remains exported (it is the base of `File`/`Folder`) but is
    dropped from README examples and documented as internal plumbing.
- Rewrite [CLAUDE.md](../CLAUDE.md) architecture section to match the
  post-refactor reality (no Crypt, no Atoms, `.atom` marker,
  `~/.mjooln/atom/` registry, `AtomFolder`, `AtomFile`).
- Update [CHANGELOG.md](../CHANGELOG.md) with a full breaking-changes
  list; bump version to 0.14.0 in
  [pyproject.toml](../pyproject.toml).

### Final verification
`make test && make ci-lint && make ci-format && make typecheck`, plus a
manual smoke test in a scratch folder: `AtomFolder.make()` → write an
`AtomFile` → `AtomFolder.get()` from elsewhere → `empty()` →
`unmake()`.

---

## Out of scope (do not implement in this refactor)

- **`AtomStore`** — the strict managed collection composed around an
  `AtomFolder`. Introduce only when its rules (AtomFile-only contents,
  `create_file()`/`adopt_file()`/`latest()`/`validate()` semantics) are
  settled.
- Registry auto-repair/relink for moved folders (Decision 6).
- CLI, Trunk/Leaf, remote storage, additional serialization formats.
- Named `Atom` constructors (`from_string()`, `from_epoch()`) — the
  glass-pattern constructor stays as the single entry point.

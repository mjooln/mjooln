# mjooln Functionality Assessment

Date: 2026-08-25

## Executive Assessment

`mjooln` is functionally coherent and already usable at its current level. The strongest parts are the two differentiating ideas: `Atom` as a file-safe, searchable identifier, and atom-backed folder identity as currently represented by `Store`. The encryption layer is also fairly complete after the recent refactor: `Cipher`, `MasterKey`, and `KeyFile` have clear responsibilities, while `Crypt` is correctly framed as legacy support.

The main polishing need is not more feature breadth. It is tightening ownership and separating plain filesystem convenience from atom-backed identity. `Path`, `Folder`, and `File` currently overlap heavily with `pathlib`, `os`, `shutil`, `json`, and compression APIs. Some overlap is acceptable because ease of use is a stated principle, but the overlap should consistently add mjooln-specific policy: atom naming, hidden-file handling, folder identity, compression/encryption routing, or concise read/write ergonomics. Methods that only rename builtins without stronger policy should be removed, made private, or clearly documented as convenience aliases.

The resulting design direction from the follow-up discussion is stronger than making `File` and `Folder` optionally atom-aware everywhere. Keep `Atom`, `File`, and `Folder` as the base layer. Add `AtomFile`, `AtomFolder`, and `AtomStore` as the atom-aware layer. Make `Path` private/internal if it remains useful. Rename the current `Store` concept to `AtomFolder` for the most part, then reserve `AtomStore` for a later, stricter managed collection built around an `AtomFolder` rather than inherited from it.

Current focused tests for core, filesystem, store, serializer, cipher, and keyfile pass (`277 passed, 1 skipped`). That means the module is not broadly broken, but a few polish issues are currently outside test coverage.

## Module Structure

The high-level module split should stay:

- `core`: identifiers, settings, exceptions, minimal TOML.
- `filesystem`: local file/folder abstractions plus serialization/compression orchestration.
- `encryption`: cryptographic primitives and key management.

This split matches the stated principles. The important change is to make each layer less leaky and to clarify the object model:

- `core` should remain independent of filesystem workflows except for settings file loading.
- `filesystem` should expose plain `File`/`Folder` convenience plus atom-backed `AtomFile`/`AtomFolder` identity.
- `encryption` should not know about file naming or folder traversal.

Recommended long-term shape:

- `Atom`: file-safe, searchable identifier and lightweight helper owner for simple atom iterable operations.
- `File`: ordinary file convenience wrapper.
- `Folder`: ordinary folder convenience wrapper.
- `AtomFile`: a file whose filename has exactly one data extension, optional compression extension, and optional encryption extension.
- `AtomFolder`: a folder with atom identity, marker/config subdirectory, registry/search behavior, and optional loose policy for contained files.
- `AtomStore`: a future strict managed collection that owns or wraps an `AtomFolder` and enforces `AtomFile`-oriented rules.
- `Path`: private/internal helper if needed, not a main public concept.

## Public API Surface

The top-level package currently exports nearly everything. That is convenient, but it makes helper classes look equally central. After the refactor, the public API should make the identity model obvious:

- Primary user API now/soon: `Atom`, `File`, `Folder`, `AtomFile`, `AtomFolder`.
- Future managed-container API: `AtomStore`, once it has stricter store-specific behavior.
- Advanced/support API: `Cipher`, `MasterKey`, `KeyFile`, `Serializer`, `Compressor`, `Toml`.
- Legacy/internal API: `Crypt`, low-level exception classes, settings helpers, private path utilities.

This does not require removing imports immediately, but docs should emphasize the primary API. `Crypt` should remain importable for old `.aes` files, but it should not be presented as a normal user choice. During the transition, the current `Store` should either be renamed to `AtomFolder` or explicitly described as the old name for `AtomFolder`. The later strict `AtomStore` should be introduced only when its rules are clear enough to deserve a separate API.

## Class-Level Findings

### `Atom`

`Atom` is one of the most complete classes. It has a strong reason to exist, a clear serialization contract, immutable state, useful scanners, and good tests. Keeping it as a non-`str` value object is the right choice because chronological ordering differs from lexical string ordering for shortened timestamps.

Recommended polish:

- Keep the constructor flexibility, but consider adding explicit constructors such as `Atom.from_string()` or `Atom.from_epoch()` for users who prefer discoverability over positional inference.
- Keep `way`, `time`, `space`, `timestr`, `strands`, and `words`.
- Keep subclass hooks only if richer atom subclasses are still a real design goal. Otherwise, they are advanced surface area that could be deferred.
- Review stale test/doc comments that still imply `Atom` inherits from `str`.

### `Atoms`

`Atoms` is currently very thin over `list[Atom]`. With the emerging model of `Atom`, `File`, `Folder` as the base layer and `AtomFile`, `AtomFolder`, `AtomStore` as the atom-aware layer, `Atoms` no longer has a strong conceptual slot. Simple in-memory collection behavior can live as `Atom` classmethods over `Iterable[Atom]`, while persistent or policy-aware atom collection behavior belongs on `AtomStore`.

Recommended polish:

- Remove or deprecate `Atoms` unless a compelling in-memory collection responsibility appears.
- Add small `Atom` classmethods for ordinary iterable use if needed, such as `Atom.unique(atoms)`, `Atom.latest(atoms)`, `Atom.earliest(atoms)`, or `Atom.group_by_way(atoms)`.
- Keep these helpers conservative. `Atom` can support normal list usage through equality, hashing, ordering, and a few iterable helpers, but advanced querying, persistence, validation, extension policy, and latest-per-way file lookup should live on `AtomStore`.
- If `Atoms` is kept temporarily, fix `unique()` to preserve insertion order and either make slicing return `Atoms` or document that it intentionally behaves like a plain list.

### `Toml`

`Toml` is acceptable as a tiny internal dependency-free writer, mainly because settings and key files need TOML output without adding a package. It should not become a general TOML library.

Recommended polish:

- Document it as minimal and internal-ish.
- Add tests for nested tables, lists, booleans, bytes/string handling through settings/keyfile use cases.
- Avoid expanding it beyond the shapes mjooln itself writes.

### `Path`

`Path` is the most questionable abstraction because it is a `str` subclass that reimplements a subset of `pathlib.Path`. It does add a few useful policies: absolute normalization, glass construction, UTC timestamp helpers, and easy conversion to `File`/`Folder`. But many methods are direct wrappers around `os.path`/`os`.

Recommended polish:

- Remove `Path` from the public conceptual API. Python already has `pathlib.Path`; mjooln should not compete there unless it adds atom identity semantics.
- Keep a private/internal path helper only where it simplifies implementation of `File`, `Folder`, `AtomFile`, and `AtomFolder`.
- Move any user-facing path convenience that is still valuable onto `File` or `Folder` directly.
- If a private helper stays, keep it small: normalization, `home()`, `parent`, `name`, existence checks, UTC timestamp helpers, and `size()` are enough.

### `Folder`

`Folder` has useful domain value: hidden-entry policy, recursive traversal, atom file discovery, temporary folders, and bulk encrypt/decrypt. It also has several convenience methods and operators that make the API harder to predict.

Recommended polish:

- Keep `create()`, `empty()`, `list()`, `list_files()`, `list_folders()`, `walk()`, `files()`, `folders()`, `atom_files()`, `atoms()`, `encrypt()`, and `decrypt()`.
- Keep `file(name)` as the explicit way to produce a `File`.
- Reconsider custom operators. `folder / "name"` returns `Folder`, while `folder * "name"` returns `File`. This is compact but surprising, especially because `/` in `pathlib` returns a path that may be either file or folder. Prefer explicit methods, or make `/` a clearly documented plain path join with no atom semantics.
- Remove or rename unclear helpers: `children()` currently returns sibling folders plus itself from the parent, not children of the folder itself.
- Fix `Folder.__sub__`: it uses string prefix checks, so path-boundary false positives are possible. Use `os.path.relpath()` plus `commonpath()` semantics instead.
- Make hidden-entry policy consistent across `list()`, `walk()`, `count()`, and `disk_usage()`.

### `File`

`File` should remain a plain convenience wrapper for ordinary files. It is useful, but currently overloaded: it owns path metadata, read/write, JSON/YAML serialization, line iteration, checksums, copy/move/rename, compression, encryption, and extension-chain interpretation. The class can remain the ergonomic facade for non-atom files, but atom-specific filename rules should move to `AtomFile`.

Recommended polish:

- Keep `read()`, `write()`, `read_json()`, `write_json()`, `read_yaml()`, `write_yaml()`, `checksum()`, `copy()`, `move()`, `rename()`, `delete()`, `compress()`, `decompress()`, `encrypt()`, and `decrypt()`.
- Move compression/encryption routing into small private helpers or a simple pipeline based on the extension chain.
- Align `File` with `Compressor`: `Compressor` supports `gz`, `bz2`, and `xz`, and `File.is_compressed` recognizes them, but `File.read()`, `File.write()`, and some encrypted/compressed paths hard-code `gzip`. A runtime check confirmed that a `.bz2` file produced by `Compressor.compress_file(..., tool="bz2")` is recognized as compressed but fails in `File.read()` with `BadGzipFile`.
- Fix `decompress()` to pass the detected compression tool to `Compressor.decompress_file()`. It currently detects the extension but still uses the default compression setting.
- Avoid making arbitrary `File` objects half atom-aware. Plain `File` may expose a conservative helper such as `as_atom_file()` or `has_atom_name()`, but guaranteed atom behavior belongs on `AtomFile`.
- Consider whether `stub` belongs on plain `File` at all. If it stays, it should not imply atom semantics. `my.data.json.gz` currently stubs to `my`, which may be too aggressive for ordinary filenames.
- Add overwrite controls for `compress()`, `decompress()`, `encrypt()`, and `decrypt()` consistently. Some operations warn or replace; others do not expose the same policy.
- Keep `crypt_key` only as a deprecated alias until legacy `.aes` support is intentionally removed.

### `AtomFile`

`AtomFile` should be introduced as the strict identity-bearing file type. It should represent only filenames whose stem is an `Atom` and whose extension chain follows mjooln's canonical file grammar.

Recommended design:

- Enforce exactly one data extension such as `md`, `txt`, `json`, `yaml`, `csv`, or another configured payload type.
- Allow at most one compression extension after the data extension: `gz`, `bz2`, or `xz`.
- Allow at most one encryption extension after that: currently `mjc`.
- Allow these canonical forms: `<atom>.<data_ext>`, `<atom>.<data_ext>.<compression_ext>`, `<atom>.<data_ext>.<encryption_ext>`, and `<atom>.<data_ext>.<compression_ext>.<encryption_ext>`.
- Reject ambiguous forms such as `<atom>.gz`, `<atom>.mjc`, `<atom>.json.txt`, `<atom>.json.gz.bz2`, or non-atom stems.
- Expose parsed properties: `atom`, `data_extension`, `compression`, `encryption`, and perhaps `is_compressed`/`is_encrypted` inherited or specialized from `File`.
- Keep folder policy out of `AtomFile`. A structurally valid `AtomFile` may still be rejected by an `AtomFolder` if its data extension is not allowed there.

### `Serializer`

`Serializer` is small and useful, but it mixes general JSON helpers with mjooln-specific flattening using the strand separator.

Recommended polish:

- Keep JSON/YAML helpers if `File` remains the main user facade.
- Consider renaming `dumps()`/`loads()` to `json_dumps()`/`json_loads()` as the primary names, because generic names imply broader serialization.
- Add collision behavior tests for `from_flat()` when both `a` and `a__b` appear.

### `Compressor`

`Compressor` has a clear role and should stay. The problem is integration, not the class itself.

Recommended polish:

- Add `tool_for_path(path)` or `tool_for_extension(ext)`.
- Make `File` use `Compressor` everywhere instead of importing and calling `gzip` directly.
- Decide whether default compression means only new compression output, or also fallback behavior when reading extensionless compressed data. For normal file paths, extension should win.

### `AtomFolder` and `AtomStore`

The current `Store` is one of the core differentiators, but its long-term name and role should change. The current behavior is really an atom-backed folder: a folder identity independent of path, discoverable by name, with a marker/config subdirectory. That should become `AtomFolder`.

There is a separate future concept that deserves the mechanical name `AtomStore`: a strict managed collection whose contents are expected to be `AtomFile` objects and whose API is store-shaped rather than folder-shaped. `AtomStore` should not inherit from `AtomFolder`, because that would expose loose folder methods that conflict with strict store invariants. It should use composition: an `AtomStore` owns or wraps an `AtomFolder` for identity, registry, and configuration, while exposing only methods that preserve store rules.

Recommended polish:

- Rename the current `Store` implementation to `AtomFolder`, or keep `Store` temporarily as a compatibility alias while the rename settles.
- Keep the current atom-folder behavior: `make()`, `get()`, `search()`, identity marker, central registry, `unmake()`, `empty()` preserving identity, and `atom`.
- Add folder-level configuration in the marker subdirectory. Initial useful policy: allowed data extensions for contained `AtomFile` objects, but this policy may remain advisory or loose for `AtomFolder`.
- Add explicit adoption/import methods that take ordinary files/folders and give them atom identity, such as `adopt_file(path, way=..., ext=...)`, `copy_file(path, way=...)`, `new_file(way, ext=...)`, or similarly named methods.
- Have atom-aware folder listing methods return `AtomFile` objects when they are listing managed atom files.
- Introduce the future strict `AtomStore` later as a composed object, for example `AtomStore(folder: AtomFolder)`, `AtomStore.make(path)`, or `AtomStore.open(name)`.
- Avoid `AtomStore(AtomFolder)` inheritance. A strict store should not automatically expose generic folder operations such as arbitrary `file()`, `list()`, or `walk()` if those operations can bypass store invariants.
- Give `AtomStore` store-specific methods such as `create_file()`, `adopt_file()`, `get(atom)`, `find(way=...)`, `latest(way=...)`, `files()`, `validate()`, and `repair()`.
- Make generic escape hatches explicit, such as `store.folder`, so bypassing store rules is visible in calling code.
- Fix `_latest_atom_file()`: it calls `fi.remove()`, but `File` exposes `delete()`, not `remove()`. This likely only appears once registry files exceed `_MAX_REGISTRY_FILES`, which is why normal tests pass.
- Decide whether central registry entries should be repaired when a store moves. The current registry validates identity strongly but does not offer an explicit repair/relink operation.
- Add an explicit `AtomFolder.repair()` or `AtomFolder.relink()` only if moved folders are expected. Otherwise, keep failure strict and document it.
- Consider whether store names should be exactly Atom ways. If yes, reuse a public validation method instead of reaching into `Atom._WAY_RE` from `Store.make()`.

### `Cipher`, `MasterKey`, `KeyFile`, `Crypt`, `hardware`

The encryption split is good. `Cipher` handles envelopes, `MasterKey` adds identity, `KeyFile` handles encrypted-at-rest key storage, and `hardware` isolates FIDO2 integration. `Crypt` is correctly deprecated.

Recommended polish:

- Keep this structure.
- Keep optional dependencies and install-hint errors.
- Keep `Crypt` only for legacy `.aes` read/decrypt paths. Do not build new features on it.
- Consider adding one higher-level file-facing adapter in `filesystem` so `File` does not need to know mode-specific details of `Cipher`, `MasterKey`, password encryption, and legacy `Crypt`.

## Recommended Changes Before New Feature Levels

1. Tighten `File` compression routing so extension recognition, read/write, compress/decompress, and encrypted/compressed combinations all use `Compressor` consistently.
2. Simplify or document `Folder` operators. Prefer explicit `folder.file("x")` and `folder.append("x")`/`folder.folder("x")` over surprising `*` and always-folder `/` behavior.
3. Fix small correctness issues before or during the identity refactor: current store registry trimming using `File.delete()`, `Folder.__sub__` path-boundary handling, and `Folder.children()` naming/behavior. If `Atoms` remains temporarily, also fix ordered `Atoms.unique()`.
4. Reduce the apparent public API by documenting primary versus support versus legacy classes.
5. Make tests cover the advertised edges: `bz2`/`xz` through `File`, registry trimming, path-relative false positives, any replacement `Atom` iterable helpers, and serializer flat-key collisions.

## Minimal Added Functionality

Keep additions brief and tied to current functionality:

- `Folder.folder(name)` as an explicit counterpart to `Folder.file(name)`, if `/` is removed or de-emphasized.
- `Compressor.tool_for_path()` so compression behavior has one source of truth.
- `Atom.validate_way(value)` or `Atom.is_way(value)` so `AtomFolder`/`AtomStore` implementation code does not use private regex attributes.
- Optional `AtomFolder.repair()` only if moved-folder recovery is a supported workflow.
- Future `AtomStore` as a strict composed wrapper around `AtomFolder`, only once the AtomFile-only rules and store-specific methods are ready.

## Things Not Worth Adding Yet

- A broad CLI, GUI, remote storage layer, blob store, or `Trunk` abstraction should wait until the current filesystem layer and the `AtomFile`/`AtomFolder`/`AtomStore` split are more predictable. `Trunk`/`Leaf` can remain reserved vocabulary, but the current naming should stay mechanical until the behavior earns a metaphor.
- More serialization formats should wait. JSON/YAML/TOML are enough for the current project level.
- More collection types should wait. Simple atom-list behavior should be handled by `list[Atom]` plus small `Atom` helpers, while advanced collection behavior should wait for `AtomStore`.

## Bottom Line

The project is complete enough for its current level, but not yet polished enough to build the next level on top without carrying confusing API surface forward. Preserve the differentiators (`Atom`, atom-backed folder identity, `File`/`Folder` convenience, modern encryption), then make the filesystem layer stricter, smaller, and more internally consistent around the mechanical naming ladder: `Atom`, `File`, `Folder`, then `AtomFile`, `AtomFolder`, `AtomStore`.
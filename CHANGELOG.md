# CHANGELOG

## [Unreleased]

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
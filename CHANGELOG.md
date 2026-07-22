# CHANGELOG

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
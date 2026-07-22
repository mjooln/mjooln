# CHANGELOG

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
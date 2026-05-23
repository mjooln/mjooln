---
name: pre-publish
description: >
  Pre-publish checklist for mjooln. Use when preparing a release:
  checks tests, version, readme, exports, dependencies, and lint.
---

Run the following pre-publish checks for the mjooln package and report
findings for each step. Fix issues where possible; flag anything that
needs manual review.

## 1. Tests

Run the full test suite and report pass/fail count:

```
uv run pytest tests/ -q
```

All tests must pass before publishing.

## 2. Version

- Check `version` in `pyproject.toml`
- Confirm it is bumped relative to the previously published version
- Semver convention: patch for fixes, minor for new features, major for
  breaking changes

## 3. Public API exports

Verify that `src/mjooln/__init__.py` exports everything a user would
expect at the top level. Cross-check against the modules:
- `primitives/`: Word, Strand, Way, Identity, Zulu
- `atom/`: Atom, Atoms
- `filesystem/`: Path, Folder, File, Serializer
- `encryption/`: Crypt
- `trunk/`: Trunk, TrunkError

Flag anything exported that no longer exists, or anything missing that
should be there.

## 4. Optional dependencies

Confirm that `cryptography` and `pyyaml` are listed under
`[project.optional-dependencies]` only (not in `dependencies`).
Confirm the guard functions in `crypt.py` and `serializer.py` raise
a helpful `ImportError` if the package is not installed.

## 5. README

Read `README.md` and check:
- Description matches current functionality
- Install instructions are correct (including optional extras)
- Any code examples are still valid given the current API
- No references to removed methods (e.g. `from_seed`, `is_seed`,
  `write_yaml` as removed, `Fiber`)

Flag outdated sections for manual review.

## 6. Lint and format

Run ruff check and format check:

```
uv run ruff check src/ tests/
uv run ruff format --check src/ tests/
```

Report any violations. Auto-fix lint issues if safe to do so.

## 7. pyproject.toml sanity

Confirm:
- `requires-python` is `>=3.11`
- `license` is `Apache-2.0`
- `classifiers` includes the Apache license classifier
- `[project.urls]` has a repository link
- No stale keywords

## 8. Logging

Scan all source files under `src/mjooln/` and verify:
- Debug logging is present at meaningful points (class init, key
  operations, error paths) — not absent, not excessive
- Log messages are short and clear; structured data goes in the `extra`
  kwarg, but including a variable inline in the message string is fine
  when it aids readability (e.g. `log.debug(f"Loading {path}")`)
- No `print()` statements used for diagnostic output
- No log calls inside tight loops that would flood output at DEBUG level

Flag any module that has no logging where it would be expected, and any
module that logs excessively.

## 9. Inline documentation

Scan all public classes, methods, and functions in `src/mjooln/` and
verify that each has a docstring. The bar is:
- Short and clear — one sentence is enough for obvious cases
- Describes what the thing does, not how it does it
- Parameters and return values documented when non-obvious
- No wall-of-text docstrings; trim where they are longer than needed

Flag anything that is missing a docstring or has a docstring that is
misleading, outdated, or excessively long.

## 10. Summary

Provide a short pass/fail summary table for all checks, and list
any items requiring manual action before publishing.

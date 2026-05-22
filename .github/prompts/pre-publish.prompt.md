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

## 8. Summary

Provide a short pass/fail summary table for all checks, and list
any items requiring manual action before publishing.

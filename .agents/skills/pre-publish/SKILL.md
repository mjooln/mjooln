---
name: pre-publish
description: >
  Pre-publish checklist for mjooln. Use when preparing a release or when
  the user asks for pre-publish checks: tests, version, readme, exports,
  dependencies, lint, logging, and docstrings.
allowed-tools: Bash(git add *), Bash(git commit *)
---

Run the following pre-publish checks for the mjooln package and report
findings for each step. Fix issues where possible; flag anything that
needs manual review.

## 1. Tests and CI

CI (`.github/workflows/ci.yml`) runs lint, format, typecheck, the tests on
Python 3.11-3.14 and the end-to-end example on every PR, and the release
workflow tests the built wheel again. Check that CI is green on `main`
(`gh run list --branch main --limit 1`), and run the suite locally once:

```
uv run pytest tests/ -q
```

Tests that need the optional packages (`cryptography`, `fido2`, `pyyaml`)
run in the dev environment (`make sync`); hardware tests must not require
a physical key. Flag any syntax or stdlib use newer than 3.11.

## 2. Version and changelog

- Check `version` in `pyproject.toml`
- Confirm it is bumped relative to the previously published version
- Semver convention: patch for fixes, minor for new features, major for
  breaking changes (while at 0.x, breaking changes bump the minor)
- `CHANGELOG.md`: the `[Unreleased]` entries are moved under a heading for
  the new version, and the version matches `pyproject.toml`
- `uv.lock` has the new version too (`uv lock`)

## 3. Public API exports

Verify that `src/mjooln/__init__.py` exports everything a user would
expect at the top level, and that `__all__` matches the imports.
Cross-check against the modules:
- `core/`: Atom, Toml, and the exception hierarchy (`MjoolnException`,
  `CipherError`, `AtomError`, `PathError`, `FolderError`, `FileError`,
  `AtomFolderError`, `StoreError`)
- `filesystem/`: Path, Folder, File, AtomFile, AtomFolder, Serializer,
  Compressor
- `encryption/`: Cipher, MasterKey, KeyFile
- `store/`: Store

Check that each new exception class in `core/exception.py` is exported
and covered by `tests/core/test_exception.py`. Flag anything exported
that no longer exists, or anything missing that should be there.

## 4. Optional dependencies

Confirm that the third-party packages (`cryptography`, `fido2`,
`pyyaml`) are listed under `[project.optional-dependencies]` only (not in
`dependencies`), that `all` covers every extra, and that the dev
dependency group includes them for testing.

Confirm the guards raise a helpful install hint if the package is
missing, and that `import mjooln` works without any extra installed:
- `_require_cryptography()` in `encryption/cipher.py` (raises
  `CipherError`)
- `_require_fido2()` in `encryption/hardware.py`
- `_require_yaml()` in `filesystem/serializer.py` (raises `ImportError`)

## 5. README

Read `README.md` and check:
- Description matches current functionality
- Install instructions are correct (including optional extras)
- Any code examples are still valid given the current API (run them
  where practical)
- No references to removed or renamed APIs
- The module list matches `src/mjooln/` and links to existing module
  READMEs; those READMEs and `AGENTS.md` still match the code
- Links to `docs/` files point at files that exist

Flag outdated sections for manual review.

## 6. pyproject.toml sanity

Confirm:
- `requires-python` is `>=3.11`, and the Python classifiers cover
  3.11-3.14 as tested in CI
- `license` is `Apache-2.0`
- `classifiers` includes the Apache license classifier
- `[project.urls]` has a repository link
- No stale keywords (e.g. ones for features that no longer exist)
- `py.typed` is present in `src/mjooln/`
- `uv build` succeeds and the sdist/wheel contain `py.typed` and the
  `README.md`

## 7. Logging

Scan all source files under `src/mjooln/` and verify:
- Debug logging is present at meaningful points (class init, key
  operations, error paths) — not absent, not excessive
- Log messages are short and clear; structured data goes in the `extra`
  kwarg, but including a variable inline in the message string is fine
  when it aids readability (e.g. `log.debug(f"Loading {path}")`)
- Modules use `logging.getLogger(__name__)` (or a class-level logger),
  never the root logger or `logging.basicConfig`
- No `print()` statements used for diagnostic output (the touch prompt
  in `encryption/hardware.py` is intentional user interaction)
- No log calls inside tight loops that would flood output at DEBUG level
- No secrets (keys, passwords, decrypted content) in log messages

Flag any module that has no logging where it would be expected, and any
module that logs excessively.

## 8. Inline documentation

Scan all public classes, methods, and functions in `src/mjooln/` and
verify that each has a docstring. The bar is:
- Short and clear — one sentence is enough for obvious cases
- Describes what the thing does, not how it does it
- Parameters and return values documented when non-obvious
- No wall-of-text docstrings; trim where they are longer than needed

Flag anything that is missing a docstring or has a docstring that is
misleading, outdated, or excessively long.

## 9. Agent files

Confirm that the built sdist and wheel contain no agent files
(`AGENTS.md`, `CLAUDE.md`, `.agents/`, `.claude/`); `pyproject.toml`
excludes them. If the `agent-file-audit` skill is available (user level),
run it and report its findings.

## 10. Summary

Provide a short pass/fail summary table for all checks, and list
any items requiring manual action before publishing.

## 11. Commit the fixes

Only when the checks above changed files, and only after the tests and
`make ci-lint`, `make ci-format` and `make typecheck` pass on the final
state. Committing is pre-approved here, within these
limits:

- Stage explicit file paths, never `git add -A` or `git add .`, and review
  `git diff --staged` first. Do not stage anything unrelated to the
  fixes, secrets or generated files.
- One commit with a short imperative message in the style of `git log`
  (for example `Prepare 0.18.0`).
- Never push, amend, rebase, reset, force, tag, or use `--no-verify`.
- Leave anything flagged for manual review uncommitted and in the report.
- If verification fails, fix it first. Never commit a failing state.

## 12. Release (after this checklist)

The release itself is not part of this skill. For the record:

1. The version bump and changelog go to `main` in a PR, approved by the
   maintainer.
2. The merge commit on `main` is tagged `vX.Y.Z` and the tag pushed.
3. The Release workflow (`.github/workflows/release.yml`) builds and
   tests, waits for the maintainer's approval in the `release`
   environment, publishes to PyPI with trusted publishing, and installs
   the new version from PyPI to check it.

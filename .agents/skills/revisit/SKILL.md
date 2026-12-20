---
name: revisit
description: Periodic review of deliberately deferred design decisions and recurring maintenance (encryption hardening). Use when the user asks to "revisit", check the watch list, see what is due, or review whether deferred refactors (AtomFile/AtomFolder/registry, Atom formats, exception structure, AtomStore) are now justified by actual usage.
---

# Revisit

Design decisions deferred until usage proves them necessary, plus recurring maintenance. Each item has a `Last reviewed` date and a `Cadence` or trigger. Review state lives in this file so it is versioned with the repo and works with any agent.

## How to run

1. Compare today's date with each item's `Last reviewed` and `Cadence`. List what is due.
2. For decision items, check the triggers against the current code and recent work, then report: triggered, not triggered, or unclear (with evidence). Do not refactor unless asked.
3. For items marked `Escalate`, do not perform the work. Report that it is due and tell the user to run it with a state-of-the-art model.
4. After a review the user confirms, update `Last reviewed`, add findings, remove resolved items, add new deferrals.

## Watch list

### AtomFile / AtomFolder / registry

Last reviewed: never (added 2026-10-11). Trigger-based, no fixed cadence.

Current state: `AtomFolder._latest_atom_file` (`src/mjooln/filesystem/atom_folder.py`) picks the latest atom file without side effects; old records are trimmed on write by `_trim`, with retention chosen by the overridable `_prune` (default: newest ten per kind). Local `.atom` holds identity and config; the central registry holds only `.path` files. Registry lifecycle (repair, moved folders, collision detection) lives in `AtomFolder._get_atom`. `AtomFile` is only a validated atom name. Kept this way on purpose until AtomStore gives real usage experience.

Triggers to refactor:

- Store needs to keep full history: override `_prune`, or make retention configurable.
- Concurrent writes make trimming racy (two writers pruning the same registry).
- A second consumer needs "latest atom file in a folder". Extract `AtomFile` classmethods (pick one or many from a folder).
- Registry logic grows beyond `AtomFolder`. Extract a separate registry class with `AtomFolder` as a client.

Check: grep for callers of `_latest_atom_file` and `atom_files()`, and whether the store touches the registry or `.atom` mechanics.

### Atom time and space formats

Last reviewed: never (added 2026-10-11). Trigger-based, no fixed cadence.

Current state (`src/mjooln/core/atom.py`): the default space is a full UUID4 (uppercase, underscores for hyphens). Space, time and way grammar are overridable by subclass via `SPACE_REGEX` / `TIME_REGEX` / `WAY_REGEX` and the `_default_space`, `_coerce_*` hooks. Time has one fixed family of formats (`TIME_FORMATS`: microsecond, second and date-only precision, always UTC). Undecided whether to open this up further or keep it closed for now.

Questions to answer from real usage:

- Does anyone (store, user code) subclass `Atom` to change the space? If so, is the hook surface enough, or does it need a first-class option?
- Is a non-default time format (e.g. different precision or timezone handling) actually needed, or are the three precisions enough? Time is the riskier one to open: it determines sort order and string matching in `Atom.find`.
- Does the store depend on the default space being a UUID (uniqueness guarantee)? Custom spaces may weaken that.
- Are the subclass hooks used in tests or code anywhere, or only exist speculatively? Unused flexibility is a candidate for removal or for freezing as-is.

Check: grep for `Atom)` subclasses, `SPACE_REGEX`, `TIME_REGEX`, `_default_space`, `_coerce_` outside `atom.py`.

### Exception structure

Last reviewed: never (added 2026-10-11). Trigger-based, no fixed cadence.

Current state (`src/mjooln/core/exception.py`): all exceptions inherit `MjoolnException` and the closest builtin. `CipherError`/`AtomError` are `ValueError`; `PathError`/`FolderError`/`FileError`/`AtomFolderError`/`AtomStoreError` are `OSError`. Each module has a single error class, and `AtomStoreError` is already used for several different failures (not a store, invalid config, invalid extension or compression). Undecided whether this per-class choice of builtin base, and one class per module, is the right long-term shape.

Questions to answer from real usage:

- Do callers catch by builtin base (`OSError`, `ValueError`) or by `MjoolnException`? If never by builtin, the dual inheritance is speculative.
- Is an `OSError` base misleading for errors that are not I/O (policy violations, wrong extension, store/folder identity mismatch)?
- Does the exception count (one per class) justify a flatter or more grouped hierarchy once `AtomStore` exists?
- Does a module need subtypes so callers can tell failures apart without matching message text? For example `AtomStoreError` as the base, with `AtomStoreValidationError` (bad config, atom already stored, several files under one atom) as a subclass, and likely a validation family for the layout checks too. Candidates to split off are failures a caller would handle differently: invalid input vs. not a store vs. I/O failure. A validation subtype is naturally a `ValueError` rather than an `OSError`, which raises the base-class question above.
- Is there a shared validation base across modules (`AtomError`, `CipherError` and the store ones), or does each module keep its own?

Check: grep for `except` clauses on `MjoolnException` and its subclasses in `src/` and `tests/`, read `core/exception.py`, and look at which `raise AtomStoreError(...)` sites tests assert on with `match=` (a sign that the message is doing the job of a type).

### Empty bare atom rule

Last reviewed: never (added 2026-10-11). Trigger-based, no fixed cadence.

Current state: the rule "an `AtomFile` with no extension has no contents (hidden or not); an extension means content, and says how to handle it" is documentation only. Nothing in `AtomFile` or `File` enforces it. The rule exists so that bare atom files can later act as markers, for example to trigger jobs. Registry files carry the `.path` extension to follow it.

Triggers to enforce it in code:

- Anything starts consuming bare atom files as triggers or markers.
- A bare atom file with content is found in real use or a test, which means the rule is being broken silently.
- `AtomFile` gets its own write path (for example through `AtomStore`), so one check covers it without overriding every `File.write*` method.

Check: grep for writes to `AtomFile` or `AtomFile.build(...)` results without a data extension, and for any code reading a bare atom file's contents.

### AtomStore layout and file rules

Last reviewed: never (added 2026-12-20). Trigger-based, no fixed cadence.

Current state (`src/mjooln/store/atom_store.py`): a file store. Files sit at `<time folders down to depth>/<strands>/<atom>[.<ext>...]`; the atom alone identifies a file, extensions are kept but mean nothing to the store. Config is JSON (`version`, `depth`), fixed at `make()`. Iteration walks every time folder in order, with no index and no time range. `get` takes a target folder only (files keep their names). `remove` deletes every file under the atom and prunes empty folders. Several files under one atom are tolerated on disk; `get` raises unless `multiple=True`.

Triggers to refactor:

- Callers need part of the timeline (`first`/`last`/range): add time navigation (see `docs/PLAN_ATOMSTORE_LAYOUT.md`).
- Iterating a large store is slow, or the same folders are walked repeatedly: consider an index, or walking only a time range.
- Someone needs to change depth on an existing store: a relayout tool, never a silent move.
- Several files per atom turn out to be common (not a mistake): give it a first-class shape (e.g. metadata files in a hidden folder, D19) instead of `multiple=True`.
- Callers want to `get` to a full file path, or overwrite on `get`.
- Concurrent writers to one store: `add` checks for the atom, then writes, which is racy across processes.

Check: grep for `multiple=True`, `_walk`, `_leaf`, and for callers that filter `list(store)` by time.

### Encryption hardening

Last reviewed: 2026-10-10 (v0.17.0 hardening: scrypt parameter caps, atomic key file writes, malformed input handling, hardware `uv` field). Cadence: every 3 months, or sooner when `cryptography` or `fido2` publish a security advisory or major release. Escalate: this needs a state-of-the-art model.

Scope: `src/mjooln/encryption/` (`cipher.py`, `keyfile.py`, `hardware.py`) and the `File`/`Folder` encrypt paths that use it.

If due, only report it and recommend a dedicated hardening session with the strongest available model. That session should start fresh: a full independent security review of the scope, without a checklist or the previous findings, so it is not anchored to what was found before. Previous hardening is visible in the git history and `CHANGELOG.md` if needed afterwards, e.g. to confirm earlier fixes have not regressed.

### Principle

Some inelegant mechanics at the bottom are acceptable. Prefer landing the store and learning from usage over abstracting early.

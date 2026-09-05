# Assessment of REVIEW_OPUS.md

Date: 2026-09-05
Reviewer: Fable (assessment of the Opus review, verified against source)

## Overall Verdict

The review is accurate, well-grounded, and its central thesis is correct:
the project's differentiators are `Atom` and atom-backed folder identity,
and the polishing need is separation of concerns and internal consistency,
not feature breadth. I verified every concrete bug claim against the
current source, and **all of them are real**. The proposed
`Atom`/`File`/`Folder` → `AtomFile`/`AtomFolder`/`AtomStore` ladder is a
sound direction, with a few caveats noted below.

## Verification of Factual Claims

Each claim was checked against the code, not taken on trust:

| Claim | Status | Evidence |
|---|---|---|
| `File.read()`/`write()` hard-code gzip | **Confirmed** | [file.py](../src/mjooln/filesystem/file.py#L302) (`gzip.compress`), [file.py](../src/mjooln/filesystem/file.py#L405) (`gzip.decompress`), and all `_read_compressed*`/`_write_compressed*` helpers use `gzip.open`. A `.bz2`/`.xz` file is recognized by `is_compressed` but fails to read. |
| `decompress()` ignores detected tool | **Confirmed** | [file.py](../src/mjooln/filesystem/file.py#L581-L594): the loop finds `comp_ext` but `Compressor.decompress_file(self, new_file)` is called without `tool=`, falling back to `FILESYSTEM__DEFAULT_COMPRESSION`. |
| `_latest_atom_file()` calls nonexistent `fi.remove()` | **Confirmed** | [store.py](../src/mjooln/filesystem/store.py#L68). `File` exposes `delete()`; neither `File` nor `Path` defines `remove()`. This is an `AttributeError` waiting for the first registry to exceed `_MAX_REGISTRY_FILES` (10). Untested code path. |
| `Folder.__sub__` path-boundary false positive | **Confirmed** | [folder.py](../src/mjooln/filesystem/folder.py#L74): `"/a/bc".startswith("/a/b")` is true, so `Folder("/a/bc") - Folder("/a/b")` silently returns `"c"` instead of raising. `os.path.relpath` + `commonpath` is the right fix. |
| `Folder.children()` returns siblings + self | **Confirmed** | [folder.py](../src/mjooln/filesystem/folder.py#L128-L130): `return self.parent.list_folders()`. The name is actively misleading; it is `siblings()` plus itself. |
| `Atoms.unique()` loses order | **Confirmed** | [atoms.py](../src/mjooln/core/atoms.py#L49): `type(self)(list(set(self._atoms)))`. Since `Atom` orders by `(time, way, space)`, a `set` round-trip scrambles insertion order arbitrarily. |
| `Store.make()` reaches into `Atom._WAY_RE` | **Confirmed** | [store.py](../src/mjooln/filesystem/store.py#L155). A public `Atom.is_way()` is the right replacement. |
| `folder / x` → Folder, `folder * x` → File | **Confirmed** | [folder.py](../src/mjooln/filesystem/folder.py#L51-L64). |

The review's fact base is trustworthy. That materially raises my
confidence in its judgment calls.

## Additional Findings the Review Missed

1. **`decompress()` target-name computation is fragile.**
   [file.py](../src/mjooln/filesystem/file.py#L588) uses
   `str(self).replace("." + comp_ext, "")` on the *full path string*.
   `str.replace` replaces the first occurrence anywhere — a path like
   `/data/archive.gz.backup/file.txt.gz` would be mangled at the folder
   segment, not the extension. Fix alongside the tool-routing bug:
   strip the known trailing extension explicitly.

2. **`compress()` hard-codes the `.gz` name, not just the tool.**
   [file.py](../src/mjooln/filesystem/file.py#L558) builds
   `File(f"{self}.gz")` and calls `Compressor.compress_file` with the
   default tool. Fixing routing means `compress(tool=...)` should also
   drive the extension. The review implies this but doesn't say it.

3. **Registry trimming has no test at all** (the `fi.remove()` bug is
   proof). When fixed, a test that writes `_MAX_REGISTRY_FILES + 2`
   registry entries should be added in the same change.

4. **Legacy `.aes` compressed paths share the gzip hard-coding**
   (`_write_compressed_and_encrypted`, `_read_compressed_and_encrypted`).
   Since `.aes` is deprecated and legacy files are by definition
   gzip-era, hard-coded gzip is *acceptable there* — but it should be a
   documented decision, not an accident.

## Where I Agree

- **The naming ladder** (`Atom`, `File`, `Folder` / `AtomFile`,
  `AtomFolder`, `AtomStore`) is the strongest structural idea in the
  review. It resolves the current tension where `File.stub` and
  `Folder.atom_files()` make plain classes half atom-aware.
- **`AtomStore` via composition, not inheritance.** Correct and worth
  stating as firmly as the review does. The current `Store(Folder)`
  design already shows the leak: `empty()` had to be overridden to keep
  the marker alive, and every future folder method is a potential
  invariant bypass. A strict store must expose an explicit escape hatch
  (`store.folder`), not inherit fifty loose methods.
- **`Atoms` should go.** It wraps `list` without adding a contract
  (`unique()` is buggy, slicing degrades to `list`). `Atom.find()`
  already returns `list[Atom]`; a couple of `Atom` classmethods over
  `Iterable[Atom]` cover the rest.
- **Compression routing through `Compressor` with
  `tool_for_path()`** — this is the single highest-value functional fix.
  The library advertises `gz`/`bz2`/`xz` in docstrings and README while
  only `gz` actually round-trips through `File`.
- **Reduced apparent public API** via documentation tiers rather than
  immediate import removal. Right call for a 0.x library with no known
  external users — but still cheap and non-breaking.
- **Deferring CLI/Trunk/remote storage.** Correct. Building on the
  current surface would freeze the confusing parts.

## Where I Differ or Would Add Nuance

1. **Keep `/`, drop (or quietly keep) `*`.** The review lumps both
   operators together as "surprising". They are not equally surprising:
   `folder / "name"` matches `pathlib` muscle memory and is fine as a
   documented plain path join. `folder * "name"` → `File` is the
   genuinely non-obvious one and is also used internally
   (`move()`, `copy()`, `rename()`), so removal is a real refactor.
   My recommendation: keep `/`, add `Folder.folder(name)`, migrate
   internal `*` usages to `.file()`, and deprecate `*` publicly.

2. **"Make `Path` private" is less mechanical than it sounds.** `Path`
   is the `str`-subclass base of both `File` and `Folder`, so it cannot
   be deleted — "private" can only mean removing it from `__all__`,
   README, and examples. That is worth doing, but the review's framing
   ("remove from the public conceptual API") could be misread as a
   structural change. It is a documentation/exports change plus perhaps
   a `_Path` rename much later.

3. **`AtomFile` should validate structurally, not against a payload
   whitelist.** The review suggests enforcing "exactly one data
   extension such as `md`, `txt`, `json`, ...". A maintained whitelist
   of data extensions will be a perpetual annoyance (what about `.csv`,
   `.parquet`, `.ndjson`?). Better grammar: stem must be a valid atom;
   then, of the extension chain, the trailing extensions must be at most
   one known compression ext followed by at most one known encryption
   ext, and exactly one unknown extension must remain — that is the data
   extension, whatever it is. Whitelisting belongs in `AtomFolder`/
   `AtomStore` *policy* (which the review itself proposes), not in the
   file grammar.

4. **Rename sequencing matters more than the review admits.**
   `Store` → `AtomFolder` is a good end state, but doing the rename
   *before* fixing the registry bug, `__sub__`, and compression routing
   would mix a breaking rename with bug fixes in history and in users'
   upgrade path. Land order should be: (a) bug fixes + tests on current
   names, (b) `Compressor` routing, (c) rename with `Store` kept as an
   alias for one minor version, (d) new `AtomFile`. The review's own
   "Recommended Changes" list is roughly compatible with this but
   doesn't state the ordering constraint.

5. **`Atom.from_epoch()` / `from_string()` constructors: defer.** The
   glass-pattern constructor is a stated design principle of the
   project and the flexible `__init__` is well tested. Adding parallel
   named constructors now adds surface without demand. Add them when a
   real discoverability complaint appears.

6. **Registry repair/relink: agree with "keep strict", and say so in
   docs.** The review hedges ("decide whether..."). My position: a
   moved store failing `get()` loudly is a feature; silent relinking is
   how identity systems rot. Document the failure mode and provide a
   manual `Store.make()`-again path rather than automatic repair.

## Priority Order (My Consolidation)

1. **Bugs (small, test-covered fixes, no API change):**
   `fi.remove()` → `fi.delete()` in store registry trimming (+ test);
   `Folder.__sub__` via `relpath`/`commonpath` (+ boundary test);
   `decompress()` tool routing and safe target-name computation;
   `Atoms.unique()` order preservation (or start deprecating `Atoms`).
2. **Compression consistency:** `Compressor.tool_for_path()`; route all
   `File` read/write/compress paths through it; tests for `bz2`/`xz`
   round-trips including the `.mjc` + compression combination.
3. **Small public helpers:** `Atom.is_way()`, `Folder.folder(name)`.
4. **API tiering in docs/README** (primary vs support vs legacy).
5. **The identity refactor:** `Store` → `AtomFolder` (alias kept), then
   `AtomFile` with structural grammar, then — much later, once rules
   are proven — a composed `AtomStore`.

## Bottom Line

Adopt the review's direction. Its bug list is 100% verified and should
be fixed immediately and independently of the naming refactor. The
`AtomFile`/`AtomFolder`/`AtomStore` ladder is right, with two
amendments: validate `AtomFile` structurally rather than by payload
whitelist, and keep `folder / name` while retiring `folder * name`.
Sequence the work bugs-first so the breaking rename lands clean.

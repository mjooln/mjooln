# Assessment of REVIEW_OPUS.md

Date: 2026-09-05

Verdict: the review is accurate and well-grounded. Its bug reports are real and
reproducible in the current source, its structural read of the codebase (module
split, public API surface, class responsibilities) matches what's actually
exported and implemented, and its proposed direction (`Atom`/`File`/`Folder` as a
base layer, `AtomFile`/`AtomFolder`/`AtomStore` as an atom-aware layer) is a
reasonable extrapolation of principles already stated in
[docs/PRINCIPLES.md](docs/PRINCIPLES.md) (#7-#8). No code changed between the
review's commit and this assessment, so it was checked against the exact state
it describes.

## Claims verified against source

- **`File.write()`/`File.read()` hard-code gzip regardless of the actual
  compression tool.** Confirmed: `_write_compressed()` and `_read_compressed()`
  in [src/mjooln/filesystem/file.py](src/mjooln/filesystem/file.py#L327) call
  `gzip.open()` directly, even though `Compressor` supports `bz2`/`xz` too and
  `File.is_compressed` recognizes all three. A file written with
  `Compressor.compress_file(..., tool="bz2")` will fail in `File.read()`.
- **`File.decompress()` ignores the detected compression tool.** Confirmed in
  [file.py](src/mjooln/filesystem/file.py#L565-L585): it scans `self.extensions`
  to find `comp_ext` (used only to strip the filename suffix) but calls
  `Compressor.decompress_file(self, new_file)` without `tool=comp_ext`, so it
  silently falls back to `FILESYSTEM__DEFAULT_COMPRESSION`.
- **`Store._latest_atom_file()` calls `fi.remove()`.** Confirmed at
  [src/mjooln/filesystem/store.py:68](src/mjooln/filesystem/store.py#L68).
  `File` only exposes `delete()`, not `remove()` — this would raise
  `AttributeError` the first time a store's registry exceeds
  `_MAX_REGISTRY_FILES` (10), which is exactly why the review says normal tests
  don't catch it.
- **`Folder.__sub__` uses a naive string-prefix check.** Confirmed at
  [src/mjooln/filesystem/folder.py:67-84](src/mjooln/filesystem/folder.py#L67-L84):
  `str_self.startswith(str_other)`, so e.g. `/foo/barbaz` would be (incorrectly)
  treated as being under `/foo/bar`.
- **`Folder.children()` returns siblings-plus-self, not children.** Confirmed
  at [folder.py:128-130](src/mjooln/filesystem/folder.py#L128-L130): it's
  literally `return self.parent.list_folders()`. The name is actively
  misleading given `Folder.siblings()` already exists right above it with the
  correct semantics for that name.
- **`Store.make()` reaches into `Atom._WAY_RE`, a private attribute.**
  Confirmed at [store.py:155](src/mjooln/filesystem/store.py#L155). There is no
  public `Atom.is_way()`/`validate_way()` — checked `atom.py`, only `matches()`,
  `found_in()`, `find()`, `find_one()` exist as public scanners.
- **Top-level package exports nearly everything at one flat level.** Confirmed
  in [src/mjooln/__init__.py](src/mjooln/__init__.py): `__all__` has 21 names
  mixing primary types (`Atom`, `File`, `Folder`, `Store`), support types
  (`Serializer`, `Compressor`, `Toml`), legacy (`Crypt`), and low-level
  exceptions, with no tiering.
- **`Serializer` generic names (`dumps`/`loads`) are primary; the specific
  `json_dumps`/`json_loads` are the "backward-compat aliases."** Confirmed at
  [src/mjooln/filesystem/serializer.py:77-121](src/mjooln/filesystem/serializer.py#L77-L121)
  — this is the *opposite* of what the review recommends, meaning the
  suggestion to make `json_dumps`/`json_loads` primary is still an open, valid
  recommendation, not something already done.
- **`Atoms.unique()` doesn't preserve order.** Confirmed at
  [src/mjooln/core/atoms.py:47-49](src/mjooln/core/atoms.py#L47-L49) — it goes
  through `set()`. Worth noting the docstring already discloses this
  ("order not preserved"), so it's a documented limitation rather than a silent
  bug; the review's fix suggestion still stands if `Atoms` is kept.
- **`Path` is a `str` subclass duplicating a subset of `pathlib.Path`.**
  Consistent with [CLAUDE.md](CLAUDE.md) and `path.py`'s own description.
- **Test suite state.** Ran `pytest` directly: 280 passed, 1 skipped (review
  says "277 passed, 1 skipped"). Close but not exact — a minor discrepancy in
  the review's own count, not a sign of drift, since no code has changed since
  the review was committed.

## Where the review is weaker or more debatable

- **The `AtomFile`/`AtomFolder`/`AtomStore` split is a substantial design
  proposal, not a verifiable fact.** It's a reasonable reading of the existing
  `Store` docstring's identity/registry behavior, but it's a recommendation,
  not something to take as settled. In particular, "`AtomStore` should not
  inherit from `AtomFolder`" is asserted somewhat strongly; composition-over-
  inheritance is defensible here but the review doesn't weigh the cost (two
  parallel APIs, delegation boilerplate) against the benefit (invariant
  safety), so it's the review's own opinion.
- **File ends without content.** The file finishes at the `## Bottom Line`
  heading with no text under it. If this review is meant to be a final
  deliverable, that section should be filled in or the heading removed.
- **No line-level citations.** The review describes bugs precisely enough that
  they turned out to be reproducible on inspection, but it doesn't cite file/line,
  so each claim had to be independently located and verified rather than
  spot-checked.
- **Some "keep" recommendations restate current behavior as if it were a
  decision still to be made** (e.g., `Crypt` already deprecated with warnings,
  `File.extension` already fixed to use the last extension per repo history) —
  minor, but it reads slightly like it wasn't checked against the very latest
  state of a couple of already-fixed items, even though the major bugs it
  flags are all still present.

## Bottom line

The review's factual/bug claims check out against the actual code (6 for 6
spot-checked: gzip hard-coding, `decompress()` tool bug, `fi.remove()`,
`Folder.__sub__`, `Folder.children()`, private `Atom._WAY_RE` reach-in). Its
structural characterization of the public API and module boundaries is also
accurate. The proposed `AtomFile`/`AtomFolder`/`AtomStore` split is a sound
direction consistent with the project's stated principles, but it is a design
recommendation and should be evaluated as one, not treated as a discovered
fact the way the bug list can be. The document itself is incomplete (empty
"Bottom Line" section) and would benefit from file/line references for its
specific bug claims.

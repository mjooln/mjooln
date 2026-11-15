# Implementation plan: AtomFolder separate name + Atom `_coerce_time` hook

Two independent changes, in response to [docs/REVEIW.md](../REVEIW.md) /
[docs/REVIEW_RESPONSE.md](../REVIEW_RESPONSE.md). Can be done in either order or
as two separate commits; no shared code.

## Part 1 — AtomFolder: name independent of folder name

### Goal
`AtomFolder.make()` accepts an optional `name`, used as the atom's `way` and
the central registry key, instead of always deriving it from `folder.name`.
Default behavior (`name=None`) is unchanged.

### Files
`src/mjooln/filesystem/atom_folder.py`, `tests/filesystem/test_atom_folder.py`.

### Steps

1. **`_get_atom` takes the name explicitly, doesn't recompute it from the path.**

   Current flow derives the name from `self.name` (the folder's path
   basename) at every step: `_read_local_atom`'s staleness check
   (`atom.way != self.name`), `Atom(self.name)` when creating a fresh local
   atom, and `self._central_registry(self.name)`. Change `_get_atom` to:
   - First try `_read_local_atom()` with **no** way/name cross-check at all
     — if the local registry has a valid, non-stale atom (path matches
     `str(self)`), trust its `.way` as the name. Drop the
     `atom.way != self.name` branch in `_read_local_atom` entirely (it's
     the mechanism actively preventing a divergent name today).
   - If there's no local atom yet (first `_get_atom()` call after
     `make()`), fall back to `self.name` as before — this only happens
     during `make()` itself, immediately after the marker is created (see
     step 2), so it's the "default name" path.
   - Use whatever name was resolved (`atom.way`) for
     `self._central_registry(name)` from then on, not `self.name`.

2. **`AtomFolder.make(folder, name=None)`.**
   - `name = name if name is not None else folder.name`.
   - Validate `Atom.is_way(name)` (not `folder.name` — this is what unlocks
     hidden folders / arbitrary folder names once a custom `name` is
     supplied).
   - Central-registry collision check: `cls._central_registry(name)`
     instead of `cls._central_registry(folder.name)`.
   - After creating the marker (`(folder / cls._MARKER).create()`), write
     the local registry atom directly with `way=name` before calling
     `cls(folder)`, so `_get_atom` (step 1) finds a local atom on first
     read rather than falling back to `folder.name`:
     ```python
     atom_folder = folder  # still a Folder here
     (atom_folder / cls._MARKER).create()
     atom = Atom(name)
     cls._write_atom(atom_folder / cls._MARKER, atom, str(atom_folder))
     return cls(atom_folder)
     ```
     This removes the need for a separate "creation" vs "open" code path in
     `_get_atom` — `make()` always leaves a valid local atom behind, so
     `_get_atom` on the following `cls(folder)` call always takes the
     "trust the local atom" branch.

3. **`empty()` / `unmake()` — use `self.atom.way`, not `self.name`, when
   calling `_central_registry`.** Both currently do
   `self._central_registry(self.name)`; change to
   `self._central_registry(self._atom.way)`.

4. **Public accessor for the resolved name.** Add a `name` override? No —
   `Folder.name` (path basename) is inherited and still meaningful/used
   elsewhere (tests assert `s.name == "my_store"` for the default case, and
   `Folder.name` is documented behavior). Instead, callers needing the
   *identity* name use `atom_folder.atom.way`, which is already public.
   Don't shadow `Folder.name` — that would be a breaking, confusing change
   (path basename vs. identity name are genuinely different things once
   they diverge).

5. **Docstrings.** Update `AtomFolder.make()`'s docstring to describe the
   `name` parameter and the hidden-folder / tagging use case. Update the
   class docstring's example section if helpful (optional).

### Tests to add (`tests/filesystem/test_atom_folder.py`)
- `test_make_with_custom_name` — `AtomFolder.make(folder, name="my_tag")`;
  assert `af.atom.way == "my_tag"` and `af.name == folder.name` (path
  basename unchanged, differs from atom name).
- `test_make_with_custom_name_allows_hidden_folder` — folder name starts
  with `.` (invalid `Atom.is_way`), custom `name` is a valid way; `make()`
  succeeds.
- `test_make_with_custom_name_still_validates_name` — invalid `name` passed
  explicitly still raises `AtomFolderError`.
- `test_get_by_custom_name` — `AtomFolder.get("my_tag")` resolves the
  folder after `make(folder, name="my_tag")`.
- `test_custom_name_collision` — two different folders, same custom `name`,
  second `make()` raises `AtomFolderError` (existing collision check, just
  confirm it works keyed on `name` not `folder.name`).
- Re-run existing `TestAtomFolderMake`/`TestAtomFolderOpen`/
  `TestAtomFolderGetAndSearch` classes unchanged — they all use the default
  `name=None` path and must keep passing verbatim.

### Verification
`make test`, `make ci-lint`, `make ci-format`, `make typecheck`.

---

## Part 2 — Atom: `_coerce_time` hook



### Goal
Symmetry with `_coerce_way` / `_coerce_space`: a single overridable
classmethod subclasses can use to post-process/validate/wrap the parsed
`time`, instead of overriding `_time_from_str` / `_time_from_datetime` /
`_time_from_epoch` in lockstep.

### Files
`src/mjooln/core/atom.py`, `tests/core/test_atom.py`.

### Steps

1. **Add the hook**, next to `_coerce_way`/`_coerce_space` in the
   "Overridable hooks" section:
   ```python
   @classmethod
   def _coerce_time(cls, time: datetime) -> datetime:
       """Post-process a parsed time value. Override to apply additional
       validation or wrap in a richer type. Must still return a
       timezone-aware ``datetime`` (or an object time-comparable with
       one), since ``_str_from_time``/ordering rely on it."""
       return time
   ```

2. **Call it from all three parse paths in `__init__`**, i.e. wrap the
   existing calls:
   - `datetime()` case: `self._coerce_time(self._time_from_datetime(arg))`
   - `int() | float()` case: `self._coerce_time(self._time_from_epoch(arg))`
   - serialized-atom case (`_ATOM_RE` match): `self._coerce_time(self._time_from_str(m["time"]))`
   - bare time-string case (`_TIME_RE` match): `self._coerce_time(self._time_from_str(arg))`

   Do **not** apply it to the `time = datetime.now(timezone.utc)` default
   fallback when no time argument is supplied at all — consistent with how
   `_coerce_way`/`_coerce_space` only run on explicitly-parsed values, and
   `_default_space` (not `_coerce_space`) is the hook for defaults. If
   symmetry with defaults is later wanted, that would be a separate
   `_default_time` hook — out of scope here, since `datetime.now()` has no
   analogous "generate a default" ambiguity `space` has.

3. **Constraint to document**: since `_str_from_time` and the `(time, way,
   space)` comparison tuple assume `time` is a `datetime`, `_coerce_time`
   should return a `datetime` (or the docstring should be explicit that a
   non-`datetime` return will break `__str__`/ordering) — same informal
   contract `_coerce_way`/`_coerce_space` have (returning something
   `str()`-compatible).

### Tests to add (`tests/core/test_atom.py`)
Mirror `test_coerce_way_hook`:
```python
def test_coerce_time_hook(self):
    class TruncatedAtom(Atom):
        @classmethod
        def _coerce_time(cls, time: datetime) -> datetime:
            return time.replace(microsecond=0)

    a = TruncatedAtom("sensor", datetime.now(timezone.utc))
    assert a.time.microsecond == 0
```
Also add one case per parse path (datetime, epoch, time-string, serialized
atom string) to confirm `_coerce_time` runs on all four, and one case
confirming it does **not** run when time is defaulted (omitted entirely).

### Verification
`make test`, `make ci-lint`, `make ci-format`, `make typecheck`.

---

## Part 3 — Release: version bump + changelog

Both changes above are additive (new optional `make()` parameter, new
override hook with a no-op default) — no breaking changes, so this is a
patch release: **0.15.0 → 0.15.1**.

### Files
`pyproject.toml`, `CHANGELOG.md`.

### Steps

1. **`pyproject.toml`** — bump `version = "0.15.0"` to `version = "0.15.1"`
   (line 3).

2. **`CHANGELOG.md`** — the `## [Unreleased]` section is currently empty;
   turn it into the new release section, then add a fresh empty
   `[Unreleased]` above it:

   ```markdown
   ## [Unreleased]

   ## [v0.15.1]

   ### Added

   - `AtomFolder.make()` accepts an optional `name`, used as the atom's
     way and central registry key instead of always deriving it from the
     folder's path name. Enables tagging folders (e.g. hidden folders, or
     folders whose path name doesn't need to follow way naming) with an
     independent identity. Defaults to the folder's name, so existing
     calls are unaffected.
   - `Atom._coerce_time()`: an overridable hook for post-processing/
     validating a parsed time value, called from all four time-parsing
     paths (datetime, epoch, time string, serialized atom string) but not
     the default-to-now fallback. Mirrors the existing `_coerce_way()` /
     `_coerce_space()` hooks.

   ## [v0.15.0]
   ```

   (i.e. insert the new `[v0.15.1]` section between `[Unreleased]` and
   `[v0.15.0]`, keep `[Unreleased]` empty above it.)

### Verification
After Parts 1 and 2 are implemented and `make test`/`make ci-lint`/
`make ci-format`/`make typecheck` are all green with the version bump and
changelog in place, the working tree is ready to tag/publish (tagging and
publishing itself — e.g. `git tag`, pushing, building/uploading a
distribution — is a separate, explicit step and out of scope for this
plan).

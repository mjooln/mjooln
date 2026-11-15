# Plan: Atom time marker (auto vs set time)

Background: an atom's time is either assigned by the system when the atom
is created, or supplied by the caller (typically files added in
retrospect, stamped with the time of the data). Today the two cannot be
told apart, not even from the name. This plan makes the difference part of
the atom's identity and its serialized form.

Follow-up, separate plan: a time-type option in `AtomStoreConfig`, see
[PLAN_ATOMSTORE_LAYOUT.md](../PLAN_ATOMSTORE_LAYOUT.md).

## Goal

The serialized time ends in `Z` when it was auto-generated, and in `ZS`
when it was set by the caller:

```
20200512T120906u123456Z___sensor___AB12     # auto (system time)
20200512T120906u123456ZS___sensor___AB12    # set  (caller supplied)
```

`Z` keeps meaning UTC in both. The marker only says who decided the time.

## Decisions

1. **Marker is part of identity.** `__eq__`, `__hash__` and `_cmp` include
   it, so `str(atom)` is the full identity string and filenames of an auto
   and a set atom with equal time, way and space differ. Other kinds of
   equality can be added later as separate, explicit comparisons.
2. **What gets which marker.**
   - No time argument (generated now): auto, plain `Z`.
   - Any time passed as a separate argument (`datetime`, epoch, bare time
     string, with or without `S`): set, `ZS`. The caller supplied it, even
     if it equals now.
   - A full serialized atom string keeps the marker it carries. Plain `Z`
     is read as auto, which is how old atoms are read.
   - So `Atom("20200512TZ___sensor___AB12")` (auto) is not equal to
     `Atom("sensor", "20200512TZ", "AB12")` (set). Documented, not hidden.
3. **Letter `S` ("set").** Kept generic: caller supplied, meaning
   unspecified. Letters starting with `T` (`T0`, `TF`, ...) are left free
   for later, more specific meanings such as series start and end.
4. **Bare `Z` always means auto.** No marker, now or later, may be
   defined to mean auto.
5. **Grammar for now is strict:** `Z` or `ZS`. Widening to one or two
   letters/digits after `Z`, possibly user-defined so that atom search
   also finds them, is a later step. Readers of the strict form keep
   working when it is widened.
6. **Hardcoded constant, not a setting.** The marker is part of the
   persistence format, like the separators and `.mjc`.
7. **No backwards compatibility.** Old atoms are still readable (plain
   `Z`, read as auto), but nothing is done for older library versions
   reading new names.

## Design

All in `src/mjooln/core/atom.py`.

- **Constant.** `SET_MARKER: Final = "S"`, next to the separators.
- **Regex.** `TIME_REGEX` gets an optional marker after the final `Z`:
  `\d{8}T(?:\d{6}(?:u\d{6})?)?Z(?:S)?`, built from the constant. `REGEX`,
  `_ATOM_RE`, `_SEARCH_RE` follow, since they are composed from it.
  A subclass that overrides `TIME_REGEX` must keep the marker part, or its
  set atoms will not match its own regex. Note this in the class
  docstring.
- **State.** One new slot, `_auto: bool`, stored, not deduced from the
  string. It is set once at construction from where the time came from;
  the string is parsed only then and never re-read. The `_str` slot is
  built from `_str_from_time(time, auto)`, which appends `SET_MARKER` when
  not auto.
- **Parsing.** `_time_from_str` stays as it is, and is only ever given a
  string with the marker already stripped. A small helper splits
  `20200512T120906ZS` into the core time string and the `auto` flag:
  - `_ATOM_RE` branch: marker taken from the string.
  - Bare time-string branch: marker (if any) stripped and ignored, the
    atom is set.
  - `datetime` and epoch branches: set.
  - Default time (no argument): auto.
  - If two time sources are given, the existing "time specified more than
    once" error stays.
- **Property.** `Atom.auto -> bool`, read-only. `timestr` includes the
  marker, since it is the serialized time part.
- **Identity.** `_cmp` becomes `(time, way, space, auto)`. Time stays the
  primary sort key. The glass pattern (`Atom(atom)` returns the same
  instance) is unaffected.
- **Hooks.** `_coerce_time` is unchanged and still receives a plain
  `datetime`, so subclasses are unaffected.

### Effects on the rest of the library

No code changes expected, but verify:

- `AtomFolder`: `Atom(way, space)` (new registry atom) and
  `Atom(name)` are auto. Registry file names are parsed with
  `Atom(stem)`, so markers are preserved.
- `AtomFile._parse` uses `Atom.matches(stem)` and `Atom(stem)`, and
  `Folder` yields `Atom(file.stub)`. Both follow the regex change and
  nothing hardcodes the time format.
- `AtomStore`: store configuration revisions are auto. `put` with a way
  string is auto; `put(Atom(way, time))` stores a set atom. `_find` builds
  the filename from the atom, so it is consistent with decision 1.
  Atoms are never silently converted between auto and set.

## Tests (`tests/core/test_atom.py`)

- Round trip: auto and set atoms, `Atom(str(a)) == a`, for date-only,
  whole second and microsecond forms.
- Marker rules from decision 2, including bare time string with and
  without `S`, and the auto vs set inequality.
- `auto` property, `timestr` with and without marker.
- Regex: `matches`, `found_in`, `find`, `find_one` on strings with `Z` and
  `ZS`; `ZX` and `ZSS` rejected.
- Ordering: time first, then way, space, marker. Equal atoms hash equal.
- Existing tests that pass a time argument and compare serialized strings
  (for example `test_timestr_is_canonical` and the parametrized timestr
  cases) now expect `ZS`. Tests that only compare atoms are unaffected.
- Store and folder tests: a set atom survives `put`, iteration and
  `fetch`, and an auto and a set atom with equal time, way and space are
  two different entries.

## Docs

- `Atom` class docstring: time argument rules, marker, `auto`.
- `src/mjooln/core/README.md`: construction examples and a short
  "auto vs set time" section.
- `AGENTS.md`: serialized form and the marker in the invariants.
- `CHANGELOG.md` under Unreleased: Added `Atom.auto` and the `ZS` marker;
  Breaking: an atom built with an explicit time now serializes with
  `ZS`.

## Not in this plan

- Other marker letters or digits (`T0`, `TF`), user-defined markers, and
  atom search by marker.
- Other kinds of equality (ignoring the marker).
- The store-level time-type option and any restriction in `put`. It builds
  on `Atom.auto` and needs the config-change path described in the layout
  plan.

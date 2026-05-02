# Primitives Review: `Atom` and underlying types

Feedback on `Atom` and the primitive hierarchy (`Word` → `Strand` → `Way` → `Atom`,
plus `Zulu` and `Identity`). Docstrings and tests are intentionally excluded.

---

## Concrete bugs in `Atom`

These will fail at runtime as soon as the relevant method is called:

1. **Name mangling in `__str__`** (`atom.py` ~L154–L157) uses `self.__zulu`,
   `self.__key`, `self.__identity`. Double underscores trigger name mangling
   (`_Atom__zulu` etc.), but attributes are stored as single‑underscore
   (`self._key`). Calling `str(atom)` raises `AttributeError`.
2. **Undefined name** in the same line: `CLASS_SEPARATOR` is referenced but
   never imported; the imported symbol is `ATOM__CLASS_SEPARATOR`. → `NameError`.
3. **Broken round‑trip** between `to_dict` / `from_dict`: `to_dict` emits
   `zulu.iso()` (string), but `from_dict` calls `Zulu(di["zulu"])` — if the
   constructor doesn't parse ISO, `Atom.from_dict(atom.to_dict())` fails.
   Same risk for `Identity` (the constructor with a falsy value silently
   *generates* a new UUID instead of erroring).
4. **`is_seed` is called but never defined** on `Atom` (`from_seed` calls
   `cls.is_seed(seed)`).
5. **Docstring lies vs. implementation**: claims `Atom` inherits `Doc` /
   `Serializable` and has `seed()`, `to_doc()`, `to_json()`, `to_yaml()` —
   none exist. `Seed`, `Glass`, `Serializable` are imported but not used or
   inherited.
6. **`Glass` (idempotent constructor) not honored** — `Atom(some_atom)` fails
   because `__init__` only accepts a key + optional zulu/identity.
7. **`__lt__` / `__gt__` don't type‑check `other`** — will `AttributeError` on
   foreign types instead of returning `NotImplemented`.
8. Leftover scratch `if __name__ == '__main__': ... print(3)` at the bottom.
9. Unused imports: `Self`, `KEY__WORD_SEPARATOR`, `Seed`, `Glass`,
   `Serializable`, `re` (only used for one compiled regex).

---

## Naming inconsistencies

- The class is `Way` but the attribute is `key`, and the constructor
  parameter is `key: Way | str`. Either rename the class back to `Key`, or
  rename the field to `way`. Pick one vocabulary.
- The exception used in `Way` is `InvalidKey` (`way.py` L70); `Strand` raises
  `BadWord` (`strand.py` L45). Each level should raise its own
  (`BadStrand`, `BadWay`).
- Constants `ATOM__CLASS_SEPARATOR`, `KEY__WORD_SEPARATOR`,
  `WORD__TOKEN_SEPARATOR` use double underscore (Python name‑mangling
  territory) and the prefixes still reference the old names (`KEY_`,
  `TOKEN`). Replace with class constants:
  - `Word.SEPARATOR = ""` (none)
  - `Strand.SEPARATOR = "_"`
  - `Way.SEPARATOR = "__"`
  - `Atom.SEPARATOR = "___"`

  This co‑locates the rule with the type and removes the awkward env coupling.
- `Word._PATTERN` vs `Strand._REGEX` / `REGEX` vs `Way._REGEX` / `REGEX` —
  pick one convention across the hierarchy.
- `none()` / `is_none()` actually means "empty string" — `empty()` /
  `is_empty()` is more accurate (Python's `None` is something else entirely).

---

## Seed‑protocol conformance is uneven

`Seed` is a `Protocol` but classes implement it ad‑hoc:

- `Word` has no `from_seed`, no `REGEX` class var (just `_PATTERN`).
- `Strand` has no `from_seed`.
- `Atom` has no `is_seed` (yet calls it).
- `Identity` exposes both `REGEX` (string) and `_REGEX` (compiled),
  `Way` / `Strand` do the same — repetitive boilerplate that begs for a small
  mixin or metaclass.

**Single‑char asymmetry:** `Word`'s pattern is `^[a-z0-9]+$` (allows length
1), but `Strand` and `Way` regexes require `[a-z0-9][a-z_0-9]*[a-z0-9]`
(length ≥ 2). A single‑character `Word` wrapped in a `Strand` becomes
invalid. Either allow single chars everywhere, or document the asymmetry
deliberately.

---

## Operator overloading is clever but inconsistent

The "level promotion" idea (`word + word → strand`,
`strand + strand → way`) is interesting, but:

- `__sub__` does three different things at three levels (cancel‑to‑empty in
  `Word`, remove‑trailing‑match in `Strand` / `Way`). Reading `a - b` gives
  no hint which one runs.
- `Way + Way` returns `NotImplemented` (`way.py` L106–L108) — there's no
  obvious reason two ways shouldn't concatenate; that's the most natural
  use of `+`.
- Operators force lower layers to import upper layers (`Word.__add__` does
  `from mjooln.primitives.strand import Strand`). This is a layering
  inversion baked into the design. Cleaner option: define the cross‑level
  operator only on the *upper* class via `__radd__`, or expose builders
  (`Strand.of(w1, w2)`, `Way.of(s1, s2)`) and drop the magic.
- `Word.__add__` accepts `str` and constructs a `Strand` from a raw
  underscore‑joined string — a non‑word `str` like `"FOO"` then raises deep
  inside `Strand.__new__`, far from the call site.

---

## Structural duplication

`Strand` and `Way` are nearly identical (`words()` / `strands()`, `first`,
`last`, `*_count`, `filter`, `map`, `unique`, `__add__` / `__sub__` /
`__invert__`, `parts()`). A single generic base, e.g.

```python
class Composite(str, Generic[T]):
    SEPARATOR: ClassVar[str]
    PART_TYPE: ClassVar[type[T]]
```

would eliminate ~80% of the code in both files.

---

## API smells in `parts()`

- `Way.parts()` returns `list[str]` (loses the `Strand` type) while
  `strands()` returns `tuple[Strand, ...]`. Inconsistent.
- `Atom.parts()` has six parameters with overlapping responsibilities
  (`key_parts`, `date_parts`, `time_parts`, `join`, `dates_before_times`,
  `keys_before_datetimes`). The `join` flag changes the return type
  (list vs. str). Consider splitting into focused methods:
  `Atom.key_parts()`, `Atom.date_parts()`, `Atom.time_parts()`, plus a
  small assembler.
- `Zulu.parts(join=True)` does `"".join(parts)` where `parts` are `int`s —
  that crashes; should `str(x)` first (this is buggy, not just stylistic).

---

## `Identity` constructor

`Identity(None)` silently generates a fresh UUID. That's fine as
`Identity()`, but it makes `Atom.__init__` ambiguous: passing
`identity=None` invents one rather than signalling "unknown". Either:

- Forbid `None` in `__init__` and require an explicit factory call
  (`Atom.new(key=...)`), or
- Use a sentinel and document it.

---

## Summary of priorities

| Priority | Item |
|---|---|
| P0 | Fix `__str__` (`__zulu` → `_zulu`, `CLASS_SEPARATOR` → `ATOM__CLASS_SEPARATOR`); fix `Zulu.parts(join=True)`; remove the `__main__` block |
| P0 | Decide and fix the `to_dict` / `from_dict` round‑trip contract |
| P1 | Define `Atom.is_seed`; either implement `Glass` / `Seed` / `Serializable` or stop claiming so |
| P1 | Reconcile `Way` ↔ `key` naming; rename exceptions per level |
| P1 | Consolidate `Strand` / `Way` duplication into a generic base |
| P2 | Move separators to class constants; standardize `REGEX` / `_REGEX` |
| P2 | Reconsider operator overloads (especially `__sub__` and `Way + Way`) |
| P2 | Simplify `Atom.parts()` signature; type‑guard `__lt__` / `__gt__` |

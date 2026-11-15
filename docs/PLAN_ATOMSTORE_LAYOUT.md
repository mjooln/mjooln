# Plan: AtomStore subfolder layout and time navigation

Follow-up to the first `AtomStore` release, which stores files flat in
the store folder. Background: [ATOM_STORE.md](ATOM_STORE.md) and
[ATOM_STORE__FABLE.md](ATOM_STORE__FABLE.md) (sections 2, 3 and 5).

## Goal

A store can derive a subfolder path from the atom, so a large store is
split into many small folders, and the folder tree can be used as a
time index: reading only the folders that can contain the answer, then
sorting that list.

## Where we start

- `AtomStore` keeps `extension` and `compression` in its config
  (`AtomStoreConfig`, TOML revision in `.atom`).
- `_file()` builds `<store>/<atom>.<ext>[.<comp>]`, `_find()` checks the
  compression variants of that one path, and `__iter__` lists the store
  folder only (non-recursive), then sorts.
- Iteration warns above 10 000 files in a folder.
- Config revisions are only written at `make()`. There is no public way
  to change the config yet.
- [PLAN_ATOM_TIME_MARKER.md](done/PLAN_ATOM_TIME_MARKER.md) is meant to land
  first. It adds `Atom.auto` (system time `Z` vs caller-supplied `ZS`),
  which the time-type option below relies on.

## Layout

An ordered list of tokens in the config, each token one folder level:

```toml
extension = "json"
layout = ["strand:1", "year", "month"]
```

| Token | Segment | Example |
|---|---|---|
| `strand:N` | The Nth strand of the atom's way (1-based) | `house` for `house__kitchen__temp` |
| `year` | UTC year | `2025` |
| `month` | UTC month, zero padded | `04` |
| `day` | UTC day, zero padded | `02` |
| `date` | UTC date, compact | `20250402` |

- No layout (absent or empty) means flat, exactly as today.
- Tokens are a closed set. No templating. More tokens are added when
  there is a need, not as a mini-language.
- A token may appear once. `date` cannot be combined with `year`,
  `month` or `day`. Time tokens must keep calendar order
  (`year`, `month`, `day`), though `strand:N` tokens may be anywhere.
- Atom time is always UTC.
- Folder names come only from the atom, so they are always valid
  (strands are lowercase words, time parts are digits).

## Decisions to confirm first

Each has a recommendation, so a plain "ok" is enough.

1. **Too few strands.** `strand:3` on a two-strand way.
   Recommend: `put` raises `AtomStoreError`; `exists` is False and
   `fetch`/`remove` raise "not stored". Alternative: a fixed `strands`
   constraint in the config, which guarantees it up front. Not needed yet.
2. **Fallback and relayout.** FABLE suggests "computed path first, then a
   walk". Recommend: leave both out, and fix the layout at `make()`.
   Without a way to change the layout there is nothing to fall back from.
   When config changes are added, a fallback walk and `relayout()` come
   with them. Add this to the `revisit` watch list.
3. **Extra tokens.** Recommend no `hour` or `extension` token now.
   `extension` is already locked to the store.
4. **`first()`/`last()` without time tokens.** You decided not to raise.
   They list everything and take the min or max, with the usual
   10 000 file warning.
5. **Time arguments.** `range(start, end)` takes `datetime` (UTC, naive
   treated as UTC like `Atom`) or epoch seconds. Recommend reusing
   `Atom`'s own time coercion so the rules are not duplicated.
6. **Config key and type.** `layout` as a TOML array of strings, written
   by `Toml.dumps` (lists are supported). Unknown tokens fail at
   `make()` and when opening.

## Design

### Compile once

Parse the token list once, when the config is read, into a small
`AtomStoreLayout` object with:

- **A path builder.** `segments(atom) -> list[str]`, plain string
  formatting on values the `Atom` already holds. No parsing per atom.
- **A matcher.** One compiled regex per level, built from the same tokens
  (`strand:N` as the strand pattern, `year` as `\d{4}`, `month` as
  `0[1-9]|1[0-2]`, and so on). Used to decide which directories to
  descend into, so stray folders are skipped without errors.
- **Time bounds per level.** Given a start and end time, whether a segment
  value can still contain matches. This is what makes `range()` and
  `first()`/`last()` read few folders.

The layout is part of `AtomStoreConfig` (`layout: tuple[str, ...] = ()`),
validated in `__post_init__` like extension and compression.

### Paths

`_file(atom, compression)` becomes `<store>/<segments>/<atom>...`.
`_find()` is unchanged apart from using that folder. `put` creates the
folders. `remove` does not delete empty folders (a later
`remove_empty_folders` call is enough).

### Iteration and navigation

All of them walk only the directories the layout matcher accepts, to the
depth of the layout, then read the files in the leaf folders:

- `__iter__`: all leaf folders, atoms sorted at the end (as today).
- `first()` / `last()`: descend taking the smallest or largest segment at
  each time token. At a `strand:N` token every value is explored and the
  best candidate of each branch is compared, because strands are not
  time ordered. Return `None` for an empty store. The last step compares
  parsed atoms, not file names.
- `range(start, end)`: atoms with `start <= time < end`, time ordered.
  Time-token levels outside the bounds are not read.
- With no time token in the layout, all three list everything and sort.

Not in this plan: filtering by way, `first(way=...)`, counting, or
deleting ranges. They can build on the same walk later.

## Time type option (to be decided, builds on the marker plan)

`AtomStoreConfig` also needs a time-type key next to `layout`, so a store
can restrict what kind of time its atoms carry. Default is open; the
restriction is opt-in.

- Values: `any` (default, accepts both), `auto` (system time only, `Z`),
  `set` (caller-supplied only, `ZS`).
- `put` checks `atom.auto` against it and raises `AtomStoreError`. In a
  `set` store, `put(way_string)` fails, since it would generate an auto
  atom.
- Layout tokens always use `atom.time`, so retrospective files are filed
  under their event time whatever the type.
- What a set time *means* in a store (event time, series start `t0`) is
  left to later marker letters, not to this option.
- Same shape as `extension`, `compression` and `layout`: validated in
  `__post_init__`, written to TOML, fixed at `make()` until a config
  change path exists.

Open: whether to implement it in step 1 together with `layout`, or as its
own step after the marker plan lands. Recommend its own step, so the
layout work does not wait on the marker.

## Steps

Each step is one commit, with tests, docs and `CHANGELOG`.

1. **Config.** `layout` in `AtomStoreConfig` and `AtomStore.make()`,
   TOML round trip, validation (unknown token, duplicates, `date` mixing,
   order, `strand:0`). No behaviour change for stores without a layout.
2. **Layout object.** `AtomStoreLayout` with `segments()`, the matcher and
   time bounds. Unit tested on its own, with no folders.
3. **Paths and iteration.** `_file`, `put`, `_find`, and `__iter__` use
   the layout. Stray folders and files are skipped. Too few strands
   behaves as decision 1.
4. **Navigation.** `first()`, `last()`, `range()`, with tests that count
   how many directories were read (so pruning is checked, not assumed).
5. **Docs.** Store README, `CHANGELOG`, `AGENTS.md` if the model changed,
   and the `revisit` item from decision 2.

## Tests to include

- Layout validation (each rule), TOML round trip, reopen.
- `segments()` for each token and for atoms near year, month and day
  boundaries, in UTC.
- Put and fetch with nested folders; atoms with the same time but
  different ways land in different strand folders.
- Iteration order across folders matches a sort of all atoms.
- `first()`/`last()` with a strand token first, with only time tokens, and
  with no layout.
- `range()` includes the start, excludes the end, and spans several
  months and years.
- Stray directories and files at each level are ignored.
- A folder with more than the warning threshold still warns.

## Risks

- **Lexicographic vs. time order.** Zero-padded numeric segments sort
  correctly as strings. Segment pruning must compare numbers or padded
  strings, never unpadded ones.
- **Branching.** A strand token before the time tokens multiplies the
  directories `first()`/`last()` touch (one descent per strand). Fine for
  a handful of strands. If it becomes a problem, put time tokens first.
- **Changing the layout later** is the hard part, and is deliberately
  deferred (decision 2).

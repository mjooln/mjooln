# Atom specification

Version 1 (draft for mjooln 1.0). Language-neutral: an implementation in
any language should accept, reject, order and find exactly what this
text and the fixtures in [`atom.json`](atom.json) say.

## Purpose

An atom is an identifier that can be recognized, reconstructed and
retrieved years after it was written, by any tool. It names one thing at
one instant: *when* (time), *what kind* (way) and *which one* (space).

## Canonical text

```text
<time>___<way>___<space>
20261221T143052u123456Z___weather__air_temperature___39A238F6_83FE_40DB_BDA5_FABDE915016A
```

The text is ASCII. There is exactly one canonical text per atom, and an
atom is identified by its canonical text: two atoms are equal if and only
if their texts are equal byte for byte.

### Time

`YYYYMMDDTHHMMSSuffffffZ`, always 23 characters:

| Part | Content |
|---|---|
| `YYYY` | year, four ASCII digits, `0001` to `9999` |
| `MM`, `DD` | month and day, two digits each, a real calendar date (leap years apply) |
| `T` | literal |
| `HH`, `MM`, `SS` | hour `00`-`23`, minute `00`-`59`, second `00`-`59` (no leap second) |
| `u` | literal, lowercase |
| `ffffff` | microseconds, six digits |
| `Z` | literal: the time is UTC |

Midnight is `T000000u000000Z`. Every field is present, whatever the
value. An implementation converts a time given in another timezone to
UTC, and refuses a time with no timezone.

### Way

One or more *strands* joined by `__`; a strand is one or more *words*
joined by `_`; a word is lowercase ASCII letters and digits. The way
starts with a letter.

Regular expression: `[a-z](?:[a-z0-9]|_[a-z0-9]|__[a-z0-9])*`

So a way has no leading or trailing `_`, and never three or more `_` in
a row (`___` separates the components). Example: `weather__air_temperature`
has the strands `weather` and `air_temperature`.

### Space

A version 4 UUID (RFC 9562, variant `10xx`), as uppercase hex in the
groups 8-4-4-4-12, joined by `_`:

Regular expression:
`[0-9A-F]{8}_[0-9A-F]{4}_4[0-9A-F]{3}_[89AB][0-9A-F]{3}_[0-9A-F]{12}`

An implementation generates a new random UUIDv4 when creating an atom
without a space, and keeps a given one. Lowercase hex, hyphens and other
UUID versions are not canonical and are rejected.

## Parsing

Parsing takes a string and returns an atom only if the whole string is a
canonical atom text with a valid date and time. Otherwise it fails. It
never fills in a missing component. Creating a new atom (generating time
or space) is a separate operation.

## Order

Atoms are ordered by their canonical text, compared as bytes. Because
time comes first and has a fixed width, atoms with different instants
sort in time order. Atoms with the same instant sort by the rest of the
text, byte by byte. Since digits sort before `_` and `_` before letters,
this is not plain way order: `a0` < `a` < `a__b` < `a_b` < `b`.

## Finding atoms in text

Finding scans text (file names, paths, logs, Markdown) for canonical atom
texts. A match counts only at token boundaries: the character right
before it and the character right after it must not be an ASCII letter,
digit or `_` (the start and end of the text are boundaries). So:

| Text | Found |
|---|---|
| `<atom>.csv.gz`, `.<atom>`, `dir/<atom>.json` | the atom |
| `` `<atom>` ``, `(<atom>)`, `<atom>, <atom>` | the atom(s) |
| `report-<atom>`, `<atom>-v2` | the atom |
| `report_<atom>`, `<atom>_V2`, `1<atom>`, `x<atom>` | nothing |

A candidate that has the atom shape but an impossible date or time
(`20261399T...`) is skipped, and later atoms in the text are still found.
Implementations should report skipped candidates (mjooln logs a warning).

In Markdown, write atoms in backticks.

## Store paths

An atom store keeps a file under time folders taken from the time text,
down to the store's depth (`year` .. `second`), then one folder per
strand, then the file named by the atom:

```text
depth day:    2026/12/21/weather/air_temperature/<atom>[.<ext>...]
depth second: 2026/12/21/14/30/52/weather/air_temperature/<atom>[.<ext>...]
```

## Fixtures

[`atom.json`](atom.json) holds shared test cases:

- `valid`: canonical texts with their components; parse and serialize
  must give the same bytes.
- `from_parts`: way, time (ISO 8601 with offset) and space in, canonical
  text out.
- `invalid`: texts that parsing must reject, with the reason.
- `order`: texts in ascending order.
- `find`: text in, atoms found out (in order).
- `store_paths`: atom and depth in, relative folder path out.

# `mjooln.core`

Foundational building blocks used throughout the rest of the package:
`Atom` (identifiers), `Toml` (config read/write), the settings
module, and the shared exception hierarchy.

## `Atom`

An `Atom` is a strict identifier made of three parts:

- **time**: a UTC instant, always written as `YYYYMMDDTHHMMSSuffffffZ`
  (microseconds, fixed width)
- **way**: lowercase words saying *what* it is (`weather__air_temperature`)
- **space**: a UUIDv4 saying *which one*, uppercase with `_` between groups

It serializes as `<time>___<way>___<space>`. The format is specified in
[`spec/atom.md`](../../../spec/atom.md), with shared test cases in
`spec/atom.json`.

```python
from mjooln import Atom

a = Atom("sensor")
str(a)
# '20261221T143052u123456Z___sensor___39A238F6_83FE_40DB_BDA5_FABDE915016A'
```

### Creating and parsing

`Atom(way, *, time=None, space=None)` creates an atom. A missing `time` is
now, a missing `space` is a new random UUIDv4. Giving all three rebuilds an
existing atom.

```python
import uuid
from datetime import datetime, timezone

Atom("sensor")                                     # new time and space
Atom("sensor", time=datetime.now(timezone.utc))    # new space
Atom("sensor", space=uuid.uuid4())                 # new time, given space
Atom(a.way, time=a.time, space=a.space) == a       # True
```

`time` must be a timezone-aware `datetime` (converted to UTC). `space` is a
canonical space string or a `uuid.UUID` of version 4. Anything else raises
`AtomError` (or `TypeError` for a wrong type).

`Atom.parse(text)` reads an atom from text. The whole string must be a
canonical atom; it never fills in a missing part:

```python
Atom.parse(str(a)) == a        # True
Atom.parse("sensor")           # AtomError: a way is not an atom
```

Keep the space when an identity must survive retries or restarts: a new
UUID makes a new identity.

`atom.replace(*, way=None, time=None, space=None)` makes a new atom with
the given parts replaced and the rest kept, checked like any new atom.
`None` keeps a part; to get the current time, pass it. Useful for a
sequence of atoms about the same thing, such as messages in one
conversation that keep the space:

```python
reply = atom.replace(way="b__a", time=datetime.now(timezone.utc))
reply.space == atom.space      # True
```

### Identity and order

Atoms are equal, hash and sort by their canonical string. Since the time
comes first with a fixed width, atoms with different instants sort in time
order.

### Finding atoms in text

```python
text = f"my-file.{a}.json.gz"
Atom.matches(str(a))     # True: the string is exactly one atom
Atom.find(text)          # [Atom.parse(...)]: all atoms found
Atom.find_one(text)      # exactly one atom, AtomError otherwise
```

An atom is found only at token boundaries: the characters right before and
after it may not be ASCII letters, digits or `_`. So `report-<atom>.md` and
`` `<atom>` `` are found, `report_<atom>.md` is not. Text with the atom
shape but an impossible date is skipped and logged as a warning. In
Markdown, write atoms in backticks.

## `Toml`

Minimal TOML read/write, used internally for settings and by `AtomFolder`-like
use cases needing simple config files:

```python
from mjooln.core import Toml

Toml.write("config.toml", {"group": {"name": "value"}})
Toml.read("config.toml")
# {'group': {'name': 'value'}}
```

Reading uses the stdlib `tomllib`; writing uses a small built-in
serializer, so there's no dependency on a third-party TOML writer.

## Settings

Configuration is resolved, in order, from:

1. Environment variable `MJOOLN__<group>__<name>`
2. `~/.mjooln/config.toml`
3. Built-in defaults

Groups: `filesystem` (`default_compression`, one of `gz`/`bz2`/`xz`).
Anything that defines the on-disk persistence format (Atom's word/strand/way
separators, the `.mjc` cipher extension) is a hardcoded class constant, not
a setting -- changing it would make existing data unreadable.

The home folder defaults to `~/.mjooln` and can be overridden with the
`MJOOLN__HOME` environment variable. It is not created merely by importing
`mjooln`; it is created lazily, on first actual use.

## Exceptions

All custom exceptions inherit from `MjoolnException`, and additionally from
the closest-matching builtin, so callers can catch either the mjooln
hierarchy or the idiomatic builtin: `CipherError`/`AtomError` also inherit
`ValueError`; `PathError`/`FolderError`/`FileError`/`AtomFolderError`/
`StoreError` also
inherit `OSError`.

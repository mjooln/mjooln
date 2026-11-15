# `mjooln.core`

Foundational building blocks used throughout the rest of the package:
`Atom` (identifiers), `Toml` (config read/write), the settings
module, and the shared exception hierarchy.

## `Atom`

An `Atom` combines three things into one serializable identifier:

- **way** — a lowercase string identifying *what* it is (e.g. `"sensor"`)
- **time** — a UTC instant
- **space** — a value making it unique among atoms with the same way

It serializes as `<time>___<way>___<space>`:

```python
from mjooln import Atom

a = Atom("sensor")
str(a)
# '20260722T191721u217069Z___sensor___39A238F6_83FE_40DB_BDA5_FABDE915016A'
```

### Default vs. custom space

Calling `Atom("sensor")` with only a `way` is meant to produce a
**universally unique** tag — the default `space` is therefore a random
UUID4. If you supply your own `space`, it can be as short as you like, but
uniqueness becomes your responsibility (either truly unique, or "unique
enough" for its purpose, e.g. "latest atom for this way"):

```python
Atom("sensor", "OSLO")
# '20260722T191721u217069Z___sensor___OSLO'
```

### Construction

The constructor accepts any combination of `way` / `time` / `space`,
identified by type or regex, in any order:

```python
from datetime import datetime, timezone

Atom("sensor")                                  # generated time + space
Atom("sensor", "AB12")                          # generated time
Atom("sensor", datetime.now(tz=timezone.utc))   # generated space
Atom("sensor", 1589241600.0, "AB12")            # epoch time
Atom("20200512TZ___sensor___AB12")              # fully serialized string
Atom(Atom("sensor"))                            # glass pattern: same instance back
```

### Auto and set time

A time that is generated (no time argument) is *auto* and ends in plain
`Z`. A time passed as a separate argument is *set* by the caller and ends
in `ZS`; use it for files added in retrospect. `Z` still means UTC in both.

```python
a = Atom("sensor", "AB12")
a.auto                                          # True
str(a)
# '20260722T191721u217069Z___sensor___AB12'

b = Atom("sensor", 1589241600.0, "AB12")
b.auto                                          # False
str(b)
# '20200512TZS___sensor___AB12'
```

The marker is part of the identity, so an auto and a set atom with the same
time, way and space are not equal. A full serialized string keeps the marker
it carries; plain `Z` is read as auto.

### Finding atoms in text

```python
text = f"my_file_{a}.json.gz"
Atom.matches(str(a))     # True — s is *exactly* a serialized atom
Atom.found_in(text)      # True — an atom appears somewhere in text
Atom.find(text)          # [Atom(...)] — all atoms found
Atom.find_one(text)      # Atom(...) — exactly one atom, raises otherwise
```

### Subclassing

Override `WAY_REGEX` / `TIME_REGEX` / `SPACE_REGEX` on a subclass to
customize what's accepted; the compiled regexes and scanner methods
(`matches`, `found_in`, `find`, `find_one`) pick up the change
automatically.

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
`AtomStoreError` also
inherit `OSError`.

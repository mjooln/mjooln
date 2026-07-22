# `mjooln.core`

Foundational building blocks used throughout the rest of the package:
`Atom`/`Atoms` (identifiers), `Toml` (config read/write), the settings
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

## `Atoms`

An ordered, list-like collection of `Atom` instances:

```python
from mjooln import Atoms

atoms = Atoms([Atom("sensor"), Atom("sensor")])
atoms.append(Atom("sensor"))
atoms.unique()
```

## `Toml`

Minimal TOML read/write, used internally for settings and by `Store`-like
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

Groups: `primitives` (separators used by `Atom`), `filesystem` (json/yaml
extensions, default compression), `encryption` (salt, default cipher).

The home folder defaults to `~/.mjooln` and can be overridden with the
`MJOOLN__HOME` environment variable.

## Exceptions

All custom exceptions inherit from `MjoolnException`:
`CryptError`, `AtomError`, `PathError`, `FolderError`, `FileError`,
`StoreError`.

# mjooln

*Self-describing identifiers and filesystem-native storage for
local-first applications, data pipelines and AI agents.*

[![CI](https://github.com/mjooln/mjooln/actions/workflows/ci.yml/badge.svg)](https://github.com/mjooln/mjooln/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/mjooln.svg)](https://pypi.org/project/mjooln/)
[![Python versions](https://img.shields.io/pypi/pyversions/mjooln.svg)](https://pypi.org/project/mjooln/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](https://github.com/mjooln/mjooln/blob/main/LICENSE)

> **Atom** gives information an identity.
> **Store** gives it a home.

Imagine finding a note about a weekly report months later. Which CSV did
you use? With mjooln, you can put the file's identifier in the note and
use it to retrieve the CSV from your store, even if you've forgotten the
filename and folder.

## Atom

An **Atom** is an immutable identifier you can use as a filename or
embed in a note, log or message.

```text
20261223T130841u713512Z___reports__weekly___A74962BB_6232_48FC_8B04_62BA111E3C9A
```

Three parts, separated by `___`, form the identity.

| Part | Example | Meaning |
| --- | --- | --- |
| Time | `20261223T130841u713512Z` | A UTC timestamp with microsecond precision |
| Way | `reports__weekly` | A classification that maps to the folders `reports/weekly/` |
| Space | `A74962BB_6232_48FC_8B04_62BA111E3C9A` | A UUID that distinguishes reports even when their time and way match |

Supply just the way and mjooln fills in the current UTC time and a new
UUID. Atoms sort chronologically as plain text, and mjooln can recognize
them inside other text.

## Store

A **Store** uses the Atom's time and way to choose a folder. It names
the file after the full Atom and keeps the original extensions. With
the default daily layout, the report above would live at
`~/reports/2026/12/23/reports/weekly/<atom>.csv`.

A Store derives the location of each file from its Atom and the Store
configuration. A lightweight registry keeps track of named stores,
while individual files require no separate index.

## Retrieve a file from a note

Start with a file named `week52.csv` and a new store named `reports`.
Run this in a fresh working directory containing the CSV.

```bash
mjooln store create ~/reports
atom=$(mjooln atom new reports__weekly)
mjooln store add reports week52.csv --atom "$atom"
printf 'Data for week 52: `%s`\n' "$atom" >> week52.md
```

Later, another process with access to the same named store can extract
the Atom from the note and copy the CSV into `out/`.

```bash
found=$(mjooln atom find week52.md)
mjooln store get reports "$found" out/
```

The [end-to-end example](https://github.com/mjooln/mjooln/blob/main/examples/end-to-end.sh) creates its own sample
data and verifies that the retrieved file matches the original byte for
byte. For the Python API, see the [Quickstart](#quickstart).

## When to use it

- **Plain files** work well when you manage a few paths yourself.
- **mjooln** is useful when scripts, people or agents need to refer to
  the same files across processes and over time. Several processes can
  add files to the same store at once, without a service to coordinate
  them.
- **Add an index** such as SQLite when you need to search by tags,
  values or other metadata. If the files contain all the metadata you
  need, you can rebuild the index from the store.

## Install

```bash
pip install mjooln
```

Optional extras:

```bash
pip install mjooln[encryption]    # AES file encryption
pip install mjooln[hardware-key]  # FIDO2 Hardware Key Support
pip install mjooln[yaml]          # YAML read/write for File
pip install mjooln[all]           # All extras
```

## Quickstart

### `Atom`: identifiers that sort, search, and read like sentences

```python
from mjooln import Atom

a = Atom("sensor")
str(a)
# '20260722T191721u217069Z___sensor___39A238F6_83FE_40DB_BDA5_FABDE915016A'

a.way    # 'sensor'
a.time   # datetime(2026, 7, 22, 19, 17, 21, ..., tzinfo=timezone.utc)
```

Atoms sort chronologically as plain strings, and can be found inside
arbitrary text -- handy for scanning file names. Read one back exactly
with `Atom.parse`:

```python
Atom.find_one(f"my_file.{a}.json.gz")  # == a
Atom.parse(str(a))                     # == a
```

The format is specified in [`spec/atom.md`](https://github.com/mjooln/mjooln/blob/main/spec/atom.md).

### `AtomFolder`: a folder you can find by name, from anywhere

```python
from mjooln import AtomFolder

af = AtomFolder.register("~/projects/my_data")
af.file("readme.txt").write("hello")

# ... later, from anywhere, without knowing the path:
same_af = AtomFolder.get("my_data")
[f.name for f in same_af.list()]
# ['readme.txt']
```

`AtomFolder` is a subclass of `Folder`, so it behaves like one -- `list()`,
`file()`, `walk()`, etc. all work directly on it.

### `Folder` and `File`: everyday file handling

```python
from mjooln import Folder

fo = Folder("~/projects/my_data")
fi = fo.file("data.json")
fi.write_json({"hello": "world"})
fi.read_json()
# {'hello': 'world'}

fi = fi.compress()  # data.json.gz
fi.checksum()        # sha256 hex digest
```

### `AtomFile`: files whose stub is an `Atom`

```python
from mjooln import AtomFile, Atom

fi = AtomFile.new(fo, Atom("sensor"), "json")
fi.write_json({"hello": "world"})

fi.atom          # the Atom this file's stub is
fi.extensions    # ['json']

list(fo.atom_files())  # -> [AtomFile(...)]
```

### `Store`: add files, get them back by atom

```python
from mjooln import Atom, Store

store = Store.create("~/projects/notes")                     # depth="day" by default
stored = store.add("~/inbox/draft.md", Atom("notes__daily"))  # copy in under a new atom
store.get(stored.atom, "~/outbox")                      # copy out (move=True to move)
list(store)        # [atom], in time order

Store.named("notes")  # find it by name later, from anywhere
```

### Command line

The same verbs from a terminal, as `mjooln <noun> <verb>`:

```bash
mjooln store create ~/projects/notes          # prints the store folder
atom=$(mjooln atom new notes__daily)          # a new atom
mjooln store add notes ~/inbox/draft.md --atom "$atom"
mjooln store list notes                       # atoms, in time order
mjooln store list notes --start 2026-12-26    # from a date or time (--end too)
mjooln store path notes "$atom"               # where it is stored, nothing copied
mjooln atom find todo.md | mjooln atom parse  # atoms in a file, with their parts
mjooln store get notes "$atom" ~/outbox/      # copy out (--move to move)
```

A store is named by its way (`notes`) or by a path (`./notes`, `~/x`).
Results go to stdout one per line (`--json` for JSON lines), messages
to stderr. Exit codes: 0 success, 1 failure, 2 usage error. Nothing is
replaced or deleted without a flag (`--overwrite`, `--move`,
`--multiple`), and nothing prompts. `mjooln <noun> <verb> --help`
lists the options.

[`examples/end-to-end.sh`](https://github.com/mjooln/mjooln/blob/main/examples/end-to-end.sh) runs the whole
round trip: store a file under an atom, mention the atom in a note,
find it there from another process and get the same bytes back. CI
runs it against the built package.

## Modules

- [`core`](https://github.com/mjooln/mjooln/blob/main/src/mjooln/core/README.md)
  — `Atom`, `Toml`, settings, exceptions
- [`filesystem`](https://github.com/mjooln/mjooln/blob/main/src/mjooln/filesystem/README.md)
  — `Path`, `Folder`, `File`, `AtomFile`, `AtomFolder`, `Serializer`, `Compressor`
- [`encryption`](https://github.com/mjooln/mjooln/blob/main/src/mjooln/encryption/README.md)
  — `Cipher`, `MasterKey`, `KeyFile` (optional, `pip install mjooln[encryption]`)
- [`store`](https://github.com/mjooln/mjooln/blob/main/src/mjooln/store/README.md)
  — `Store`

See [`docs/PRINCIPLES.md`](https://github.com/mjooln/mjooln/blob/main/docs/PRINCIPLES.md) for the design rationale
behind the project.

## License

Apache-2.0. See [LICENSE](https://github.com/mjooln/mjooln/blob/main/LICENSE).

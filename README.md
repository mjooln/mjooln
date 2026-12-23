# mjooln

*Self-describing identifiers and filesystem-native storage for
local-first applications, data pipelines and AI agents.*

[![PyPI](https://img.shields.io/pypi/v/mjooln.svg)](https://pypi.org/project/mjooln/)
[![Python versions](https://img.shields.io/pypi/pyversions/mjooln.svg)](https://pypi.org/project/mjooln/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![pipeline status](https://gitlab.com/vemundaa/mjooln/badges/master/pipeline.svg)](https://gitlab.com/vemundaa/mjooln/-/commits/master)

mjooln is built around two concepts:

- **`Atom`** — an immutable, self-describing identifier combining time,
  semantic classification and identity into a single, human-readable
  string. Atoms are chronologically sortable, suitable for filenames and
  recognizable in arbitrary text.
- **`Store`** — a filesystem-native storage system that organizes and
  retrieves files by their Atom. The storage location is derived
  directly from the identifier, without requiring a database or a
  separate index.

> **Atom gives information an identity. Store gives it a home.**

## Example

Store a file under a new atom, mention the atom in a note, and get the
file back later from the note alone:

```bash
mjooln store create ~/reports
atom=$(mjooln atom new reports__weekly)
mjooln store add reports week52.csv --atom "$atom"
echo "Data for week 52: [$atom]" >> notes.md

# Later, in another process or on another day
found=$(mjooln atom find notes.md)
mjooln store get reports "$found" out/
```

The atom reads as time, way and space:

```
20261223T130841u713512Z___reports__weekly___A74962BB_6232_48FC_8B04_62BA111E3C9A
```

and the file lives at
`~/reports/2026/12/23/reports/weekly/<atom>.csv`: plain files and
folders, readable without mjooln. The same steps work from Python
(see [Quickstart](#quickstart)). [`examples/end-to-end.sh`](examples/end-to-end.sh)
runs the whole round trip, and CI runs it on every change.

## When to use it

- **Plain files are enough** when you name a few files yourself and
  nothing else refers to them.
- **mjooln helps** when files need an identity that other text can
  point to (notes, logs, messages, agent output), when time order
  matters, and when several processes add files without a service to
  coordinate them.
- **Add SQLite as an index** when queries on metadata dominate: by tag,
  by value, or across many stores. A store looks files up only by atom
  and lists them in time order. Keep a table keyed by atom next to it,
  and rebuild it from the store whenever needed. The files stay the
  source of truth; the index can be deleted and rebuilt.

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

The format is specified in [`spec/atom.md`](spec/atom.md).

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
mjooln atom find todo.md | mjooln atom parse  # atoms in a file, with their parts
mjooln store get notes "$atom" ~/outbox/      # copy out (--move to move)
```

A store is named by its way (`notes`) or by a path (`./notes`, `~/x`).
Results go to stdout one per line (`--json` for JSON lines), messages
to stderr. Exit codes: 0 success, 1 failure, 2 usage error. Nothing is
replaced or deleted without a flag (`--overwrite`, `--move`,
`--multiple`), and nothing prompts. `mjooln <noun> <verb> --help`
lists the options.

[`examples/end-to-end.sh`](examples/end-to-end.sh) runs the whole
round trip: store a file under an atom, mention the atom in a note,
find it there from another process and get the same bytes back. CI
runs it against the built package.

## Modules

- [`core`](https://gitlab.com/vemundaa/mjooln/-/blob/master/src/mjooln/core/README.md)
  — `Atom`, `Toml`, settings, exceptions
- [`filesystem`](https://gitlab.com/vemundaa/mjooln/-/blob/master/src/mjooln/filesystem/README.md)
  — `Path`, `Folder`, `File`, `AtomFile`, `AtomFolder`, `Serializer`, `Compressor`
- [`encryption`](https://gitlab.com/vemundaa/mjooln/-/blob/master/src/mjooln/encryption/README.md)
  — `Cipher`, `MasterKey`, `KeyFile` (optional, `pip install mjooln[encryption]`)
- [`store`](https://gitlab.com/vemundaa/mjooln/-/blob/master/src/mjooln/store/README.md)
  — `Store`

See [`docs/PRINCIPLES.md`](docs/PRINCIPLES.md) for the design rationale
behind the project.

## License

Apache-2.0. See [LICENSE](LICENSE).

# `mjooln.filesystem`

File and folder handling: `Path`, `Folder`, `File`, `AtomFile`, `AtomFolder`,
plus the `Serializer` and `Compressor` helpers used internally by `File`.

## `Path`

A `str` subclass wrapping a normalized, absolute path (expands `~`,
resolves relative paths). `Folder` and `File` both extend it.

```python
from mjooln import Path

p = Path("~/projects")
p.exists()
p.modified()   # UTC-aware datetime
```

## `Folder`

```python
from mjooln import Folder

fo = Folder("~/projects/my_data")
fo.create()

fi = fo.file("data.json")           # File in this folder
fo.list()                            # files + folders (hidden excluded)
fo.list_files()
fo.list_folders()
list(fo.walk())                      # recursive generator

for tmp in [Folder.temp()]:          # or: with Folder.temp_context() as tmp:
    ...
```

`Folder.atom_files()` yields `AtomFile` instances (files whose full name
matches the `AtomFile` grammar) and `Folder.atoms()` the atoms they carry --
useful for atom-organized storage.

## `File`

```python
fi = fo.file("data.json")
fi.write_json({"hello": "world"})
fi.read_json()
# {'hello': 'world'}

fi = fi.compress()      # -> data.json.gz (new File instance, delete_original=True by default)
fi = fi.decompress()    # -> data.json
fi.checksum()            # sha256 hex digest by default

backup = fo.append("backup")
backup.create()
fi.copy(backup)          # copy into another folder
```

YAML support requires the `yaml` extra:

```bash
pip install mjooln[yaml]
```

```python
fi.write_yaml({"hello": "world"})
fi.read_yaml()
```

Encryption requires the `encryption` extra — see
[`mjooln.encryption`](https://gitlab.com/vemundaa/mjooln/-/blob/master/src/mjooln/encryption/README.md):

```python
fi = fi.encrypt(key)          # -> *.mjc (Cipher envelope)
fi.read(key=key)
fi = fi.decrypt(key)
```

`key` may be raw/base64 bytes or an unlocked `MasterKey`; `read()`/
`write()` also accept `password=`. Whole folders can be encrypted
recursively with `Folder.encrypt(key)` / `Folder.decrypt(key)` (hidden
entries such as `.git` are skipped).

## `AtomFile`

A `File` whose name is structurally an `Atom`, optionally followed by a
data extension, a compression extension (`gz`/`bz2`/`xz`) and an
encryption extension (`mjc`), in strict order -- e.g. `<atom>`,
`<atom>.json`, `<atom>.json.gz.mjc`. A bare `<atom>` with no extensions is
valid but cannot carry compression or encryption. By convention a bare
`<atom>` file has no contents (an extension means there is content, and
says how to read it); this is not enforced. Constructing one from a
name that doesn't match the grammar raises `FileError`.

```python
from mjooln import Atom, AtomFile

fi = AtomFile.build(fo, Atom("sensor"), data_extension="json")
fi.atom          # the Atom the name is built from
fi.extension     # 'json' -- the data extension only, never gz/mjc
fi.compression   # 'gz' / 'bz2' / 'xz' or None
fi.encryption    # 'mjc' or None
AtomFile.matches(fi.name)   # validity check without constructing
```

`extension` overrides `File.extension`, which returns the last extension
regardless of whether it is a compression or encryption suffix.

## `AtomFolder`

An `AtomFolder` is a `Folder` that carries a persistent identity (`.atom`),
independent of its path, and can be found by its *way* from anywhere via a
central registry kept at `~/.mjooln/atom/<way>`. The way defaults to the
folder's name, but can be set independently with
`AtomFolder.make(folder, way=...)`; it's exposed as `af.way` (distinct from
`af.name`, the path basename).

```python
from mjooln import AtomFolder

af = AtomFolder.make("~/projects/my_data")   # turns a folder into an atom folder
af.file("readme.txt").write("hello")
af.way                                       # 'my_data'

AtomFolder.is_atom_folder("~/projects/my_data")  # True
AtomFolder.get("my_data")                        # resolve by way, from anywhere
AtomFolder.search("~/projects")                  # find all atom folders under a root

af.empty()                               # wipe contents, atom folder status is preserved
af.unmake()                              # strip atom folder status; contents untouched
```

Because `AtomFolder` extends `Folder`, it works like a regular folder --
`af.list()`, `af.file(...)`, `af.walk()` all work directly, and
the hidden `.atom` marker folder is excluded from listings like any
other hidden entry.

`af.empty()` overrides `Folder.empty()`: it still recursively deletes
everything in the folder, but restores the local registry files afterward
(plain `Folder.empty()` would otherwise wipe the hidden `.atom` marker
along with everything else). `af.unmake()`
only removes the local and central registry -- the folder and *all* of
its contents, including any other hidden files, are left untouched.

`AtomFolder.make()` raises `AtomFolderError` if the chosen way is already
registered to a *different* folder — this guards against two unrelated
folders silently colliding on the same way in the central registry.

Registry files are atom files with the `path` extension (`<atom>.path`),
containing the folder's path. A local registry file with any other
extension is opaque configuration and is not read as a path.

## `Serializer` / `Compressor`

`Serializer` provides the JSON/YAML (de)serialization used by `File`.
`Compressor` provides streaming compression/decompression for `gz`,
`bz2`, and `xz`. Both are used internally by `File` and rarely need to be
used directly.

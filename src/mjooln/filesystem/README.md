# `mjooln.filesystem`

File and folder handling: `Path`, `Folder`, `File`, `Store`, plus the
`Serializer` and `Compressor` helpers used internally by `File`.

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

`Folder.atom_files()` / `Folder.atoms()` yield only the files whose stub
(name minus extensions) matches `Atom` — useful for atom-organized storage.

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

## `Store`

A `Store` is a `Folder` that carries a persistent identity (`.atom`),
independent of its path, and can be found by name from anywhere via a
central registry kept at `~/.mjooln/store/<name>`.

```python
from mjooln import Store

store = Store.make("~/projects/my_data")   # turns a folder into a store
store.file("readme.txt").write("hello")

Store.is_store("~/projects/my_data")        # True
Store.get("my_data")                        # resolve by name, from anywhere
Store.search("~/projects")                  # find all stores under a root

store.empty()                               # wipe contents, store status is preserved
store.unmake()                              # strip store status; contents untouched
```

Because `Store` extends `Folder`, it works like a regular folder --
`store.list()`, `store.file(...)`, `store.walk()` all work directly, and
the hidden `.store` marker folder is excluded from listings like any
other hidden entry.

`store.empty()` overrides `Folder.empty()`: it still recursively deletes
everything in the folder, but restores the store's identity from the
central registry afterward (plain `Folder.empty()` would otherwise wipe
the hidden `.store` marker along with everything else). `store.unmake()`
only removes the local and central registry -- the folder and *all* of
its contents, including any other hidden files, are left untouched.

`Store.make()` raises `StoreError` if the chosen name is already
registered to a *different* folder — this guards against two unrelated
folders silently colliding on the same name in the central registry.

## `Serializer` / `Compressor`

`Serializer` provides the JSON/YAML (de)serialization used by `File`.
`Compressor` provides streaming compression/decompression for `gz`,
`bz2`, and `xz`. Both are used internally by `File` and rarely need to be
used directly.

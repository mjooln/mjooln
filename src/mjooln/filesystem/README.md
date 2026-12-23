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

fi = fi.compress()      # -> data.json.gz (new File; the original is kept unless delete_original=True)
fi = fi.decompress()    # -> data.json
fi.checksum()            # sha256 hex digest by default

fi = File.new(fo, "notes", "md")        # notes.md in fo; nothing created yet
fi.write("# Notes")
```

`move()` and `copy()` take the full new path (str or `File`) as their first
argument, or keywords that replace single parts of the name -- on top of
that path, or of the file itself: `folder`, `stub`, `extensions` (replaces
all of them; `[]` removes them) and `hidden`. Missing folders are created.
Both raise `FileError` if the target is the file itself, or if it exists
and `overwrite` is False. A copy is written to a temporary file and
renamed into place, so the target never holds a partial copy.

```python
fi = fi.move(stub="todo")                # rename in place: todo.md
fi = fi.move(hidden=True)                # .todo.md
fi = fi.move(extensions=["txt"], hidden=False)  # todo.txt
fi.copy(folder=fo / "backup")            # backup/todo.txt
fi.copy("/tmp/elsewhere/todo.txt")       # full path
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
entries such as `.git` and symbolic links are skipped).

`encrypt`, `decrypt`, `compress`, `decompress` and `copy` write the new
file through a private temporary file with a random name, then rename it
into place, so a symlink at the target is replaced, never written
through. The new file keeps the source's permissions. `encrypt`,
`decrypt`, `compress`, `decompress`, `copy` and `move` refuse a source
that is a symbolic link (`FileError`; resolve it with
`os.path.realpath` first if you mean to copy what it points to). The
source is opened without following links where the platform supports
it, so it cannot be swapped for a link after the check. The *folder* a
file is written to is trusted: a symlinked output folder is followed,
so don't write into folders that others can replace. `decrypt` removes only the trailing `.mjc`;
`is_encrypted` is true only when `.mjc` is the last extension.

## `AtomFile`

A `File` whose stub is an `Atom`: `[.]<atom>[.<extension>...]`. The
leading dot (hidden) and the extensions are free; only the stub is
checked. What extensions mean is up to the user, or to an `Store`
through its configuration. By convention a bare `<atom>` file has no
contents; this is not enforced. Constructing one from a name whose stub
is not an atom raises `FileError`.

```python
from mjooln import Atom, AtomFile

fi = AtomFile.new(fo, Atom("sensor"), "json")   # <atom>.json
fi.atom                      # the Atom the stub is
fi.extensions                # ['json'] (inherited from File)
AtomFile.matches(fi.name)    # validity check without constructing
fi.move(extensions=["md"])   # still an AtomFile; a non-atom stub gives a File
```

## `AtomFolder`

An `AtomFolder` is a `Folder` that carries a persistent identity (`.atom`),
independent of its path, and can be found by its *way* from anywhere via a
central registry kept at `~/.mjooln/atom/<way>`. The way defaults to the
folder's name, but can be set independently with
`AtomFolder.register(folder, way=...)`; it's exposed as `af.way` (distinct from
`af.name`, the path basename).

```python
from mjooln import AtomFolder

af = AtomFolder.register("~/projects/my_data")   # turns a folder into an atom folder
af.file("readme.txt").write("hello")
af.way                                       # 'my_data'

AtomFolder.is_atom_folder("~/projects/my_data")  # True
AtomFolder.get("my_data")                        # resolve by way, from anywhere
AtomFolder.search("~/projects")                  # find atom folders under a root (no side effects)

af.empty()                               # wipe contents, atom folder status is preserved
af.unregister()                              # strip atom folder status; contents untouched
```

Because `AtomFolder` extends `Folder`, it works like a regular folder --
`af.list()`, `af.file(...)`, `af.walk()` all work directly, and
the hidden `.atom` marker folder is excluded from listings like any
other hidden entry.

`af.empty()` overrides `Folder.empty()`: it still recursively deletes
everything in the folder, but restores the `.atom` files afterward (plain
`Folder.empty()` would otherwise wipe them along with everything else).
`af.unregister()` removes the local `.atom` folder, and the central registry
entry if it points here -- the folder and *all* of its other contents are
left untouched.

### Records

- **Local, `.atom/`**: the folder's identity. `register()` writes an empty,
  bare `<atom>` marker file. Configuration revisions are
  `<atom>.<extension>` with the same way and space and a new time.
  `af.atom` is the latest atom file there.
- **Central, `~/.mjooln/atom/<way>/`**: `<atom>.path` files holding the
  folder's absolute path. The latest valid one says where the folder is;
  records that are not a single absolute path are skipped. Folders are
  created owner-only (`0o700`), records `0o600`. A warning is logged,
  on write and on read, if the mjooln home, the registry root or a way's
  folder is writable by other users or owned by another user. `AtomFolder.get()` and
  `Store.named()` trust this registry: anyone who can write it can
  redirect them.
- `search()` only reads: it neither registers the folders it finds nor
  repairs their `.atom`. Opening a folder with `AtomFolder(path)` does
  both.

### Configuration

Any atom folder can carry configuration as text. The latest revision is
the current one, whatever its extension; the extension says how to read
it. Interpreting the content is up to the caller (an `Store` reads
its own).

```python
af.write_config("json", '{"retention": 30}')   # new revision, returns its AtomFile
af.read_config()        # '{"retention": 30}', or None if there is none
af.config_file          # the latest revision's AtomFile, or None
af.config_files()       # kept revisions, oldest first
```

### Moving and collisions

The local `.atom` folder is the truth. A moved atom folder is found again
once it is opened at its new path (`AtomFolder(new_path)`): if the
registered path no longer holds an atom folder with the same way, the
central registry is updated. Until then, `AtomFolder.get(way)` raises
`AtomFolderError` with a hint, and `get_all()` skips the entry.

If the registered path still holds an atom folder with the same way, the
way is taken: `register()` and opening raise `AtomFolderError`. This also
catches a copied atom folder.

### Retention

Old records are trimmed on write, never on read: after a new config
revision or path record, `_prune()` chooses which records of that kind
(config revisions of any extension, or path records) to delete. The
default keeps the newest ten. A subclass can override
`_prune()` to change retention. The bare marker is never trimmed.

## `Serializer` / `Compressor`

`Serializer` provides the JSON/YAML (de)serialization used by `File`.
`Compressor` provides streaming compression/decompression for `gz`,
`bz2`, and `xz`. Both are used internally by `File` and rarely need to be
used directly.

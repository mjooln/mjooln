# `mjooln.store`

## `AtomStore`

A file store: files are added and got by atom. The store's name is its
way. It holds an `AtomFolder` (`store.folder`) rather than being one, so
a store is not a path. The store does not read files: no parsing,
compression or encryption.

```python
from mjooln import AtomStore

store = AtomStore.make("~/data/notes")              # way 'notes', depth 'day'
AtomStore.make("~/data/ticks", way="ticks", depth="minute")

AtomStore.named("notes")       # resolve by way; None if unknown
AtomStore.search("~/data")     # all stores under a root (other atom folders skipped)
AtomStore("~/data/notes")      # open directly
```

`AtomStore.named()` and `AtomStore()` raise `AtomStoreError` if the way
or folder is an atom folder that is not a store. `AtomFolder.search()`
and `AtomFolder.get()` still return stores, as plain `AtomFolder`.

### Configuration

The configuration is a JSON atom file in the store's `.atom` folder
(`<atom>.json`), set when the store is made:

```json
{"version": 1, "depth": "day"}
```

- `depth`: the finest time folder level: `year`, `month`, `day`
  (default), `hour`, `minute` or `second`.
- `version`: the config format. Stores in an older format (TOML, flat
  layout) are not read.

### Layout

```
<store>/<YYYY>/<MM>/<DD>[/<hh>[/<mm>[/<ss>]]]/<strand1>/<strand2>/.../<atom>[.<ext>...]
```

Time folders come from the atom's time in UTC, down to the configured
depth; then one folder per strand of the way. The file is named by the
atom, with whatever extensions the added file had. Extensions mean
nothing to the store: the atom alone identifies a stored file.

### Files

```python
stored = store.add("~/inbox/draft.md", "notes__daily")  # way string: new atom
store.add("~/inbox/draft.md", atom)                     # or a full Atom
store.add(atom_file)                                    # atom from the file's stub
store.add(path, atom, move=True)                        # move in instead of copy
store.add(path, atom, overwrite=True)                   # replace the same name

store.exists(atom)                       # True
store.get(atom, "~/outbox")              # copy out; returns the new AtomFile
store.get(atom, "~/outbox", move=True)   # move out
store.get(atom, "~/outbox", multiple=True)  # list of every file with the atom
store.remove(atom)
store.remove(atom, multiple=True)  # every file with the atom
```

- `add` returns the stored `AtomFile`. Without an `atom` argument, the
  file's stub must be an atom. It raises `AtomStoreError` if the file is
  missing, a symbolic link, or already inside the store (links
  resolved), there is no atom, or the atom is already stored (under any extension). `overwrite=True` only replaces a stored file with the same
  name: if the atom is stored under other extensions, `add` raises, and
  the atom must be removed first.
- Writes go through a temporary file that is renamed into place (a move
  on the same file system is a rename), so a crash never leaves a partial
  file under an atom's name. A failed add leaves no folders behind.
- `get` puts files into the *target* folder (created if missing) under
  their stored names. The target folder must be trusted: a symlinked
  target folder is followed. It raises `AtomStoreError` if the atom is not
  stored, or if several files share it (for example `x.md` and `x.txt`)
  and `multiple` is False, or if the target is the store folder or inside
  it (links resolved); `FileError` if the target file exists.
- `remove` deletes the file with the atom and any folders left empty.
  Like `get`, it raises `AtomStoreError` if the atom is not stored, or if
  several files share it and `multiple` is False.
- Atoms can be given as `Atom` or as the full atom string.

### Iteration

`for atom in store` yields the stored atoms in time order (then way, then
space), walking the time folders in order. An atom stored with several
extensions counts once. Anything else is skipped rather than raising:
hidden files and folders (including temporary files), folders that are
not time folders, names that are not atoms, and atom files that are not
where their atom puts them.

Not yet implemented: time navigation (first, last, range), changing the
depth of an existing store, reading, compression and encryption.

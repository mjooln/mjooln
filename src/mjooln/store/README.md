# `mjooln.store`

## `Store`

A file store: files are added and got by atom. The store's name is its
way. It holds an `AtomFolder` (`store.folder`) rather than being one, so
a store is not a path. The store does not read files: no parsing,
compression or encryption (mjooln does not encrypt; use a tool such as
age on the files).

```python
from mjooln import Store

store = Store.create("~/data/notes")              # way 'notes', depth 'day'
Store.create("~/data/ticks", way="ticks", depth="minute")

Store.named("notes")       # resolve by way; None if unknown
Store.search("~/data")     # all stores under a root (other atom folders skipped)
Store("~/data/notes")      # open directly
```

`Store.named()` and `Store()` raise `StoreError` if the way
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
stored = store.add("~/inbox/draft.md", Atom("notes__daily"))  # new atom
store.add("~/inbox/draft.md", str(atom))                      # or a complete atom string
store.add(atom_file)                                    # atom from the file's stub
store.add(path, atom, move=True)                        # move in instead of copy
store.add(path, atom, overwrite=True)                   # replace the same name

store.exists(atom)                       # True
store.exists(atom, "csv")                # True if <atom>.csv is stored
store.get(atom)                          # copy out to the current folder
store.get(atom, "~/outbox")              # copy out to a folder
store.get(atom, File("~/report.csv"))    # copy out to an exact file path
store.get(atom, "~/outbox", move=True)   # move out
store.get(atom, extension="1.csv")       # pick <atom>.1.csv
store.get(atom, "~/outbox", multiple=True)  # list of every file with the atom
store.path(atom)                         # where it is stored, nothing copied
store.path(atom, "json")                 # pick <atom>.json
store.remove(atom)
store.remove(atom, "csv")                # only <atom>.csv
store.remove(atom, multiple=True)        # every file with the atom
```

- `add` returns the stored `AtomFile`. Without an `atom` argument, the
  file's stub must be an atom. It raises `StoreError` if the file is
  missing, a symbolic link, or already inside the store (links
  resolved), or there is no atom. One atom may hold several files with
  different extensions (`<atom>.csv`, `<atom>.json`, `<atom>.1.csv`).
  If the same file name is already stored: identical content returns the
  stored file with a warning (a retry), different content raises, unless
  `overwrite=True`, which replaces that one file. Of two concurrent
  writers, exactly one writes.
- Writes go through a temporary file that is renamed into place (a move
  on the same file system is a rename), so a crash never leaves a partial
  file under an atom's name. A failed add leaves no folders behind.
- `get` puts files into the *target* folder (default the current folder,
  created if missing) under their stored names, or, with a `File`
  target, at that exact path. The target folder must be trusted: a
  symlinked target folder is followed. `extension` picks one file by its
  whole extension part (`"csv"` is `<atom>.csv`, `"1.csv"` is
  `<atom>.1.csv`, `""` no extension); `None` (default) means any. It
  raises `StoreError` if nothing matches, if several files match and
  `multiple` is False, or if the target is the store folder or inside it
  (links resolved); `FileError` if the target file exists.
- `remove` deletes the matching file and any folders left empty.
  `extension` and `multiple` work as in `get`.
- `path` returns the stored `AtomFile` in place, without copying, moving
  or reading it; `extension` and `multiple` work as in `get`. Treat the
  file as read-only: change the store through `add`, `get` and `remove`.
- Atoms can be given as `Atom` or as the full atom string.

### Iteration

`for atom in store` yields the stored atoms in time order (then way, then
space), walking the time folders in order. An atom stored with several
extensions counts once. Anything else is skipped rather than raising:
hidden files and folders (including temporary files), folders that are
not time folders, names that are not atoms, and atom files that are not
where their atom puts them.

`store.between(start=None, end=None)` yields the atoms with
`start <= atom < end`, in the same order. Leave out a bound for "from"
or "before":

```python
from datetime import datetime, timedelta, timezone

day = datetime(2026, 12, 26, tzinfo=timezone.utc)
store.between(day, day + timedelta(days=1))   # exactly that day (UTC)
store.between(start=day)                      # from that instant on
store.between(end=atom)                       # everything before an atom
```

A bound is an `Atom`, a complete atom string, or a timezone-aware
`datetime`, which stands for the earliest possible atom at that instant;
so consecutive ranges never overlap or leave a gap. Time folders outside
the range are skipped without being read, so a narrow range stays fast in
a large store. A naive `datetime` raises `StoreError`.

Not yet implemented: an index, changing the depth of an existing store,
reading and compression.

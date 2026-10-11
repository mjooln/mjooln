# `mjooln.store`

## `AtomStore`

An atom folder with a configuration. The store's name is its way. It holds
an `AtomFolder` (`store.folder`) rather than being one, so a store is not
a path.

```python
from mjooln import AtomStore

store = AtomStore.make("~/data/sensor", extension="json", compression="gz")
store.way                      # 'sensor'
store.config.extension         # 'json'
store.config.compression       # 'gz' or None

AtomStore.get("sensor")        # resolve by way; None if unknown
AtomStore.search("~/data")     # all stores under a root (plain atom folders skipped)
AtomStore("~/data/sensor")     # open directly
```

`AtomStore.get()` and `AtomStore()` raise `AtomStoreError` if the way or
folder is a plain atom folder. `AtomFolder.search()` and
`AtomFolder.get()` still return stores, as plain `AtomFolder`.

### Configuration

The configuration is a TOML atom file in the store's `.atom` folder
(`<atom>.toml`):

```toml
extension = "json"
compression = "gz"   # optional
```

Each revision has the store's way and space and a new time, and the
central registry gets a matching `<atom>.path`. The last ten revisions are
kept. The store atom's space is fixed for the life of the store.

### Data

Every file in a store has the store's extension. Files are named
`<atom>.<extension>[.<compression>]` and sit directly in the store
folder. Reads are tolerant: `fetch`, `exists` and `remove` find a file
under any compression, so data written before a config change stays
reachable.

```python
store = AtomStore.make("~/data/sensor", extension="json", compression="gz")

atom = store.put("house__kitchen__temp", {"t": 21.5})  # way string: new atom
store.put(atom2, {"t": 22.0})                           # or a full Atom
store.fetch(atom)                                       # {'t': 21.5}
store.exists(atom)                                      # True
store.remove(atom)
```

- `json` and `yaml` stores take and return a dict (`yaml` needs
  `mjooln[yaml]`). Any other extension takes str or bytes, written as is;
  `fetch` returns str, or bytes with `binary=True`.
- `put` raises `AtomStoreError` if the atom is already stored or the data
  does not fit the extension. `fetch` and `remove` raise it if the atom is
  not stored.
- Fetching, checking and removing take the full `Atom`.

### Iteration

`for atom in store` yields the stored atoms in time order (then way, then
space). Anything that is not store data is skipped rather than raising:
hidden files, subfolders, names that are not atoms, other extensions and
encrypted files. A compressed and an uncompressed copy of the same atom
count once. A folder with more than 10 000 files logs a warning, since
listing reads and sorts all of them.

Not yet implemented: subfolder layout, and encryption.

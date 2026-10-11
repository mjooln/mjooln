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

Not yet implemented: reading and writing data, subfolder layout, and
encryption.

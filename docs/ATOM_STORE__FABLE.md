# AtomStore — a take

My reading of [ATOM_STORE.md](ATOM_STORE.md), grounded in what already
exists in the codebase (`AtomFolder`, `AtomFile`, `Toml`, `KeyFile`/
`MasterKey`) and the principles in [PRINCIPLES.md](PRINCIPLES.md).

## The one-sentence version

An `AtomStore` is a folder with `AtomFolder` identity plus a *policy*:
the policy is a TOML file living in the `.atom` marker, and every write
goes through the store so the policy can be enforced (allowed
extensions, way shape, compression, encryption, subfolder layout,
storage flavour). Reads should tolerate anything that matches the
`AtomFile` grammar.

## What I agree with

**Reusing the AtomFolder identity mechanism is right.** The `.atom`
marker already gives a folder a persistent identity and a central
registry entry. A store is the same thing plus configuration — there is
no need for a second identity mechanism. `AtomStore.make(folder,
**policy)` should delegate to `AtomFolder.make()` and then write the
policy file. Whether `AtomStore` should *inherit* from `AtomFolder` is a
separate question — see §7.

**Policy as TOML in `.atom` is right.** It follows principle #1
(builtins only — `Toml` already reads with `tomllib` and writes with the
built-in serializer) and principle #2 (no initialization step; the store
is fully described by what's on disk). A store found by `search()` or
`get()` is immediately usable because its policy travels with it.

**Deriving subfolders from the atom is the killer feature.** Principle #6
already promises this: "the relative folder path can be determined from
the file name directly." The atom carries time and a way made of strands
— everything a layout needs. The store just makes it automatic.

## Where I'd push back or sharpen

### 1. Enforce on write, tolerate on read

The doc says "allows only AtomFiles to be stored." I'd interpret that as
*write-path* enforcement: `store.put(...)`/`store.write(...)` validates
extension, applies compression/encryption per policy, and computes the
subfolder. But `store.atoms()` / iteration should simply skip (or
optionally report) non-conforming files rather than error. Stores live on
real filesystems; a stray `.DS_Store` must not break iteration. A
separate `store.check()` (CLI: `mjooln store check`) can do strict
validation for those who want it.

### 2. Policy should be small and closed, not a framework

Resist the temptation to make layout a mini-language. A handful of named
layout tokens covers the realistic cases:

```toml
[store]
kind = "series"                     # or "registry"; see §6
extensions = ["json", "csv"]        # whitelist; empty/absent = allow any
compression = "gz"                  # or "none"; applied on put()
encryption = false                  # see §8

[store.way]
# Constraints on the way itself, checked on put().
strands = 3                         # exact strand count (absent = any)
first_strand = "sensor_data"        # required first strand (absent = any)

[store.layout]
# Ordered list of tokens; each token becomes one path segment.
# strand:N  -> the Nth strand of the way (house__kitchen__temp)
# year, month, day  -> from the atom's time (2025, 04, 02)
# date              -> compact form (20250402)
# extension         -> data extension (never gz/bz2/xz/mjc)
segments = ["strand:1", "year", "month"]
```

That's it. `strand:N`, `year`, `month`, `day`, `date`, `extension`, and
maybe `hour`. If someone needs more, that's a signal to add a token, not
to add a templating engine. Crucially, *layout is advisory for reads*:
lookup by atom should first try the computed path, then fall back to a
walk — so changing the layout later doesn't orphan existing files (a
`store.relayout()` can migrate them lazily or eagerly).

On the way constraints: of the two, `first_strand` is the more useful,
and its best default is *the store name itself*. That turns the first
strand into a routing key — given a loose atom, a dispatcher can resolve
the target store with nothing but `AtomStore.get(atom.strands[0])` and
`put()` it, no lookup table needed. A fixed `strands` count is cheap to
add and worth having (it guarantees `strand:N` layout tokens can never
fail), but routing-by-first-strand is the feature that pays rent.

### 3. Compile the layout once, at open

The layout must not be interpreted per atom. Since policy is immutable
while a store handle is open, `AtomStore.__init__` (or first use) can
compile the token list once into two artifacts:

- **A path builder** — the tokens map to a plain format string, e.g.
  `["strand:1", "year", "month"]` →
  `"{s1}/{t:%Y}/{t:%m}"`. Building a path per atom is then a single
  `str.format`/f-string call on values the `Atom` already holds (its
  time is a `datetime`, its strands a list) — no parsing at all.
- **A matching regex** — the same tokens map 1:1 to regex fragments
  (`strand:N` → the word/strand pattern, `year` → `\d{4}`, …), joined
  with `/` and compiled once. This is used the other way: validating or
  recognizing existing relative paths during walks, `check()`, and
  `relayout()` without re-deriving anything per file.

This is the same trick `Atom` itself uses (`WAY_REGEX` is a compiled
class constant): grammar compiled once, matched many times. Per-atom
work on the write path becomes O(1) string formatting; per-file work on
the scan path becomes one `regex.match`.

### 4. The store owns naming; the caller owns data

The natural API is content-first:

```python
store = AtomStore.get("sensor_data")
atom = Atom("house__kitchen__temp")
store.put(atom, data)              # dict -> json, bytes -> raw; policy
                                   # decides compression/encryption
data = store.fetch(atom)           # inverse: decrypt, decompress,
                                   # deserialize — caller gets data back
store.exists(atom)
store.remove(atom)
for atom in store:                 # iterate atoms, not paths
    ...
```

Paths become an implementation detail. `AtomFile.build()` already
constructs the name; the store adds the folder. This is what makes the
blob-store future workable (see §9): `put`/`fetch`/`exists`/`remove`/
iterate is exactly a blob interface.

### 5. Time is an index — expose it as one

When the layout contains time segments, the folder tree *is* a sorted
time index, and the store should exploit it rather than walk blindly:

```python
store.first()                       # oldest atom in the store
store.last()                        # newest atom
store.first(way="house__kitchen__temp")
store.range(start, end)             # atoms in [start, end), time order
for atom in store:                  # iteration is time-ordered
    ...
```

The implementation writes itself from the compiled layout (§3):
`first()` lists the year segment, takes the lexicographic minimum,
descends into it, takes the minimum month, and so on down to the file —
touching one directory per level instead of scanning the tree. Because
atom names sort chronologically (`20250402T...` is both the name prefix
and the timestamp), the final within-folder step is just `min()`/`max()`
on names. This matters twice over for blob stores: `list` with a
delimiter is exactly "list years, take the first, then the first
month …", and it's often the *only* efficient access pattern available
there. Designing `first()`/`last()`/`range()` around segment descent now
means the blob backend inherits them for free.

### 6. Two flavours: registry and series

The same mechanics serve two genuinely different storage disciplines,
and the policy should name which one a store is (`kind`):

- **`registry`** — the way is the key; the latest atom per way wins.
  `fetch(way)` resolves to the newest atom for that way; older
  generations are kept as history up to a retention limit and pruned on
  write. This is exactly the pattern `AtomFolder`'s own central registry
  already uses (`_MAX_REGISTRY_FILES`, latest-file-wins) — the flavour
  generalizes proven behaviour rather than inventing new.
- **`series`** — every atom is a data point; nothing supersedes
  anything. Here the problem inverts: duplicates (same way, same time,
  different space — e.g. a re-run ingest) are *anomalies*, so the store
  needs maintenance tooling instead of auto-pruning:
  `store.duplicates()` to report way+time collisions and
  `store.dedupe(keep="first")` to resolve them deliberately. Never
  auto-delete in a series store; data points are the product.

The flavour tweaks `fetch`'s key (way vs atom), what `put` does to
predecessors, and which cleanup tools apply — but the layout, policy,
encryption, and navigation machinery is shared. One class with a `kind`
switch is likely enough; only split into subclasses if the branches
multiply.

### 7. Compose, don't inherit

My first draft had `AtomStore(AtomFolder)`. On reflection: **hold an
AtomFolder, don't be one.** Most of the inherited surface is wrong for a
store — `file(name)`, `create()`, `/`-joins, `remove()`, `empty()`,
`encrypt()` all invite writes that bypass policy, and §9's rule that the
public API must never leak paths is impossible to keep while *being* a
`Folder` (which is itself a `str` subclass — an `AtomStore` should not
accidentally work as a path argument). Composition makes the guarantee
structural:

```python
store = AtomStore.get("sensor_data")   # store, not a path
store.folder                            # -> AtomFolder, explicit escape
                                        #    hatch for power users
```

The user who needs raw access opens the same directory as an
`AtomFolder` (or plain `Folder`) — deliberately stepping outside the
policy, which is fine, because it's visible. Sharing the `.atom` marker
means `AtomFolder.search()` still finds stores; `AtomStore.get()` can
tell a store from a plain atom folder by the presence of the policy
file. This also keeps the class honest as the future blob backend's
twin: neither has any business being a filesystem path.

### 8. Encryption: keep the key *reference* in the policy, never the key

The doc asks whether the master key "should stay in registry." My answer:
the *key file* can, the *key* must not — and specifically not in the
store's own `.atom` folder, because then the ciphertext and its key ship
together and encryption is decoration. What already exists composes
cleanly:

- Policy stores a key id / key file path:
  `encryption = { key = "~/.mjooln/keys/sensor_data.toml" }`
- That's a `KeyFile` — already password- or FIDO2-protected, already
  embeds its key id in every envelope so mismatches are reported.
- `store.unlock(password=...)` (or hardware touch) yields a `MasterKey`
  held in memory on the store instance; `put`/`fetch` use it. A locked
  store can still list and iterate — names are plaintext by design.

This gives "convenient password for simple use cases" for free, with a
hardware-key upgrade path, and no new crypto code.

### 9. Blob store: design for it, don't build it

The instinct in the doc is correct — keep it in mind, defer the work. The
design consequence to lock in *now* is only this: nothing in the public
`AtomStore` API may return or accept a `Path`/`File`/`Folder`. Atoms in,
data out. If that holds, a `BlobAtomStore` later is a second
implementation of the same five methods, its "registry without a
filesystem folder" being a central-registry entry whose policy says
`backend = "s3"` instead of pointing at a directory. If the API leaks
paths, the blob version becomes a permanent second-class citizen.

(One wrinkle worth noting early: `AtomFolder.get(name)` resolves names to
*paths*. A blob store has no path, so the central registry entry format
needs one optional field — a backend indicator — even in v1, so that v1
registries remain readable forever.)

### 10. What I would explicitly *not* do

- **No per-file metadata sidecars.** The atom *is* the metadata (time,
  way, space). If more is needed, it belongs inside the payload.
- **No store-level locking/concurrency machinery in v1.** Atom names are
  collision-free by construction (time + random space); registry
  retention and series dedupe (§6) are deliberate maintenance
  operations, not concurrency control.
- **No configurable separators or grammar overrides at the store level.**
  That door was just closed in the settings cleanup; don't reopen it.

## Suggested build order

1. `AtomStore.make/get/search` + policy TOML read/write (composition
   over `AtomFolder` + `Toml`).
2. `put`/`fetch`/`exists`/`remove`/iteration with extension and way
   constraints and compression policy.
3. Layout compilation (path builder + regex) and path computation, with
   walk fallback on read.
4. Time navigation: `first()`/`last()`/`range()` via segment descent;
   time-ordered iteration.
5. Flavours: `kind = "registry"` (latest-wins + retention) and
   `kind = "series"` (`duplicates()`/`dedupe()`).
6. `unlock()` + encryption policy via `KeyFile`/`MasterKey`.
7. `check()` and `relayout()` maintenance operations.
8. (Much later) blob backend behind the same interface.

Each step is shippable and testable on its own, and none of them blocks
the CLI (principle #4) — `mjooln store put/fetch/ls/check` maps 1:1 onto
the API above.

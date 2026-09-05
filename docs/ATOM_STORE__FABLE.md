# AtomStore — a take

My reading of [ATOM_STORE.md](ATOM_STORE.md), grounded in what already
exists in the codebase (`AtomFolder`, `AtomFile`, `Toml`, `KeyFile`/
`MasterKey`) and the principles in [PRINCIPLES.md](PRINCIPLES.md).

## The one-sentence version

An `AtomStore` is an `AtomFolder` with a *policy*: the policy is a TOML
file living in the `.atom` marker, and every write goes through the store
so the policy can be enforced (allowed extensions, compression,
encryption, subfolder layout). Reads should tolerate anything that
matches the `AtomFile` grammar.

## What I agree with

**Building on AtomFolder is right.** The `.atom` marker already gives a
folder a persistent identity and a central registry entry. A store is the
same thing plus configuration — there is no need for a second identity
mechanism. `AtomStore.make(folder, **policy)` should call
`AtomFolder.make()` and then write the policy file.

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
extensions = ["json", "csv"]        # whitelist; empty/absent = allow any
compression = "gz"                  # or "none"; applied on put()
encryption = false                  # see §4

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

### 3. The store owns naming; the caller owns data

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
blob-store future workable (see §5): `put`/`fetch`/`exists`/`remove`/
iterate is exactly a blob interface.

### 4. Encryption: keep the key *reference* in the policy, never the key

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

### 5. Blob store: design for it, don't build it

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

### 6. What I would explicitly *not* do

- **No per-file metadata sidecars.** The atom *is* the metadata (time,
  way, space). If more is needed, it belongs inside the payload.
- **No store-level locking/concurrency machinery in v1.** Atom names are
  collision-free by construction (time + random space); last-writer-wins
  on identical atoms is acceptable and honest for a local-filesystem
  tool.
- **No configurable separators or grammar overrides at the store level.**
  That door was just closed in the settings cleanup; don't reopen it.

## Suggested build order

1. `AtomStore.make/get/search` + policy TOML read/write (pure
   `AtomFolder` + `Toml` composition).
2. `put`/`fetch`/`exists`/`remove`/iteration with extension whitelist and
   compression policy.
3. Layout tokens + path computation, with walk fallback on read.
4. `unlock()` + encryption policy via `KeyFile`/`MasterKey`.
5. `check()` and `relayout()` maintenance operations.
6. (Much later) blob backend behind the same interface.

Each step is shippable and testable on its own, and none of them blocks
the CLI (principle #4) — `mjooln store put/fetch/ls/check` maps 1:1 onto
the API above.

# Filesystem Review: Deferred Design Decisions

Items from REVIEW.md that require architectural decisions before implementation.

---

## 1. Compress-then-encrypt order (inverted)

### Current behavior

`_write_compressed_and_encrypted`: plaintext → encrypt → gzip-wrap  
`_read_compressed_and_encrypted`: gzip-open → read → decrypt

This means gzip wraps already-encrypted (high-entropy) data, achieving near-zero
compression. The correct order is: compress → encrypt (write), decrypt → decompress (read).

### Why it's deferred

Fixing this is a **file format breaking change**. Any files written with the current
code cannot be read by the corrected code. Requires:

- A migration strategy or version marker in file extensions
- Decision on backward compatibility (support reading old format?)
- Coordination with any downstream users

### Recommended approach

1. Fix the order for new writes (compress then encrypt)
2. On read, try new order first; if decryption fails, fall back to old order
3. Or: bump file format version in extension (e.g. `.gz.aes2`)

---

## 2. File read/write hardcodes gzip

### Current behavior

`File._write_compressed()` and `_read_compressed()` use `gzip.open()` directly.
The `Compressor` class supports bz2 and xz, but `File` only uses gzip for
in-memory read/write operations.

`File.compress()` always appends `.gz`. The `COMPRESSOR__DEFAULT_COMPRESSION`
setting exists but only affects standalone `Compressor` usage.

### Why it's deferred

Requires deciding:

- Should `File.write()` auto-detect compression from extension? (e.g. `.bz2` → use bz2)
- Should `File.compress()` use the default compression setting?
- Memory limit settings (`FILE__COMPRESSOR_MEMORY_LIMIT`) — implement streaming
  threshold or remove the unused settings?

### Recommended approach

`File._write_compressed()` / `_read_compressed()` should detect the compression
extension and delegate to `Compressor.compress_bytes()` / `decompress_bytes()`.
`File.compress()` should use `COMPRESSOR__DEFAULT_COMPRESSION` for the extension.

---

## 3. Serializer dual JSON dependency

### Current behavior

`Serializer.json_dumps()` uses `simplejson` for human-readable and stdlib `json`
for compact mode. `json_loads()` uses `simplejson`.

### Why it's deferred

- Need to decide: drop `simplejson` entirely (stdlib `json` is sufficient) or
  keep it for specific features (e.g. `for_json` support, Decimal handling)?
- Removing `simplejson` is a dependency reduction but may break edge cases if
  users rely on simplejson-specific serialization behavior.

### Recommended approach

Drop `simplejson`. Stdlib `json` with `indent=2` and `sort_keys=True` produces
identical human-readable output. If Decimal support is needed, use a custom
encoder.

---

## 4. File.write()/read() **kwargs silently swallowed

### Current behavior

```python
def write(self, data, mode="w", crypt_key=None, password=None, **kwargs): ...
def read(self, mode="r", crypt_key=None, password=None, *args, **kwargs): ...
```

Extra kwargs are silently ignored, masking typos like `pasword='123'`.

### Why it's deferred

Removing `**kwargs` is technically a breaking change if anyone passes extra
kwargs intentionally (unlikely but possible). Also `write_json`, `write_yaml`,
`read_json`, `read_yaml` have the same pattern.

### Recommended approach

Remove `**kwargs` and `*args` from all read/write methods. If breakage is
reported, add back only the specific parameters needed.

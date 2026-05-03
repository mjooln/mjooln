# Filesystem Module Review

Review of classes in `mjooln/filesystem/`. Docstrings and tests excluded.

---

## Bugs

### P0 — Will crash at runtime

1. **`Archive.is_zip()`** calls `file.extensions()` as a method — but `File.extensions`
   is a **property**. → `TypeError` on any call.

2. **`Archive.zip_to_gz()`** calls `File.join(file.folder(), ...)` — `File` has no
   `join()` method (only `joinpath()` from pathlib), and `file.folder()` is called as
   a method but `folder` is a property. → `AttributeError` on any call. The entire
   `Archive` class is effectively broken.

3. **`Folder.list()` exception handler** uses `except FileError or PathError or FolderError`
   — `or` evaluates classes as truthy and returns the first, so this only catches
   `FileError`. Fix: `except (FileError, PathError, FolderError)`.

4. **`File.read_lines()`** breaks on the first empty/blank line (`if not ln: break`)
   instead of reading to EOF. Files with blank lines in the middle are silently
   truncated.

### P1 — Incorrect behavior

5. **`File._write_compressed_and_encrypted`** compresses *after* encrypting
   (plaintext → encrypt → gzip-wrap). Encrypted data is high-entropy, so
   gzip achieves near-zero compression. Correct order: compress then encrypt.

6. **`Folder.count()`** declares `include_hidden` parameter but never uses it —
   always counts all items.

7. **`Folder.temp_context()`** yields a `str` (from `tempfile.TemporaryDirectory`),
   not a `Folder`. Users inside the `with` block get a raw string path, inconsistent
   with the rest of the API.

8. **`Folder.walk()`** double-constructs objects: the generator expression builds
   `Folder(root, x)`, then the loop body wraps the result again with
   `fo = Folder(root, fo)`. The second wrap is redundant at best, buggy at worst.

---

## Dead code & unused imports

| File | Dead item |
|------|-----------|
| `folder.py` | `import glob` — unused (`pathlib.glob` is used) |
| `file.py` | `PixieInPipeline` — imported, never used |
| `file.py` | `FILE__JSON_EXTENSION`, `FILE__YAML_EXTENSION` — imported, never used |
| `path.py` | `FOLDER_SEPARATOR` constant — defined, never referenced |
| `path.py` | `PATH_CHARACTER_LIMIT` constant — defined, never enforced |
| `path.py` | `if __name__ == "__main__"` block at bottom |

---

## Design issues

### `File` ignores `Compressor` for read/write

`File._write_compressed()` / `_read_compressed()` use `gzip.open()` directly.
The `Compressor` class supports bz2 and xz, but `File` hardcodes gzip.
`FILE__COMPRESSOR_MEMORY_LIMIT` and `FILE__CRYPT_MEMORY_LIMIT` are defined
in settings but never used — the streaming vs in-memory decision is never made.

### `Serializer` dual JSON dependency

`json_dumps` uses `simplejson` for human-readable output and stdlib `json` for
compact. `json_loads` uses `simplejson`. Either library can do both; the split
is unnecessary.

### `File.compress()` / `decompress()` extension handling

`compress()` always appends `.gz` regardless of `COMPRESSOR__DEFAULT_COMPRESSION`.
`decompress()` replaces `.gz` using the default compression setting string — if a
file uses `.bz2` or `.xz`, it won't match.

### `File.write()` / `read()` accept `**kwargs`

Silently ignored kwargs mask typos in keyword arguments. Remove or explicitly
declare the accepted parameters.

---

## Minor issues

- `File.decrypt()` docstring says `:type crypt_key: bool` — should be `bytes`.
- `Folder.empty()` docstring mentions a `name` parameter that doesn't exist.
- `Path.created()` docstring says "Windows only" but works on all platforms
  (just has different semantics — ctime vs birth time).
- `Path.size()` on directories returns directory entry size, not total contents.
  No warning; `Folder.disk_usage()` exists but isn't referenced.

---

## Summary of priorities

| Priority | Item |
|----------|------|
| P0 | Fix or delete `Archive` — every method crashes |
| P0 | Fix `Folder.list()` exception tuple |
| P0 | Fix `File.read_lines()` empty-line truncation |
| P1 | Fix compress/encrypt ordering in `File` |
| P1 | Wire `Compressor` into `File` read/write (support bz2/xz) |
| P1 | Fix `Folder.count()` to respect `include_hidden` |
| P1 | Fix `Folder.temp_context()` to yield `Folder` |
| P2 | Remove dead imports and constants |
| P2 | Consolidate `Serializer` on one JSON library |
| P2 | Fix extension handling in compress/decompress |

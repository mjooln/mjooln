# Future improvements

## Serializer.dumps/loads — extensible parser pattern

`Serializer.dumps(data, flat=True)` and `Serializer.loads(s, flat=True)` establish a clean entry point for future format and transformation support. The `flat` parameter is a first example of this pattern: opt-in transformation baked into the standard call.

Future extension points:
- **Custom JSON encoders/decoders** — pass a `cls=` or `object_hook=` for date handling, numpy types, etc.
- **YAML** — re-add as `Serializer.dumps(data, format="yaml")` or a separate `Serializer.yaml_dumps()` once the dependency decision is made.
- **TOML** — same pattern; Python 3.11+ has `tomllib` in stdlib (read-only); `tomli-w` for writes.
- **MessagePack / CBOR** — binary formats for performance-critical paths; same `dumps`/`loads` interface.

The key benefit: callers never need to know which format is in use — they call `dumps`/`loads` and pass format options. Swapping or adding formats is a single-place change in `Serializer`.


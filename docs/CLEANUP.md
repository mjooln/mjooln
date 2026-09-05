# Settings cleanup

Issues found in `core/settings.py` and the settings-driven parts of the
codebase, discovered while reviewing `~/.mjooln/config.toml`. The common
theme: **values that define the persistence format are exposed as user
configuration**, and several settings are dead weight.

## 1. Grammar separators are settings (the core problem)

`word_separator`, `strand_separator` and `way_separator` are resolved from
env vars / `config.toml` and baked into `Atom.REGEX`, `AtomFile` parsing and
`Serializer.SEP` at import time.

Separators are not preferences — they are part of the persistence format:

- **Data written under one config is unreadable under another.** Atom
  strings live in filenames (`AtomFile`), the `AtomFolder` registry and
  serialized content. Change `way_separator` and existing files silently
  stop matching `Atom.REGEX`: `atom_files()` returns nothing,
  `AtomFolder.get()` finds nothing — no error is raised.
- **No interoperability.** Two machines (or two processes, one with
  `MJOOLN__primitives__way_separator` set) produce mutually
  incomprehensible data. The separator is not recorded in the data itself,
  so there is no way to detect or migrate.
- **Cannot be changed at runtime anyway.** The regexes are compiled at
  import, so as a "setting" it only offers the dangerous half of
  configurability.
- **No escaping.** A separator containing regex metacharacters corrupts the
  compiled grammar.

The legitimate use case — custom grammars — is already served by the
documented extension point: subclass `Atom` and override
`WAY_REGEX`/`TIME_REGEX`/`SPACE_REGEX`.

**Fix:** hardcode `_` / `__` / `___` as class constants and remove the
three separator settings.

## 2. Same problem, smaller scale: format-defining extensions

- `encryption.cipher` (`"mjc"`): used by `AtomFile` grammar,
  `File.is_encrypted`, `File.encrypt()`/`decrypt()` and
  `Compressor.tool_for_path()`. Changing it makes existing `.mjc` files
  undetectable and breaks the strict `<atom>.<ext>.<compression>.<mjc>`
  ordering contract. The `.mjc` extension is part of the envelope format
  (magic `MJCE`), not a preference. **Fix:** hardcode.
- `filesystem.json_extension` / `yaml_extension`: same class of problem —
  and they are currently *unused* (defined in settings, never referenced by
  `File`/`Serializer`). **Fix:** delete.

`filesystem.default_compression` is acceptable as a setting: it only
affects what *new* writes default to; reading always routes through
`Compressor.tool_for_path()` based on the actual suffix.

## 3. Dead settings

Defined but never used anywhere outside `settings.py`:

| Setting | Note |
|---|---|
| `primitives.strict_operators` | exported as `PRIMITIVES__STRICT_OPERATORS`, never read |
| `primitives.minimum_word_length` | exported, never read |
| `primitives.minimum_strand_length` | in `_DEFAULT`, never even resolved to a constant |
| `filesystem.json_extension` | exported, never read (see §2) |
| `filesystem.yaml_extension` | exported, never read (see §2) |
| `filesystem.compressor_memory_limit` | exported, never read |
| `encryption.memory_limit` | exported, never read |

**Fix:** delete all of them. If memory limits are wanted later, add them
back when the code that enforces them exists.

## 4. Stale config keys are silently ignored

The live `~/.mjooln/config.toml` demonstrates the failure mode:

- `class_separator = "___"` — key was renamed to `way_separator`; the stale
  entry is silently ignored, so the user *believes* they configured the
  separator but the default is in effect.
- `[encryption] salt` / `default = "aes"` — belong to the removed `Crypt`
  (pre-0.14.0); silently ignored.

**Fix:** after trimming settings to the small legitimate set, warn (or
raise) on unknown groups/keys when loading `config.toml`, so renames and
removals surface immediately instead of drifting.

## 5. Fragile resolution mechanics in `_get_value`

- Everything is round-tripped through `str()` and re-parsed at each call
  site (`int(...)`, membership test against `[True, "True", "true", "1",
  1]` for bools). TOML already gives typed values; stringifying them throws
  the types away.
- All settings are resolved once at import time, so env-var changes after
  import silently do nothing — worth documenting, or resolving lazily.

**Fix:** mostly disappears once the settings surface shrinks (§1–§3); for
what remains, preserve TOML types instead of string round-tripping.

## 6. Import-time side effects

Importing `mjooln` (via `core.settings`) **creates `~/.mjooln`** if it does
not exist. Merely importing a library should not write to the filesystem;
it also runs on read-only filesystems/CI where it may fail. **Fix:** create
`HOME` lazily, at first actual use (registry access, config write).

## Proposed end state

`config.toml` / env vars support exactly:

```toml
# MJOOLN__HOME env var overrides the home folder itself
[filesystem]
default_compression = "gz"   # gz | bz2 | xz
```

Everything else becomes hardcoded constants (separators, `mjc`, `json`,
`yaml`) or is deleted (dead settings). Unknown keys in `config.toml`
produce a warning.

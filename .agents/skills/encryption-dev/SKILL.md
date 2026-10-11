---
name: encryption-dev
description: Non-obvious constraints for changing or testing the encryption module (Cipher, MasterKey, KeyFile, hardware). Use when editing or reviewing anything under src/mjooln/encryption/, tests/encryption/, or File/Folder encrypt and decrypt paths.
---

# Encryption development notes

Facts that are not obvious from the code or `src/mjooln/encryption/README.md`. Check them against the code before relying on them; fix this file if they have drifted.

## Design

- All modes (raw key, password, master key) use envelope encryption: a fresh random DEK per call, wrapped by the key encryption key. The full envelope header is authenticated as GCM associated data.
- The envelope layout is defined by the `struct` formats and constants at the top of `cipher.py`. Changing any of it is a format change: bump `VERSION` and keep reading old versions.
- `encryption/` must not import `filesystem/`. The dependency goes the other way.

## Untrusted input

- scrypt parameters read from envelopes and key files are untrusted. `cipher._check_scrypt_params` bounds `log2_n`, `r`, `p`, memory and total work, and `_derive_scrypt` calls it. Any new path that reads KDF parameters must go through it.
- Every malformed envelope or key file must raise `CipherError`, never a raw `struct`, `KeyError`, `tomllib` or `ValueError` exception. `KeyFile.unlock()` falls back to the next slot when one slot is malformed.

## KeyFile

- TOML, mode `0o600`, `format_version` 2. Version 1 (a single flat slot) is still read, as one "legacy" slot.
- Slots are a table keyed by label (`slots.<label>`), not an array of tables, because the built-in `Toml` writer does not support arrays of tables.
- Writes are atomic: `mkstemp` (`0o600`) in the same directory, fsync the file and the directory, then `os.replace`.
- Mutating a key file requires unlocking it with an existing protector first. Removing the last slot is refused.
- Hardware slots must carry a `hardware.uv` field. There is deliberately no fallback for slots without it (breaking change in v0.17.0).

## Hardware (FIDO2)

- `hardware.py` targets the fido2>=2.0 API (`Fido2Client` with `DefaultClientDataCollector`, `HmacSecretExtension`, results via `client_extension_results`). Assertions are verified server-side and device errors are wrapped as `CipherError`.
- mypy rejects plain dicts and strings for `Fido2Server` arguments; use the typed entities (`PublicKeyCredentialRpEntity`, `AttestationConveyancePreference`).
- `tests/encryption/test_hardware.py` stubs the client and server. The real-device roundtrip in `tests/encryption/test_keyfile.py` is skipped unless a FIDO2 device with `hmac-secret` is connected, and it needs a physical touch. A CTAP `OPERATION_DENIED` when nobody touches the key is expected, not a regression.

## Tests

- Tests lower the scrypt cost by monkeypatching `cipher_module._SCRYPT_LOG2_N`. `keyfile.py` must therefore read the parameters as `_cipher._SCRYPT_*` module attributes, not `from`-import them, or the patch does not take effect.
- Use `make test` (or `uv run pytest tests/encryption`) for verification.

## Review

A periodic security review is tracked in the `revisit` skill. Do not turn this file into a review checklist; that review should stay unanchored.

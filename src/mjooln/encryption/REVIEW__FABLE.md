# Encryption hardening — Fable's take

Response to `REVIEW__GPT.md`, grounded in the shipped
`cipher.py`/`keyfile.py`/`hardware.py` (mjooln 0.12.0).

## Overall assessment

The review is technically sound but written for a general-purpose,
enterprise-grade crypto product. mjooln is a small file-handling toolbox
whose encryption layer serves one concrete user story: encrypted backups
unlockable by YubiKey(s) or a password. The right move is to adopt the
items that are cheap and directly serve that story (recovery, rotation,
hostile-input hardening) and explicitly *not* build the rest
(HSM/TPM/KMS backends, cross-language ecosystem, streaming) until a real
use case demands it. Several recommendations are already implemented and
should just be checked off.

## Already done (no action)

- **#8 Format agility**: envelope has magic + version + algorithm/KDF
  ids; unknown values fail closed. No negotiation exists — good.
- **#13 AAD context binding**: the full header (ids, salt, key id,
  wrapped DEK) is authenticated as GCM AAD. Filenames are deliberately
  not authenticated — agreed, keep it that way.
- **#17 Legacy policy**: `.aes` decrypt-only with `DeprecationWarning`;
  new encryption always writes `.mjc`. Migration "tooling" is
  `fi.decrypt(k).encrypt(k2)` — sufficient for a library; no framework.
- **#16 Layering**: `Cipher` / key management / (future) backup layer
  are already separate modules with one-way imports.

## Agreed — implement, in this order

### 1. Multi-protector key slots in `KeyFile` (review #1, #14-lite) — done

The single genuinely important gap. The DEK-wrapping architecture makes
this cheap: N slots, each wrapping the *same* master key with a
different KEK (password-derived or FIDO2-derived).

- Bumped the key-file TOML to `format_version = 2`: a `slots` table
  keyed by label (not a literal `[[slots]]` array of tables — the
  built-in `Toml` writer doesn't support those), each slot holding
  protector type, per-slot salt/credential-id, and the wrapped master
  key. v1 files are still read transparently (synthesized as one
  implicit `"legacy"` slot).
- Password/hardware dispatch stays inline in `KeyFile` (`_password_kek`/
  `_hardware_kek`) rather than a separate `_Protector` class — same
  effect, less indirection for two variants. PKCS#11/TPM/KMS are out of
  scope; the format only records a protector-type id, so adding one
  later is a new id, not a format change.
- API: `keyfile.add_protector(...)`, `remove_protector(...)`,
  `list_protectors()`; refuses to remove the last slot. Mutations
  require unlocking with an existing protector first.
- Also folds in atomic writes (item #3 below): `create()`,
  `add_protector()`, and `remove_protector()` all write via a temp file
  + `os.replace()`.
- This directly enables the target setup: two YubiKeys + one recovery
  password.


### 2. Rotation on top of slots (review #2)

Falls out of #1 almost for free, since payload `.mjc` files never
change:

- `keyfile.change_password(old, new)` = add new slot, remove old.
- `replace_hardware_key(...)` likewise.
- Rotating the *master key itself* is out of scope for this round (it
  requires re-wrapping every payload DEK, i.e. rewriting file headers —
  defer until there is a manifest/backup layer that can drive it).

### 3. Atomic key-file writes (review #11) — done

Folded into the #1 rewrite: `create()`, `add_protector()`, and
`remove_protector()` write to a temp file in the same directory, then
`os.replace()` over the original, keeping 0o600. Never modify the only
copy of a key file in place. (Payload `.mjc`
writes can stay as-is for now — per-file loss on interruption is the
documented, restartable behavior.)

### 4. KDF resource policy (review #4)

Real vulnerability class, tiny fix: scrypt parameters read from an
envelope are attacker-controlled *before* authentication. Add hard caps
(e.g. `n <= 2**22`, `r <= 32`, `p <= 4`) checked at parse time, raising
`CipherError` on violation. Module-level constants, not a configurable
`KdfPolicy` object — mjooln doesn't need per-deployment policy plumbing.

### 5. Parser hardening tests (review #12, #7-lite)

Parsing already validates magic, version, ids, and lengths. Add:

- bounds checks on every declared length before slicing/allocating;
- a test battery of malformed envelopes: truncated at every field
  boundary, oversized lengths, integer extremes, random bytes;
- a handful of **decrypt-only test vectors** committed as fixtures
  (known key + captured envelope → expected plaintext) to pin the
  format across refactors. Encryption is intentionally non-deterministic
  (random DEK/nonce), so vectors test the decrypt path only.

Full fuzzing infrastructure (atheris etc.): out of scope; the malformed
battery covers the realistic risk for this codebase.

### 6. Format specification document (review #6)

Write the envelope byte layout down in `encryption/FORMAT.md` (or a
section of the README): magic, version, ids, field sizes/order, AAD
construction, error behavior. One page. The goal is that the format
survives a rewrite of the Python code — not a cross-language ecosystem.
A reference implementation in Rust/Go: out of scope.

### 7. Secret-hygiene pass (review #10, trimmed)

Python cannot zeroize memory — make no such claims. The cheap, real
subset: no `__repr__`/logging that includes key material, no secrets in
exception messages, keys held as `bytes` in slotted objects. Verify with
a small test; done.

## Out of scope for this module

- **Streaming/chunked AEAD (#5)**: the whole-buffer model with the
  existing per-file memory limit is fine for the manuscript/repo-backup
  use case. The versioned envelope leaves room for a future chunked
  format version; build it when a real large-file need appears.
- **PKCS#11 / TPM / HSM / cloud KMS protectors (#14)**: no user story.
  The slot format reserves protector-type ids, which is all the
  future-proofing needed.
- **Transactional migration framework (#9)**: `rewrap` at key-file
  level is covered by rotation; payload re-encryption stays a
  decrypt+encrypt one-liner.
- **Cross-language implementations and published vector suites (#7 in
  full)**: decrypt fixtures in the test suite suffice.
- **Independent security review (#18)**: agreed in principle, but it is
  an organizational step, not a code change. Until then, do not describe
  the format as "enterprise-grade" in docs — describe it as "modern
  primitives, unreviewed composition".

## Suggested sequence

| Step | Item | Size |
|---|---|---|
| 1 | Key slots + protector dispatch + keyfile v2 | large |
| 2 | Rotation APIs on slots | small (after 1) |
| 3 | Atomic key-file writes | small (with 1) |
| 4 | KDF caps at parse time | tiny |
| 5 | Malformed-envelope tests + decrypt vectors | medium |
| 6 | FORMAT.md | small |
| 7 | Secret-hygiene pass | tiny |

Steps 4–7 are independent of 1–3 and can be done first if a quick
hardening win is wanted before the key-slot work; 4 in particular
should not wait.

One prerequisite worth restating from `docs/GIT_STORE.md`: the FIDO2
path was manually verified against a physical YubiKey 5C on 2026-08-14
(enroll, derive, unlock roundtrip, derivation stability — all passed).
The multi-slot design can proceed on that basis.

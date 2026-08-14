# mjooln Encryption Hardening Recommendations

## Scope

These recommendations build on the `Cipher` / `MasterKey` / `KeyFile`
architecture in mjooln 0.12.0. The current design already has a solid
foundation: AES-256-GCM authenticated encryption, per-payload random
DEKs, envelope encryption, scrypt password derivation, versioned
envelopes, and FIDO2 `hmac-secret` hardware-key support.

The priorities below focus on recovery, key lifecycle, resilience
against hostile inputs, scalability, interoperability, and long-term
format evolution.

## 1. Add Multiple Key Protectors / Key Slots

**Priority: Highest**

Allow a single `MasterKey` to be independently protected by multiple
credentials.

Example:

``` text
MasterKey
├── YubiKey A slot
├── YubiKey B slot
└── Recovery password slot
```

Each slot should contain enough metadata to identify its protector type
and the information needed to unwrap the same MasterKey.

Suggested abstractions:

``` python
KeyProtector
├── PasswordProtector
├── Fido2Protector
├── Pkcs11Protector
└── future protectors
```

Desired API:

``` python
keyfile.add_protector(...)
keyfile.remove_protector(...)
keyfile.list_protectors()
```

### Requirements

-   Each protector independently unlocks the same MasterKey.
-   Adding/removing a protector must not require re-encrypting payloads.
-   Removing one protector must not invalidate other protectors.
-   Key-slot metadata must be authenticated.
-   Protector identifiers should not expose unnecessary secrets.
-   At least one valid protector should normally remain when modifying a
    key file.

This provides practical recovery and enables two YubiKeys plus an
offline recovery credential.

------------------------------------------------------------------------

## 2. Add Password and Hardware-Key Rotation

**Priority: Highest**

The envelope architecture already makes rotation inexpensive because
payload DEKs do not need to change.

Password rotation should conceptually perform:

``` text
old password
    ↓
old KEK
    ↓
unwrap MasterKey
    ↓
new KEK
    ↓
new password slot
```

Desired operations:

``` python
keyfile.change_password(...)
keyfile.add_hardware_key(...)
keyfile.remove_hardware_key(...)
keyfile.replace_hardware_key(...)
```

Payload `.mjc` files should remain untouched.

Rotation should use an atomic update strategy so interruption cannot
destroy the only usable key file.

------------------------------------------------------------------------

## 3. Separate Immutable Encryption Metadata from Mutable Key Metadata

Design the format so credential changes do not require rewriting
ciphertext.

Conceptually:

``` text
Encrypted object
├── immutable format/encryption metadata
├── mutable or replaceable key-management metadata
└── ciphertext
```

If key slots are embedded in individual encrypted objects, reserve a
clearly versioned key-management region or use an indirection mechanism.

For large encrypted objects, changing a password or hardware key should
ideally rewrite only a small key structure rather than gigabytes of
ciphertext.

------------------------------------------------------------------------

## 4. Harden KDF Resource Limits

**Priority: High for untrusted input**

KDF parameters stored in encrypted input must be treated as untrusted
until authentication succeeds.

An attacker can otherwise construct an envelope requesting excessive
scrypt resources and cause CPU or memory exhaustion before
authentication fails.

Separate:

``` text
format-supported limits
```

from:

``` text
local application resource policy
```

For example:

``` python
KdfPolicy(
    max_memory=256 * MiB,
    max_time=5.0,
    max_parallelism=...
)
```

The decryptor should reject parameters exceeding policy before invoking
scrypt.

Also consider:

-   configurable limits for server vs desktop use;
-   conservative defaults;
-   explicit errors for resource-policy violations;
-   fuzz tests around parameter parsing and integer boundaries.

------------------------------------------------------------------------

## 5. Add Streaming / Chunked Authenticated Encryption

**Priority: Medium for manuscripts; High for general-purpose use**

The current whole-buffer model is suitable for small files but should
not be the long-term file-encryption architecture.

Large files should be encrypted as independently authenticated chunks:

``` text
File
├── chunk 0 → AEAD
├── chunk 1 → AEAD
├── chunk 2 → AEAD
└── ...
```

Each chunk should authenticate at least:

-   file/object identifier;
-   format version;
-   chunk index;
-   total-length/final-chunk semantics where applicable;
-   immutable encryption metadata.

The design must detect:

-   reordered chunks;
-   missing chunks;
-   duplicated chunks;
-   chunks copied from another encrypted object;
-   truncation.

Avoid simply applying AES-GCM independently to chunks without defining
these relationships.

------------------------------------------------------------------------

## 6. Formalize the Encrypted Container Specification

**Priority: High for interoperability**

Document the format independently of the Python implementation.

Specify:

-   magic bytes;
-   byte order;
-   format version;
-   field sizes;
-   algorithm identifiers;
-   key modes;
-   KDF identifiers and parameters;
-   nonce sizes;
-   wrapped-DEK representation;
-   ciphertext/tag representation;
-   authenticated-data construction;
-   extension rules;
-   maximum lengths;
-   error behavior.

The specification should make it possible to implement a compatible
reader in Rust, Go, Java, etc. without reading the Python source.

Avoid tying format semantics to Python-specific serialization.

------------------------------------------------------------------------

## 7. Publish Cryptographic Test Vectors

Create stable vectors containing:

``` text
known key
known nonce
known plaintext
known metadata
→ expected envelope/ciphertext
```

Include vectors for:

-   password-protected data;
-   MasterKey-protected data;
-   DEK wrapping;
-   empty payloads;
-   binary payloads;
-   boundary-size payloads;
-   malformed/tampered envelopes;
-   legacy versions.

Test vectors are essential if the format is intended to become usable
outside mjooln.

Never use deterministic nonces in production merely to reproduce test
vectors; fixed values belong only in dedicated test fixtures.

------------------------------------------------------------------------

## 8. Define Algorithm and Format Agility Carefully

Version the format from the beginning.

Example:

``` text
MJCE v1
    AES-256-GCM
    scrypt

future MJCE v2
    potentially different algorithms
```

Do not create unrestricted algorithm negotiation. The decryptor should
map a known format/version combination to a tightly defined suite of
permitted algorithms.

Unknown algorithms or versions should fail closed.

Old versions may remain readable while new encryption always uses the
current preferred version.

------------------------------------------------------------------------

## 9. Define a Cryptographic Migration Strategy

Provide explicit operations for:

``` python
inspect(...)
migrate(...)
rewrap(...)
reencrypt(...)
```

Distinguish between:

**Rewrap**

Changes protection of a MasterKey or DEK without changing encrypted
payload data.

**Re-encrypt**

Decrypts payload data and encrypts it under a new cipher/format.

This distinction becomes important when retiring algorithms or migrating
old files.

Migration should be transactional and recoverable after interruption.

------------------------------------------------------------------------

## 10. Strengthen Key Lifecycle Handling

Clearly document the lifetime of:

-   password-derived KEKs;
-   MasterKeys;
-   DEKs;
-   hardware-derived secrets.

Keep plaintext key material alive only as long as necessary.

Python cannot guarantee complete memory zeroization because immutable
objects and interpreter/runtime copies may remain in memory. Do not
claim stronger zeroization guarantees than the runtime can provide.

Where feasible:

-   avoid unnecessary copies;
-   scope key objects tightly;
-   avoid logging/repr of secrets;
-   redact secret-bearing exceptions;
-   prevent accidental serialization;
-   use dedicated secret/key types rather than generic strings.

------------------------------------------------------------------------

## 11. Add Atomic and Crash-Safe File Operations

Encryption and key-file modification should use safe replacement:

``` text
write temporary file
→ fsync where appropriate
→ verify
→ atomic rename/replace
```

Never overwrite the only valid key file in place during password/key
rotation.

For backup-oriented applications, consider retaining the previous key
metadata until the new version has been successfully written and
validated.

------------------------------------------------------------------------

## 12. Harden Parsing

Treat every encrypted file as potentially hostile.

Validate before allocating or processing:

-   magic;
-   version;
-   field lengths;
-   integer ranges;
-   KDF parameters;
-   nonce lengths;
-   wrapped-key lengths;
-   ciphertext lengths;
-   algorithm identifiers.

Use bounded allocations.

Add fuzz testing for the envelope parser. Good targets include malformed
lengths, truncated structures, unexpected versions, integer extremes,
and random input.

------------------------------------------------------------------------

## 13. Bind Context with Associated Data

Use AEAD associated data to prevent valid encrypted material from being
silently transplanted into a different semantic context.

Potential authenticated context:

``` text
format identifier
format version
object ID
key ID
chunk index
immutable algorithm metadata
```

Be careful with filenames and paths: authenticating them directly can
make legitimate rename/move operations impossible without re-encryption.
Prefer stable object identifiers when location independence is
desirable.

------------------------------------------------------------------------

## 14. Consider a Generic Hardware-Key Interface

Do not make the core encryption format dependent on YubiKey-specific
behavior.

Model hardware protection behind an abstraction such as:

``` python
KeyProtector
```

Potential implementations:

``` text
FIDO2 hmac-secret
PKCS#11 / PIV
TPM
HSM
macOS-backed key storage
cloud KMS
password / recovery secret
```

The encrypted-data format should not need to change when new protector
implementations are added.

------------------------------------------------------------------------

## 15. Design Recovery as a First-Class Feature

Recovery should not be an afterthought.

A robust configuration might be:

``` text
MasterKey
├── primary YubiKey
├── backup YubiKey
└── offline recovery passphrase
```

Provide commands/API methods to verify recovery credentials without
modifying data.

For example:

``` python
keyfile.verify_protector(...)
keyfile.test_recovery(...)
```

Documentation should explicitly recommend testing recovery before
relying on encrypted backups.

------------------------------------------------------------------------

## 16. Separate Encryption from Backup Semantics

Keep the cryptographic layer general.

Suggested layering:

``` text
Cipher
    ↓
EncryptedObject

Key management
    ↓
MasterKey / KeyProtector / KeyFile

Backup layer
    ↓
snapshots / manifests / deduplication / paths / retention
```

This allows mjooln's cryptography to be reused by applications other
than backup software.

------------------------------------------------------------------------

## 17. Maintain Legacy Decryption Without Encouraging Legacy Encryption

The old `Crypt`/Fernet functionality can remain for compatibility, but
new encryption should use the modern `Cipher` path.

Recommended policy:

``` text
legacy format:
    decrypt = supported
    encrypt = deprecated or disabled eventually

current format:
    encrypt + decrypt = supported
```

Provide explicit migration tooling from legacy encrypted data to the
current format.

------------------------------------------------------------------------

## 18. Independent Security Review

Before describing the format as suitable for high-assurance or
enterprise use, obtain an independent review covering:

-   cryptographic construction;
-   key hierarchy;
-   FIDO2 integration;
-   password/KDF handling;
-   parser safety;
-   recovery;
-   downgrade attacks;
-   metadata authentication;
-   nonce generation;
-   failure modes.

The fact that the implementation uses established primitives is
important, but it does not substitute for reviewing how those primitives
are composed.

------------------------------------------------------------------------

# Suggested Implementation Order

### Phase 1 --- Recovery and key lifecycle

1.  Multi-protector/key-slot model.
2.  Backup YubiKey support.
3.  Recovery-password protector.
4.  Add/remove/rotate protector APIs.
5.  Atomic key-file updates.

### Phase 2 --- Format hardening

6.  Formal container specification.
7.  KDF resource policy.
8.  Parser hardening and fuzzing.
9.  Published cryptographic test vectors.
10. Explicit migration/version policy.

### Phase 3 --- General-purpose scalability

11. Streaming/chunked authenticated encryption.
12. Generic `KeyProtector` interface.
13. PKCS#11/HSM/TPM/KMS integrations.
14. Large-file and interruption recovery.
15. Cross-language reference implementation/tests.

### Phase 4 --- Assurance

16. Security documentation and threat model.
17. Independent cryptographic/security review.
18. Stable-format commitment once the format has been reviewed.

# Target Architecture

``` text
Credentials
├── Password + memory-hard KDF
├── FIDO2 / YubiKey
├── PKCS#11 / HSM
└── Recovery credential
          │
          ▼
     Key Protectors
          │
          ▼
       MasterKey
          │
          │ wraps
          ▼
     per-object DEKs
          │
          │ AEAD
          ▼
   Encrypted Objects
          │
          ▼
Backup / storage / applications
```

The central design principle is to keep **credentials, key protection,
data-encryption keys, encrypted-object format, and application storage
semantics separate**. That provides the flexibility to rotate
credentials, add hardware-key mechanisms, replace cryptographic
algorithms, and reuse the encryption layer in other applications without
rearchitecting the entire system.

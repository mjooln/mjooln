# GIT_STORE: Encrypted Git Repository Backup

Plan for a `GitStore` feature: encrypted backup of a local git repository,
built on the existing `Cipher`/`MasterKey`/`KeyFile` encryption and the
`File`/`Folder`/`Atom` primitives.

## Building blocks (already in the module)

- **`Cipher`**: AES-256-GCM envelope encryption (`.mjc` files); key modes:
  raw/base64 32-byte key, password (scrypt, random salt in envelope), or
  `MasterKey` (key id embedded in every envelope)
- **`KeyFile`** (`.mjk`): master key stored encrypted, unlocked by password
  or FIDO2 hardware key (YubiKey 5)
- **`File.encrypt()/decrypt()`** and **`Folder.encrypt()/decrypt()`**:
  recursive, idempotent, hidden entries (`.git`, `.store`) skipped
- **`Atom`**: `<time>___<way>___<space>` identifier, used for backup naming

## Functionality

### 1. File enumeration

Use `git ls-files -z` to enumerate files for backup — exact `.gitignore`
semantics (negations, nested ignore files, precedence) with zero new
dependencies. The `.git` folder is excluded implicitly. Only fall back to a
`pathspec` optional extra if non-repo folders must ever be supported.

### 2. Backup naming with Atoms

Each backed-up file is stored as an encrypted file named by an Atom:

- **time**: commit timestamp (UTC)
- **way**: original filename (path)
- **space**: commit identifier
  - First backup: standard UUID space
  - Subsequent backups: `GITCOMMIT_<SHORT_HASH>` (uppercased hash fits
    the space regex as-is)

Example: `20260814T143022Z___setup.py___GITCOMMIT_A1B2C3D.mjc`

### 3. Backup workflow

1. Unlock key (raw key, password, or `KeyFile.unlock()` → `MasterKey`)
2. Enumerate tracked files via `git ls-files -z`
3. Read commit hash + timestamp from `git log -1`
4. Encrypt each file to an Atom-named `.mjc` file in the backup target
5. Skip files already backed up for the current commit (idempotent,
   restartable — same property as `Folder.encrypt()`)

### 4. Restore workflow

1. List backup Atoms; for each **way**, select the newest **time**
2. Decrypt selected files, writing to original relative paths
3. Optional: restore by specific commit (`space == GITCOMMIT_<hash>`)

## Open items

- **⚠️ YubiKey manual test**: hardware-key unlock (`enroll()`/`derive()`
  via FIDO2 `hmac-secret`) is implemented and unit-tested, but has **not
  yet been manually tested against a physical YubiKey 5C**. Must be
  verified (touch/PIN prompts, derivation stability, re-enrollment) before
  relying on hardware-protected key files for backups.
- Decide backup target layout (flat folder vs. mirrored tree)
- Decide whether metadata (branch, full hash) needs a manifest file or if
  the Atom encoding is sufficient
- Compression before encryption (`.gz.mjc`) as an option for large repos
- The current folder encrypt/decrypt uses walk, ignoring hidden files. Consider using the same flags in encrypt/decrypt, so the user can choose what to select. Default would be to exclude hidden folders, and maybe files

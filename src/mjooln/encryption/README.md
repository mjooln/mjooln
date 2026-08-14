# `mjooln.encryption`

AES file encryption, kept as an optional extra so the rest of `mjooln`
stays dependency-free by default:

```bash
pip install mjooln[encryption]
```

## `Cipher` (recommended)

Versioned AES-256-GCM envelope encryption. Every call encrypts with a
fresh random data encryption key (DEK), wrapped by your key and stored
in a self-describing envelope header (magic, format version, algorithm
and KDF ids, salt, nonces). The header is authenticated as associated
data, so tampering is detected, and the format can evolve without
breaking old data.

```python
from mjooln import Cipher

key = Cipher.generate_key()
encrypted = Cipher.encrypt(b"hello", key)
Cipher.decrypt(encrypted, key)
# b'hello'
```

Password mode derives the key with scrypt and a random per-encryption
salt (stored in the envelope -- no salt management needed):

```python
encrypted = Cipher.encrypt_with_password(b"hello", "correct horse")
Cipher.decrypt_with_password(encrypted, "correct horse")
# b'hello'
```

## `KeyFile` and `MasterKey`

Enterprise-style key management: a master key stored encrypted in a
TOML key file, unlocked once and used many times. Each payload still
gets its own DEK, wrapped by the master key, and the master key's id
is embedded in every envelope so a key mismatch is reported clearly.

```python
from mjooln import KeyFile

kf = KeyFile.create("~/.mjooln/master.mjk", password="hunter2")
master = kf.unlock(password="hunter2")
encrypted = master.encrypt(b"hello")
master.decrypt(encrypted)
# b'hello'
```

### Hardware key (YubiKey 5 / FIDO2)

A key file can be protected by a FIDO2 security key instead of a
password, using the `hmac-secret` extension:

```bash
pip install mjooln[hardware-key]
```

```python
kf = KeyFile.create("~/.mjooln/master.mjk", hardware=True)  # touch key
master = kf.unlock()                                        # touch key
```

Enrollment and unlock prompt for touch (and PIN, if the device has
one). Any FIDO2 authenticator with `hmac-secret` works, e.g. the
YubiKey 5 series.

## `Crypt` (legacy)

The original API, kept for backwards compatibility. Wraps
[Fernet](https://cryptography.io/en/latest/fernet/) (AES-128-CBC
with HMAC-SHA256 authentication and PKCS7 padding):

```python
from mjooln import Crypt

key = Crypt.generate_key()
key = Crypt.key_from_password(salt=Crypt.salt(), password="correct horse")
```

If the `cryptography` package isn't installed, `Crypt` and `Cipher`
methods raise `CryptError`/`CipherError` with an install hint rather
than failing with an opaque `ImportError`.

## Encrypting files

`File.encrypt()` / `File.decrypt()` use `Cipher` under the hood, and
accept a key (raw/base64 bytes), an unlocked `MasterKey`, or -- for
`read()`/`write()` -- a password:

```python
from mjooln import Folder

fi = Folder("~/projects/my_data").file("secret.txt")
fi.write("top secret")

fi = fi.encrypt(key)          # -> secret.txt.mjc (new File instance)
fi.read(key=key)              # 'top secret'
fi = fi.decrypt(key)          # -> secret.txt
```

A whole folder tree can be encrypted and decrypted in place; hidden
files and folders (e.g. `.git`, `.store`) and already-encrypted files
are skipped:

```python
fo = Folder("~/projects/my_data")
fo.encrypt(key)               # every file -> *.mjc
fo.decrypt(key)               # back to plaintext
```

Legacy `.aes` files (Crypt/Fernet) can still be read and decrypted;
doing so emits a `DeprecationWarning`. The `crypt_key` argument is a
deprecated alias for `key`.

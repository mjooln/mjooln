# `mjooln.encryption`

AES file encryption, kept as an optional extra so the rest of `mjooln`
stays dependency-free by default:

```bash
pip install mjooln[encryption]
```

## `Crypt`

Wraps [Fernet](https://cryptography.io/en/latest/fernet/) (AES-128-CBC
with HMAC-SHA256 authentication and PKCS7 padding):

```python
from mjooln import Crypt

key = Crypt.generate_key()
key = Crypt.key_from_password(salt=Crypt.salt(), password="correct horse")
```

If the `cryptography` package isn't installed, `Crypt` methods raise
`CryptError` with an install hint rather than failing with an opaque
`ImportError`.

## Encrypting files

`File.encrypt()` / `File.decrypt()` use `Crypt` under the hood:

```python
from mjooln import Folder

fi = Folder("~/projects/my_data").file("secret.txt")
fi.write("top secret")

fi = fi.encrypt(key)          # -> secret.txt.aes (new File instance)
fi.read(crypt_key=key)        # 'top secret'
fi = fi.decrypt(key)          # -> secret.txt
```

A password can be used instead of a raw key -- it's combined with a
built-in class salt via PBKDF2/SHA256. For real security, generate your
own salt with `Crypt.salt()`, store it appropriately, and derive the key
with `Crypt.key_from_password()`.

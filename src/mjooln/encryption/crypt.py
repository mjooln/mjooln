# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Crypt: legacy AES file encryption via Fernet, deprecated in favor of
Cipher. Requires pip install mjooln[encryption]."""

import base64
import os
import warnings

try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.backends import default_backend
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    _CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    _CRYPTOGRAPHY_AVAILABLE = False

from mjooln.core import CryptError


def _require_cryptography():
    """Raise CryptError with an install hint if cryptography isn't available."""
    if not _CRYPTOGRAPHY_AVAILABLE:
        raise CryptError(
            "The 'cryptography' package is required for encryption. "
            "Install it with: pip install mjooln[encryption]"
        )


def _warn_deprecated():
    """Emit the Crypt deprecation warning."""
    warnings.warn(
        "Crypt is deprecated; use Cipher (AES-256-GCM envelopes) instead",
        DeprecationWarning,
        stacklevel=3,
    )


class Crypt:
    """Deprecated: use Cipher instead. Wraps Fernet (AES-128-CBC with
    HMAC-SHA256 authentication and PKCS7 padding) for key generation and
    encryption. Kept for reading data encrypted with earlier versions.
    Requires ``pip install mjooln[encryption]``.

    Example::

        key = Crypt.generate_key()
        encrypted = Crypt.encrypt(b"hello", key)
        Crypt.decrypt(encrypted, key)
            b'hello'
    """

    # TODO: Do QA on cryptographic strength

    @classmethod
    def generate_key(cls) -> bytes:
        """Generate a URL-safe base64-encoded random key (length 44)."""
        _warn_deprecated()
        _require_cryptography()
        return Fernet.generate_key()

    @classmethod
    def salt(cls) -> bytes:
        """Generate a URL-safe base64-encoded random salt (length 24)."""
        _warn_deprecated()

        # Used 18 instead of standard 16 since encode otherwise leaves
        # two trailing equal signs (==) in the resulting string
        return base64.urlsafe_b64encode(os.urandom(18))

    @classmethod
    def key_from_password(cls, salt: bytes, password: str) -> bytes:
        """Derive a URL-safe base64-encoded key (length 44) from a salt
        and password using PBKDF2/SHA256."""
        _warn_deprecated()
        _require_cryptography()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend(),
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))

    @classmethod
    def encrypt(cls, data: bytes, key: bytes) -> bytes:
        """Encrypt *data* with *key*. Raises CryptError if *key* is None."""
        _warn_deprecated()
        _require_cryptography()
        if key is None:
            raise CryptError("Encryption key missing, cannot encrypt")
        fernet = Fernet(key)
        return fernet.encrypt(data)

    @classmethod
    def decrypt(cls, data: bytes, key: bytes) -> bytes:
        """Decrypt *data* with *key*. Raises CryptError if *key* is None,
        or if *data*/*key* are invalid."""
        _warn_deprecated()
        _require_cryptography()
        if key is None:
            raise CryptError("Encryption key missing, cannot encrypt")
        fernet = Fernet(key)
        try:
            return fernet.decrypt(data)
        except InvalidToken as it:
            raise CryptError(
                f"Invalid token. Probably due to "
                f"invalid password/key. Actual message: {it}"
            )

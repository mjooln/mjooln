# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Cipher and MasterKey: versioned AES-256-GCM envelope encryption with
raw-key, password (scrypt) and master-key modes. Requires
pip install mjooln[encryption]."""

import base64
import os
import struct
from typing import Any, NamedTuple

try:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

    _CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    _CRYPTOGRAPHY_AVAILABLE = False

from mjooln.core import CipherError

#: Magic bytes opening every envelope (MJooln Cipher Envelope)
MAGIC = b"MJCE"

#: Current envelope format version
VERSION = 1

# Algorithm ids
ALG_AES256GCM = 1

# Key modes
MODE_KEY = 1
MODE_PASSWORD = 2
MODE_MASTER = 3

# KDF ids
KDF_NONE = 0
KDF_SCRYPT = 1

# Default scrypt parameters (OWASP-level: n=2^17, r=8, p=1)
_SCRYPT_LOG2_N = 17
_SCRYPT_R = 8
_SCRYPT_P = 1

# Hard ceilings for KDF parameters read from untrusted envelopes and
# key files. scrypt memory is 128 * r * N bytes; work ~ N * r * p.
_SCRYPT_MIN_LOG2_N = 10
_SCRYPT_MAX_LOG2_N = 20
_SCRYPT_MAX_R = 32
_SCRYPT_MAX_P = 16
_SCRYPT_MAX_MEMORY = 1 << 30  # 1 GiB
_SCRYPT_MAX_WORK = 1 << 24  # 16x the default 2**17 * 8 * 1

_KEY_SIZE = 32
_KEY_ID_SIZE = 16
_SALT_SIZE = 16
_NONCE_SIZE = 12
_WRAPPED_DEK_SIZE = _KEY_SIZE + 16  # ciphertext + GCM tag

# magic, version, algorithm, mode, kdf
_FIXED = struct.Struct(">4sBBBB")
# salt, log2_n, r, p (password mode only)
_PASSWORD_FIELDS = struct.Struct(f">{_SALT_SIZE}sBBB")
# wrap nonce, wrapped DEK, data nonce
_TAIL = struct.Struct(f">{_NONCE_SIZE}s{_WRAPPED_DEK_SIZE}s{_NONCE_SIZE}s")


def _require_cryptography():
    """Raise CipherError with an install hint if cryptography isn't
    available."""
    if not _CRYPTOGRAPHY_AVAILABLE:
        raise CipherError(
            "The 'cryptography' package is required for encryption. "
            "Install it with: pip install mjooln[encryption]"
        )


def _normalize_key(key: bytes) -> bytes:
    """Return a raw 32-byte key from raw bytes or urlsafe-base64 input."""
    if not isinstance(key, bytes):
        raise CipherError(f"Key must be bytes, got {type(key).__name__}")
    if len(key) == _KEY_SIZE:
        return key
    try:
        decoded = base64.urlsafe_b64decode(key)
    except Exception:
        decoded = b""
    if len(decoded) == _KEY_SIZE:
        return decoded
    raise CipherError(
        "Invalid key: expected 32 raw bytes or a urlsafe-base64 "
        "encoding of 32 bytes"
    )


def _check_scrypt_params(log2_n: Any, r: Any, p: Any) -> None:
    """Reject KDF parameters that are not ints or exceed the cost
    ceilings. Raises CipherError."""
    for v in (log2_n, r, p):
        if not isinstance(v, int) or isinstance(v, bool):
            raise CipherError("KDF parameters out of bounds")
    if not (_SCRYPT_MIN_LOG2_N <= log2_n <= _SCRYPT_MAX_LOG2_N):
        raise CipherError("KDF parameters out of bounds")
    if not (1 <= r <= _SCRYPT_MAX_R and 1 <= p <= _SCRYPT_MAX_P):
        raise CipherError("KDF parameters out of bounds")
    n = 1 << log2_n
    if 128 * r * n > _SCRYPT_MAX_MEMORY or n * r * p > _SCRYPT_MAX_WORK:
        raise CipherError("KDF parameters out of bounds")


def _derive_scrypt(
    password: str, salt: bytes, log2_n: Any, r: Any, p: Any
) -> bytes:
    """Derive a 32-byte key from *password* with scrypt."""
    if not isinstance(password, str) or not password:
        raise CipherError("Password must be a non-empty string")
    _check_scrypt_params(log2_n, r, p)
    kdf = Scrypt(salt=salt, length=_KEY_SIZE, n=2**log2_n, r=r, p=p)
    return kdf.derive(password.encode())


class _Envelope(NamedTuple):
    """Parsed envelope fields; header is the full AAD-covered prefix."""

    mode: int
    kdf: int
    extra: bytes
    header: bytes
    wrap_nonce: bytes
    wrapped_dek: bytes
    data_nonce: bytes
    ciphertext: bytes


def _seal(data: bytes, kek: bytes, mode: int, kdf: int, extra: bytes) -> bytes:
    """Encrypt *data* into an envelope: fresh DEK, wrapped by *kek*, with
    the full header as associated data."""
    if not isinstance(data, bytes):
        raise CipherError(f"Data must be bytes, got {type(data).__name__}")
    dek = os.urandom(_KEY_SIZE)
    wrap_nonce = os.urandom(_NONCE_SIZE)
    wrapped_dek = AESGCM(kek).encrypt(wrap_nonce, dek, None)
    data_nonce = os.urandom(_NONCE_SIZE)
    header = (
        _FIXED.pack(MAGIC, VERSION, ALG_AES256GCM, mode, kdf)
        + extra
        + _TAIL.pack(wrap_nonce, wrapped_dek, data_nonce)
    )
    return header + AESGCM(dek).encrypt(data_nonce, data, header)


def _parse(data: bytes) -> _Envelope:
    """Parse and validate an envelope, without decrypting."""
    if not isinstance(data, bytes):
        raise CipherError(f"Data must be bytes, got {type(data).__name__}")
    if len(data) < _FIXED.size or data[:4] != MAGIC:
        raise CipherError("Not a mjooln cipher envelope (bad magic)")
    _, version, algorithm, mode, kdf = _FIXED.unpack_from(data)
    if version != VERSION:
        raise CipherError(f"Unsupported envelope format version: {version}")
    if algorithm != ALG_AES256GCM:
        raise CipherError(f"Unsupported algorithm id: {algorithm}")
    if mode == MODE_PASSWORD:
        extra_size = _PASSWORD_FIELDS.size
    elif mode == MODE_MASTER:
        extra_size = _KEY_ID_SIZE
    elif mode == MODE_KEY:
        extra_size = 0
    else:
        raise CipherError(f"Unsupported key mode: {mode}")
    header_size = _FIXED.size + extra_size + _TAIL.size
    if len(data) < header_size:
        raise CipherError("Truncated envelope")
    extra = data[_FIXED.size : _FIXED.size + extra_size]
    wrap_nonce, wrapped_dek, data_nonce = _TAIL.unpack_from(
        data, _FIXED.size + extra_size
    )
    return _Envelope(
        mode=mode,
        kdf=kdf,
        extra=extra,
        header=data[:header_size],
        wrap_nonce=wrap_nonce,
        wrapped_dek=wrapped_dek,
        data_nonce=data_nonce,
        ciphertext=data[header_size:],
    )


def _open(envelope: _Envelope, kek: bytes) -> bytes:
    """Unwrap the DEK with *kek* and decrypt the envelope payload."""
    try:
        dek = AESGCM(kek).decrypt(
            envelope.wrap_nonce, envelope.wrapped_dek, None
        )
        return AESGCM(dek).decrypt(
            envelope.data_nonce, envelope.ciphertext, envelope.header
        )
    except InvalidTag:
        raise CipherError(
            "Decryption failed: wrong key/password or corrupted data"
        )


class Cipher:
    """Versioned AES-256-GCM envelope encryption. Each call encrypts with
    a fresh random data encryption key (DEK), wrapped by a key derived
    from the given key or password and stored in the envelope header.
    Requires ``pip install mjooln[encryption]``.

    Example::

        key = Cipher.generate_key()
        encrypted = Cipher.encrypt(b"hello", key)
        Cipher.decrypt(encrypted, key)
            b'hello'

        encrypted = Cipher.encrypt_with_password(b"hello", "correct horse")
        Cipher.decrypt_with_password(encrypted, "correct horse")
            b'hello'
    """

    #: File extension for the Cipher envelope format. Part of the format
    #: itself, not user configuration.
    EXTENSION = "mjc"

    @classmethod
    def generate_key(cls) -> bytes:
        """Generate a urlsafe-base64-encoded random 256-bit key
        (length 44)."""
        _require_cryptography()
        return base64.urlsafe_b64encode(os.urandom(_KEY_SIZE))

    @classmethod
    def encrypt(cls, data: bytes, key: bytes) -> bytes:
        """Encrypt *data* with *key* (32 raw bytes or urlsafe-base64)."""
        _require_cryptography()
        kek = _normalize_key(key)
        return _seal(data, kek, MODE_KEY, KDF_NONE, b"")

    @classmethod
    def decrypt(cls, data: bytes, key: bytes) -> bytes:
        """Decrypt an envelope encrypted with encrypt(). Raises
        CipherError on wrong key, wrong mode or corrupted data."""
        _require_cryptography()
        kek = _normalize_key(key)
        envelope = _parse(data)
        if envelope.mode != MODE_KEY:
            raise CipherError(
                "Envelope is not key-encrypted; use the matching "
                "decrypt method for its mode"
            )
        return _open(envelope, kek)

    @classmethod
    def encrypt_with_password(cls, data: bytes, password: str) -> bytes:
        """Encrypt *data* with a key derived from *password* via scrypt.
        A fresh random salt is generated and stored in the envelope."""
        _require_cryptography()
        salt = os.urandom(_SALT_SIZE)
        kek = _derive_scrypt(
            password, salt, _SCRYPT_LOG2_N, _SCRYPT_R, _SCRYPT_P
        )
        extra = _PASSWORD_FIELDS.pack(
            salt, _SCRYPT_LOG2_N, _SCRYPT_R, _SCRYPT_P
        )
        return _seal(data, kek, MODE_PASSWORD, KDF_SCRYPT, extra)

    @classmethod
    def decrypt_with_password(cls, data: bytes, password: str) -> bytes:
        """Decrypt an envelope encrypted with encrypt_with_password().
        Raises CipherError on wrong password, wrong mode or corrupted
        data."""
        _require_cryptography()
        envelope = _parse(data)
        if envelope.mode != MODE_PASSWORD:
            raise CipherError(
                "Envelope is not password-encrypted; use the matching "
                "decrypt method for its mode"
            )
        if envelope.kdf != KDF_SCRYPT:
            raise CipherError(f"Unsupported KDF id: {envelope.kdf}")
        salt, log2_n, r, p = _PASSWORD_FIELDS.unpack(envelope.extra)
        kek = _derive_scrypt(password, salt, log2_n, r, p)
        return _open(envelope, kek)


class MasterKey:
    """An unlocked master key with a persistent key id. Encrypts each
    payload with a fresh DEK wrapped by the master key; the key id is
    embedded in the envelope so decrypt() can detect a key mismatch.
    Normally obtained from KeyFile.unlock() rather than constructed
    directly."""

    def __init__(self, key: bytes, key_id: bytes):
        _require_cryptography()
        if not isinstance(key, bytes) or len(key) != _KEY_SIZE:
            raise CipherError(f"Master key must be {_KEY_SIZE} raw bytes")
        if not isinstance(key_id, bytes) or len(key_id) != _KEY_ID_SIZE:
            raise CipherError(f"Key id must be {_KEY_ID_SIZE} raw bytes")
        self._key = key
        self._key_id = key_id

    @classmethod
    def generate(cls) -> "MasterKey":
        """Generate a new random master key with a random key id."""
        _require_cryptography()
        return cls(os.urandom(_KEY_SIZE), os.urandom(_KEY_ID_SIZE))

    @property
    def key_id(self) -> str:
        """Key id as a hex string."""
        return self._key_id.hex()

    def encrypt(self, data: bytes) -> bytes:
        """Encrypt *data*, embedding this key's id in the envelope."""
        return _seal(data, self._key, MODE_MASTER, KDF_NONE, self._key_id)

    def decrypt(self, data: bytes) -> bytes:
        """Decrypt an envelope encrypted with this master key. Raises
        CipherError if it was encrypted with a different master key."""
        envelope = _parse(data)
        if envelope.mode != MODE_MASTER:
            raise CipherError(
                "Envelope is not master-key-encrypted; use the matching "
                "decrypt method for its mode"
            )
        if envelope.extra != self._key_id:
            raise CipherError(
                f"Envelope was encrypted with a different master key "
                f"(id {envelope.extra.hex()}, this key is {self.key_id})"
            )
        return _open(envelope, self._key)

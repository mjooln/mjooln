# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""KeyFile: a master key encrypted at rest in a TOML file, unlockable
with a password (scrypt) or a FIDO2 hardware key (hmac-secret)."""

import base64
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mjooln.core import CipherError, Toml
from mjooln.encryption import cipher as _cipher
from mjooln.encryption.cipher import (
    _KEY_ID_SIZE,
    _KEY_SIZE,
    _NONCE_SIZE,
    _SALT_SIZE,
    _SCRYPT_MAX_LOG2_N,
    _SCRYPT_MAX_P,
    _SCRYPT_MAX_R,
    _derive_scrypt,
    _require_cryptography,
    MasterKey,
)

_FORMAT_VERSION = 1
_HARDWARE_SALT_SIZE = 32

PROTECTION_PASSWORD = "password"
PROTECTION_HARDWARE = "hardware"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode()


def _unb64(data: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(data)
    except Exception:
        raise CipherError("Invalid base64 field in key file")


class KeyFile:
    """A master key stored encrypted in a TOML file. Create one with
    ``KeyFile.create()``, then ``unlock()`` it to get a MasterKey for
    encryption/decryption. Protection is either a password (scrypt) or
    a FIDO2 hardware key such as a YubiKey 5 (requires
    ``pip install mjooln[hardware-key]``).

    Example::

        kf = KeyFile.create("~/.mjooln/master.mjk", password="hunter2")
        master = kf.unlock(password="hunter2")
        encrypted = master.encrypt(b"hello")
        master.decrypt(encrypted)
            b'hello'
    """

    def __init__(self, path: str | Path):
        self._path = Path(str(path)).expanduser()

    @property
    def path(self) -> Path:
        """Path to the key file on disk."""
        return self._path

    def exists(self) -> bool:
        """True if the key file exists on disk."""
        return self._path.is_file()

    @classmethod
    def create(
        cls,
        path: str | Path,
        password: str | None = None,
        hardware: bool = False,
        pin: str | None = None,
    ) -> "KeyFile":
        """Generate a new master key and store it encrypted at *path*.
        Protect it with either *password* or *hardware* (not both).
        With hardware protection, a credential is enrolled on the
        connected FIDO2 device (touch required; *pin* if the device has
        one). Raises CipherError if the file exists or protection is
        ambiguous."""
        _require_cryptography()
        key_file = cls(path)
        if key_file.exists():
            raise CipherError(f"Key file already exists: {key_file.path}")
        if (password is None) == (not hardware):
            raise CipherError(
                "Protect the key file with either a password or a "
                "hardware key (not both, not neither)"
            )
        master = MasterKey.generate()
        data: dict[str, Any] = {
            "format_version": _FORMAT_VERSION,
            "key_id": master.key_id,
            "created": datetime.now(timezone.utc).isoformat(),
        }
        if password is not None:
            salt = os.urandom(_SALT_SIZE)
            kek = _derive_scrypt(
                password,
                salt,
                _cipher._SCRYPT_LOG2_N,
                _cipher._SCRYPT_R,
                _cipher._SCRYPT_P,
            )
            data["protection"] = PROTECTION_PASSWORD
            data["kdf"] = {
                "salt": _b64(salt),
                "log2_n": _cipher._SCRYPT_LOG2_N,
                "r": _cipher._SCRYPT_R,
                "p": _cipher._SCRYPT_P,
            }
        else:
            from mjooln.encryption import hardware as hw

            credential = hw.enroll(pin=pin)
            salt = os.urandom(_HARDWARE_SALT_SIZE)
            kek = hw.derive(credential, salt, pin=pin)
            data["protection"] = PROTECTION_HARDWARE
            data["hardware"] = {
                "credential_id": _b64(credential),
                "salt": _b64(salt),
                "rp_id": hw.RP_ID,
            }
        data["wrapped"] = cls._wrap(master, kek)
        key_file.path.parent.mkdir(parents=True, exist_ok=True)
        Toml.write(key_file.path, data)
        os.chmod(key_file.path, 0o600)
        return key_file

    def unlock(
        self, password: str | None = None, pin: str | None = None
    ) -> MasterKey:
        """Unlock the key file and return its MasterKey. Pass *password*
        for password-protected files; hardware-protected files prompt
        for touch on the connected device (*pin* if the device has one).
        Raises CipherError on wrong password, missing device or a
        corrupt/tampered file."""
        _require_cryptography()
        if not self.exists():
            raise CipherError(f"Key file not found: {self._path}")
        data = Toml.read(self._path)
        if data.get("format_version") != _FORMAT_VERSION:
            raise CipherError(
                f"Unsupported key file format version: "
                f"{data.get('format_version')}"
            )
        protection = data.get("protection")
        if protection == PROTECTION_PASSWORD:
            if password is None:
                raise CipherError("Key file is password-protected")
            kdf = data.get("kdf", {})
            salt = _unb64(kdf.get("salt", ""))
            log2_n, r, p = kdf.get("log2_n"), kdf.get("r"), kdf.get("p")
            if (
                not all(isinstance(v, int) for v in (log2_n, r, p))
                or not (10 <= log2_n <= _SCRYPT_MAX_LOG2_N)
                or not (1 <= r <= _SCRYPT_MAX_R)
                or not (1 <= p <= _SCRYPT_MAX_P)
            ):
                raise CipherError("KDF parameters out of bounds")
            kek = _derive_scrypt(password, salt, log2_n, r, p)
        elif protection == PROTECTION_HARDWARE:
            from mjooln.encryption import hardware as hw

            hardware_data = data.get("hardware", {})
            credential = _unb64(hardware_data.get("credential_id", ""))
            salt = _unb64(hardware_data.get("salt", ""))
            kek = hw.derive(credential, salt, pin=pin)
        else:
            raise CipherError(f"Unknown key file protection: {protection}")
        return self._unwrap(data, kek)

    @staticmethod
    def _wrap(master: MasterKey, kek: bytes) -> dict[str, str]:
        """Encrypt the master key with *kek*, binding the key id as AAD."""
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        nonce = os.urandom(_NONCE_SIZE)
        wrapped = AESGCM(kek).encrypt(nonce, master._key, master._key_id)
        return {"nonce": _b64(nonce), "key": _b64(wrapped)}

    @staticmethod
    def _unwrap(data: dict[str, Any], kek: bytes) -> MasterKey:
        """Decrypt the master key using *kek* and the stored key id."""
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        key_id = bytes.fromhex(data.get("key_id", ""))
        if len(key_id) != _KEY_ID_SIZE:
            raise CipherError("Invalid key id in key file")
        wrapped = data.get("wrapped", {})
        nonce = _unb64(wrapped.get("nonce", ""))
        wrapped_key = _unb64(wrapped.get("key", ""))
        try:
            key = AESGCM(kek).decrypt(nonce, wrapped_key, key_id)
        except InvalidTag:
            raise CipherError(
                "Failed to unlock key file: wrong password/hardware key "
                "or corrupted file"
            )
        if len(key) != _KEY_SIZE:
            raise CipherError("Invalid master key in key file")
        return MasterKey(key, key_id)

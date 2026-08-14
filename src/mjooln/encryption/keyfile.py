# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""KeyFile: a master key encrypted at rest in a TOML file, unlockable
by one or more protectors -- a password (scrypt) or a FIDO2 hardware
key (hmac-secret), e.g. two YubiKeys plus a recovery password."""

import base64
import os
import re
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

_FORMAT_VERSION = 2
_FORMAT_VERSION_LEGACY = 1
_HARDWARE_SALT_SIZE = 32

PROTECTION_PASSWORD = "password"
PROTECTION_HARDWARE = "hardware"

_LABEL_REGEX = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode()


def _unb64(data: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(data)
    except Exception:
        raise CipherError("Invalid base64 field in key file")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class KeyFile:
    """A master key stored encrypted in a TOML file, protected by one or
    more independent protector slots. Create one with
    ``KeyFile.create()`` (this makes the first slot), then ``unlock()``
    it to get a MasterKey for encryption/decryption. Each slot is either
    a password (scrypt) or a FIDO2 hardware key such as a YubiKey 5
    (requires ``pip install mjooln[hardware-key]``); any one slot
    unlocks the same underlying master key, so a key file can be
    protected by e.g. two YubiKeys and a recovery password at once.

    Example::

        kf = KeyFile.create("~/.mjooln/master.mjk", password="hunter2")
        kf.add_protector(
            "yubikey-a", hardware=True, unlock_password="hunter2"
        )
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
        label: str | None = None,
    ) -> "KeyFile":
        """Generate a new master key and store it encrypted at *path*,
        protected by a single initial slot -- either *password* or
        *hardware* (not both). With hardware protection, a credential is
        enrolled on the connected FIDO2 device (touch required; *pin* if
        the device has one). *label* names the slot (default
        ``"password"``/``"hardware"``); add more slots later with
        ``add_protector()``. Raises CipherError if the file exists or
        protection is ambiguous."""
        _require_cryptography()
        key_file = cls(path)
        if key_file.exists():
            raise CipherError(f"Key file already exists: {key_file.path}")
        master = MasterKey.generate()
        slot_label, slot = cls._new_slot(
            master,
            password=password,
            hardware=hardware,
            pin=pin,
            label=label,
        )
        data: dict[str, Any] = {
            "format_version": _FORMAT_VERSION,
            "key_id": master.key_id,
            "created": _now(),
            "slots": {slot_label: slot},
        }
        cls._atomic_write(key_file.path, data)
        return key_file

    def unlock(
        self,
        password: str | None = None,
        pin: str | None = None,
        label: str | None = None,
    ) -> MasterKey:
        """Unlock the key file and return its MasterKey. Tries the
        matching slot(s): pass *password* for a password slot, or
        nothing for a hardware slot (prompts for touch on the connected
        device, *pin* if it has one). Restrict to one named slot with
        *label*. Raises CipherError if no slot could be unlocked, or if
        the file is missing/corrupt."""
        _require_cryptography()
        if not self.exists():
            raise CipherError(f"Key file not found: {self._path}")
        data = Toml.read(self._path)
        key_id, slots = self._read_slots(data)
        items = self._select_slots(slots, label)

        tried_password = False
        tried_hardware = False
        last_error: CipherError | None = None
        for slot_label, slot in items:
            protection = slot.get("protection")
            try:
                if protection == PROTECTION_PASSWORD:
                    if password is None:
                        continue
                    tried_password = True
                    kek = self._password_kek(slot, password)
                elif protection == PROTECTION_HARDWARE:
                    tried_hardware = True
                    kek = self._hardware_kek(slot, pin)
                else:
                    last_error = CipherError(
                        f"Unknown protector type in slot "
                        f"{slot_label!r}: {protection}"
                    )
                    continue
                return self._unwrap(key_id, slot["wrapped"], kek)
            except CipherError as e:
                last_error = e
                continue

        if not tried_password and not tried_hardware:
            raise CipherError(
                "Key file is password-protected; pass password=..."
            )
        raise last_error or CipherError(
            "Failed to unlock key file with any available protector"
        )

    def add_protector(
        self,
        label: str,
        password: str | None = None,
        hardware: bool = False,
        pin: str | None = None,
        unlock_password: str | None = None,
        unlock_pin: str | None = None,
        unlock_label: str | None = None,
    ) -> None:
        """Add a new protector slot named *label* (either *password* or
        *hardware*), after unlocking with an existing protector to prove
        authorization. Does not touch any other slot or re-encrypt any
        payload data. Raises CipherError if *label* already exists or is
        invalid."""
        if not _LABEL_REGEX.match(label):
            raise CipherError(f"Invalid protector label: {label!r}")
        master = self.unlock(
            password=unlock_password, pin=unlock_pin, label=unlock_label
        )
        data = Toml.read(self._path)
        _, slots = self._read_slots(data)
        if label in slots:
            raise CipherError(f"Protector slot already exists: {label}")
        new_label, slot = self._new_slot(
            master,
            password=password,
            hardware=hardware,
            pin=pin,
            label=label,
        )
        slots[new_label] = slot
        self._write_slots(data, master.key_id, slots)

    def remove_protector(
        self,
        label: str,
        unlock_password: str | None = None,
        unlock_pin: str | None = None,
        unlock_label: str | None = None,
    ) -> None:
        """Remove protector slot *label*, after unlocking with a
        (typically different) existing protector to prove authorization.
        Refuses to remove the last remaining slot. Raises CipherError if
        *label* does not exist."""
        master = self.unlock(
            password=unlock_password, pin=unlock_pin, label=unlock_label
        )
        data = Toml.read(self._path)
        _, slots = self._read_slots(data)
        if label not in slots:
            raise CipherError(f"No such protector slot: {label}")
        if len(slots) <= 1:
            raise CipherError("Refusing to remove the last protector slot")
        del slots[label]
        self._write_slots(data, master.key_id, slots)

    def list_protectors(self) -> list[dict[str, str]]:
        """List protector slots as ``{"label", "protection", "created"}``
        dicts, without secrets. Raises CipherError if the file is
        missing/corrupt."""
        if not self.exists():
            raise CipherError(f"Key file not found: {self._path}")
        data = Toml.read(self._path)
        _, slots = self._read_slots(data)
        return [
            {
                "label": slot_label,
                "protection": slot.get("protection", "?"),
                "created": slot.get("created", "?"),
            }
            for slot_label, slot in slots.items()
        ]

    # -- slot construction / selection ------------------------------------

    @classmethod
    def _new_slot(
        cls,
        master: MasterKey,
        password: str | None,
        hardware: bool,
        pin: str | None,
        label: str | None,
    ) -> tuple[str, dict[str, Any]]:
        """Build a (label, slot) pair wrapping *master* under a new KEK
        derived from *password* or a hardware device."""
        if (password is None) == (not hardware):
            raise CipherError(
                "Protect the slot with either a password or a hardware "
                "key (not both, not neither)"
            )
        slot: dict[str, Any] = {"created": _now()}
        if password is not None:
            slot_label = label or PROTECTION_PASSWORD
            salt = os.urandom(_SALT_SIZE)
            kek = _derive_scrypt(
                password,
                salt,
                _cipher._SCRYPT_LOG2_N,
                _cipher._SCRYPT_R,
                _cipher._SCRYPT_P,
            )
            slot["protection"] = PROTECTION_PASSWORD
            slot["kdf"] = {
                "salt": _b64(salt),
                "log2_n": _cipher._SCRYPT_LOG2_N,
                "r": _cipher._SCRYPT_R,
                "p": _cipher._SCRYPT_P,
            }
        else:
            from mjooln.encryption import hardware as hw

            slot_label = label or PROTECTION_HARDWARE
            credential = hw.enroll(pin=pin)
            salt = os.urandom(_HARDWARE_SALT_SIZE)
            kek = hw.derive(credential, salt, pin=pin)
            slot["protection"] = PROTECTION_HARDWARE
            slot["hardware"] = {
                "credential_id": _b64(credential),
                "salt": _b64(salt),
                "rp_id": hw.RP_ID,
            }
        if not _LABEL_REGEX.match(slot_label):
            raise CipherError(f"Invalid protector label: {slot_label!r}")
        slot["wrapped"] = cls._wrap(master, kek)
        return slot_label, slot

    @staticmethod
    def _select_slots(
        slots: dict[str, dict[str, Any]], label: str | None
    ) -> list[tuple[str, dict[str, Any]]]:
        if label is not None:
            if label not in slots:
                raise CipherError(f"No such protector slot: {label}")
            return [(label, slots[label])]
        if not slots:
            raise CipherError("Key file has no protector slots")
        return list(slots.items())

    @staticmethod
    def _password_kek(slot: dict[str, Any], password: str) -> bytes:
        kdf = slot.get("kdf", {})
        salt = _unb64(kdf.get("salt", ""))
        log2_n, r, p = kdf.get("log2_n"), kdf.get("r"), kdf.get("p")
        if (
            not all(isinstance(v, int) for v in (log2_n, r, p))
            or not (10 <= log2_n <= _SCRYPT_MAX_LOG2_N)
            or not (1 <= r <= _SCRYPT_MAX_R)
            or not (1 <= p <= _SCRYPT_MAX_P)
        ):
            raise CipherError("KDF parameters out of bounds")
        return _derive_scrypt(password, salt, log2_n, r, p)

    @staticmethod
    def _hardware_kek(slot: dict[str, Any], pin: str | None) -> bytes:
        from mjooln.encryption import hardware as hw

        hardware_data = slot.get("hardware", {})
        credential = _unb64(hardware_data.get("credential_id", ""))
        salt = _unb64(hardware_data.get("salt", ""))
        return hw.derive(credential, salt, pin=pin)

    # -- format read/write -------------------------------------------------

    @staticmethod
    def _read_slots(
        data: dict[str, Any],
    ) -> tuple[str, dict[str, dict[str, Any]]]:
        """Return (key_id_hex, slots) for either a v2 file (native
        slots) or a v1 file (single implicit slot synthesized from its
        flat fields)."""
        version = data.get("format_version")
        key_id = data.get("key_id", "")
        if version == _FORMAT_VERSION:
            slots = data.get("slots", {})
            if not isinstance(slots, dict):
                raise CipherError("Invalid key file: slots must be a table")
            return key_id, slots
        if version == _FORMAT_VERSION_LEGACY:
            legacy_slot: dict[str, Any] = {
                "protection": data.get("protection"),
                "created": data.get("created", "?"),
                "wrapped": data.get("wrapped", {}),
            }
            if "kdf" in data:
                legacy_slot["kdf"] = data["kdf"]
            if "hardware" in data:
                legacy_slot["hardware"] = data["hardware"]
            return key_id, {"legacy": legacy_slot}
        raise CipherError(f"Unsupported key file format version: {version}")

    def _write_slots(
        self,
        data: dict[str, Any],
        key_id: str,
        slots: dict[str, dict[str, Any]],
    ) -> None:
        new_data: dict[str, Any] = {
            "format_version": _FORMAT_VERSION,
            "key_id": key_id,
            "created": data.get("created", _now()),
            "slots": slots,
        }
        self._atomic_write(self._path, new_data)

    @staticmethod
    def _atomic_write(path: Path, data: dict[str, Any]) -> None:
        """Write *data* as TOML via a temp file + atomic rename, so an
        interrupted write cannot corrupt the only copy of the file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_name(f".{path.name}.tmp-{os.getpid()}")
        Toml.write(tmp_path, data)
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, path)

    @staticmethod
    def _wrap(master: MasterKey, kek: bytes) -> dict[str, str]:
        """Encrypt the master key with *kek*, binding the key id as AAD."""
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        nonce = os.urandom(_NONCE_SIZE)
        wrapped = AESGCM(kek).encrypt(nonce, master._key, master._key_id)
        return {"nonce": _b64(nonce), "key": _b64(wrapped)}

    @staticmethod
    def _unwrap(
        key_id_hex: str, wrapped: dict[str, Any], kek: bytes
    ) -> MasterKey:
        """Decrypt the master key using *kek* and the stored key id."""
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        key_id = bytes.fromhex(key_id_hex)
        if len(key_id) != _KEY_ID_SIZE:
            raise CipherError("Invalid key id in key file")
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

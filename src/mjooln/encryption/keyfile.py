# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""KeyFile: a master key encrypted at rest in a TOML file, unlockable
by one or more protectors -- a password (scrypt) or a FIDO2 hardware
key (hmac-secret), e.g. two YubiKeys plus a recovery password."""

import base64
import contextlib
import os
import re
import tempfile
import tomllib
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
_KEY_ID_REGEX = re.compile(r"[0-9a-f]{32}")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode()


def _unb64(data: str) -> bytes:
    try:
        return base64.b64decode(data, altchars=b"-_", validate=True)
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

    Concurrent slot changes from separate processes are last-writer-wins;
    serialise them in the caller.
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
        data = self._load()
        key_id, slots = self._read_slots(data)
        items = self._select_slots(slots, label)

        tried_password = False
        tried_hardware = False
        last_error: CipherError | None = None
        for slot_label, slot in items:
            if not _LABEL_REGEX.match(slot_label):
                last_error = CipherError(
                    f"Invalid key file: invalid slot label {slot_label!r}"
                )
                continue
            protection = slot.get("protection")
            try:
                where = f"wrapped key in slot {slot_label!r}"
                if protection == PROTECTION_PASSWORD:
                    if password is None:
                        continue
                    tried_password = True
                    wrapped = self._table(slot, "wrapped", where)
                    kek = self._password_kek(slot, password, slot_label)
                elif protection == PROTECTION_HARDWARE:
                    tried_hardware = True
                    wrapped = self._table(slot, "wrapped", where)
                    kek = self._hardware_kek(slot, pin, slot_label)
                else:
                    last_error = CipherError(
                        f"Unknown protector type in slot "
                        f"{slot_label!r}: {protection}"
                    )
                    continue
                return self._unwrap(key_id, wrapped, kek)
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
        data = self._load()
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
        data = self._load()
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
        data = self._load()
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

    def _load(self) -> dict[str, Any]:
        try:
            return Toml.read(self._path)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
            raise CipherError(f"Invalid key file (not valid TOML): {e}")

    @staticmethod
    def _table(parent: dict[str, Any], key: str, where: str) -> dict[str, Any]:
        value = parent.get(key)
        if not isinstance(value, dict):
            raise CipherError(f"Invalid key file: missing or malformed {where}")
        return value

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
            credential = hw.enroll(pin=pin, user_verification=hw.DEFAULT_UV)
            salt = os.urandom(_HARDWARE_SALT_SIZE)
            kek = hw.derive(
                credential, salt, pin=pin, user_verification=hw.DEFAULT_UV
            )
            slot["protection"] = PROTECTION_HARDWARE
            slot["hardware"] = {
                "credential_id": _b64(credential),
                "salt": _b64(salt),
                "rp_id": hw.RP_ID,
                "uv": hw.DEFAULT_UV,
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
    def _password_kek(slot: dict[str, Any], password: str, label: str) -> bytes:
        kdf = KeyFile._table(slot, "kdf", f"kdf table in slot {label!r}")
        salt = _unb64(kdf.get("salt", ""))
        log2_n, r, p = kdf.get("log2_n"), kdf.get("r"), kdf.get("p")
        return _derive_scrypt(password, salt, log2_n, r, p)

    @staticmethod
    def _hardware_kek(
        slot: dict[str, Any], pin: str | None, label: str
    ) -> bytes:
        from mjooln.encryption import hardware as hw

        hardware_data = KeyFile._table(
            slot, "hardware", f"hardware table in slot {label!r}"
        )
        credential = _unb64(hardware_data.get("credential_id", ""))
        salt = _unb64(hardware_data.get("salt", ""))
        uv = hardware_data.get("uv")
        if not isinstance(uv, str) or not uv:
            raise CipherError(
                f"Invalid key file: missing user verification mode "
                f"in slot {label!r}"
            )
        if len(salt) != 32:
            raise CipherError(
                f"Invalid key file: hardware salt in slot {label!r} must "
                f"be 32 bytes"
            )
        return hw.derive(credential, salt, pin=pin, user_verification=uv)

    # -- format read/write -------------------------------------------------

    @staticmethod
    def _read_slots(
        data: dict[str, Any],
    ) -> tuple[str, dict[str, dict[str, Any]]]:
        """Return (key_id_hex, slots) for either a v2 file (native
        slots) or a v1 file (single implicit slot synthesized from its
        flat fields)."""
        version = data.get("format_version")
        key_id = data.get("key_id")
        if version not in (_FORMAT_VERSION, _FORMAT_VERSION_LEGACY):
            raise CipherError(f"Unsupported key file format version: {version}")
        if not isinstance(key_id, str) or not _KEY_ID_REGEX.fullmatch(key_id):
            raise CipherError("Invalid key id in key file")
        if version == _FORMAT_VERSION:
            slots = KeyFile._table(data, "slots", "slots table")
            for slot_label, slot in slots.items():
                if not isinstance(slot, dict):
                    raise CipherError(
                        f"Invalid key file: slot {slot_label!r} must be a table"
                    )
            return key_id, slots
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
        """Write *data* as TOML via an exclusive 0o600 temp file in the
        same directory, fsync, then atomic rename, so an interrupted
        write can neither corrupt nor lose the only copy of the file."""
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, tmp_name = tempfile.mkstemp(
            dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(Toml.dumps(data))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_name, path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp_name)
            raise
        # Persist the rename itself; best-effort (not supported everywhere)
        with contextlib.suppress(OSError):
            dir_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)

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
        if len(nonce) != _NONCE_SIZE:
            raise CipherError("Invalid wrapped-key nonce in key file")
        try:
            key = AESGCM(kek).decrypt(nonce, wrapped_key, key_id)
        except (InvalidTag, ValueError):
            raise CipherError(
                "Failed to unlock key file: wrong password/hardware key "
                "or corrupted file"
            )
        if len(key) != _KEY_SIZE:
            raise CipherError("Invalid master key in key file")
        return MasterKey(key, key_id)

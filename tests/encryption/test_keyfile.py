# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
import stat

import pytest

from mjooln import CipherError, KeyFile, MasterKey, Toml
from mjooln.encryption import cipher as cipher_module


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    """Lower scrypt cost for test speed; the key file stores the params."""
    monkeypatch.setattr(cipher_module, "_SCRYPT_LOG2_N", 12)


@pytest.fixture
def key_path(tmp_path):
    return tmp_path / "master.mjk"


class TestCreate:
    def test_create_writes_file(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        assert kf.exists()
        assert kf.path == key_path

    def test_create_restricts_permissions(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        mode = stat.S_IMODE(os.stat(key_path).st_mode)
        assert mode == 0o600

    def test_create_is_valid_toml(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        data = Toml.read(key_path)
        assert data["format_version"] == 2
        assert len(bytes.fromhex(data["key_id"])) == 16
        slot = data["slots"]["password"]
        assert slot["protection"] == "password"
        assert set(slot["kdf"]) == {"salt", "log2_n", "r", "p"}
        assert set(slot["wrapped"]) == {"nonce", "key"}

    def test_create_custom_label(self, key_path):
        KeyFile.create(key_path, password="hunter2", label="recovery")
        data = Toml.read(key_path)
        assert set(data["slots"]) == {"recovery"}

    def test_create_existing_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="exists"):
            KeyFile.create(key_path, password="other")

    def test_create_creates_parent_folders(self, tmp_path):
        path = tmp_path / "a" / "b" / "master.mjk"
        assert KeyFile.create(path, password="hunter2").exists()

    def test_create_without_protection_fails(self, key_path):
        with pytest.raises(CipherError, match="password or a"):
            KeyFile.create(key_path)

    def test_create_with_both_protections_fails(self, key_path):
        with pytest.raises(CipherError, match="password or a"):
            KeyFile.create(key_path, password="hunter2", hardware=True)


class TestUnlock:
    def test_unlock_roundtrip(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        master = KeyFile(key_path).unlock(password="hunter2")
        assert isinstance(master, MasterKey)
        data = b"secret payload"
        assert master.decrypt(master.encrypt(data)) == data

    def test_unlock_preserves_key_id(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        master = kf.unlock(password="hunter2")
        assert master.key_id == Toml.read(key_path)["key_id"]

    def test_unlock_wrong_password_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="wrong password"):
            KeyFile(key_path).unlock(password="wrong")

    def test_unlock_without_password_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="password-protected"):
            KeyFile(key_path).unlock()

    def test_unlock_missing_file_fails(self, key_path):
        with pytest.raises(CipherError, match="not found"):
            KeyFile(key_path).unlock(password="hunter2")

    def test_unlock_tampered_file_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        data = Toml.read(key_path)
        data["key_id"] = bytes(16).hex()
        Toml.write(key_path, data)
        with pytest.raises(CipherError):
            KeyFile(key_path).unlock(password="hunter2")

    def test_unlock_unsupported_version_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        data = Toml.read(key_path)
        data["format_version"] = 99
        Toml.write(key_path, data)
        with pytest.raises(CipherError, match="version"):
            KeyFile(key_path).unlock(password="hunter2")

    def test_unlock_kdf_params_out_of_bounds_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        data = Toml.read(key_path)
        data["slots"]["password"]["kdf"]["log2_n"] = 30
        Toml.write(key_path, data)
        with pytest.raises(CipherError, match="out of bounds"):
            KeyFile(key_path).unlock(password="hunter2")

    def test_two_key_files_are_incompatible(self, tmp_path):
        a = KeyFile.create(tmp_path / "a.mjk", password="pw")
        b = KeyFile.create(tmp_path / "b.mjk", password="pw")
        encrypted = a.unlock(password="pw").encrypt(b"data")
        with pytest.raises(CipherError, match="different master key"):
            b.unlock(password="pw").decrypt(encrypted)

    def test_unlock_unknown_label_fails(self, key_path):
        KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="No such protector slot"):
            KeyFile(key_path).unlock(password="hunter2", label="nope")

    def test_unlock_reads_legacy_v1_file(self, key_path):
        """A hand-written v1 (pre-slots) file must still unlock."""
        KeyFile.create(key_path, password="hunter2")
        data = Toml.read(key_path)
        slot = data["slots"]["password"]
        legacy = {
            "format_version": 1,
            "key_id": data["key_id"],
            "created": data["created"],
            "protection": slot["protection"],
            "kdf": slot["kdf"],
            "wrapped": slot["wrapped"],
        }
        Toml.write(key_path, legacy)
        master = KeyFile(key_path).unlock(password="hunter2")
        assert master.decrypt(master.encrypt(b"x")) == b"x"


class TestProtectors:
    def test_add_protector_unlocks_with_new_slot(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        kf.add_protector(
            "backup", password="other-pw", unlock_password="hunter2"
        )
        master = kf.unlock(password="other-pw")
        assert master.decrypt(master.encrypt(b"x")) == b"x"

    def test_add_protector_keeps_original_slot(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        kf.add_protector(
            "backup", password="other-pw", unlock_password="hunter2"
        )
        assert kf.unlock(password="hunter2") is not None

    def test_add_protector_duplicate_label_fails(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="already exists"):
            kf.add_protector(
                "password", password="other-pw", unlock_password="hunter2"
            )

    def test_add_protector_invalid_label_fails(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="Invalid protector label"):
            kf.add_protector(
                "bad label!", password="pw", unlock_password="hunter2"
            )

    def test_add_protector_wrong_unlock_credential_fails(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError):
            kf.add_protector(
                "backup", password="other-pw", unlock_password="wrong"
            )

    def test_remove_protector(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        kf.add_protector(
            "backup", password="other-pw", unlock_password="hunter2"
        )
        kf.remove_protector("backup", unlock_password="hunter2")
        assert [p["label"] for p in kf.list_protectors()] == ["password"]
        with pytest.raises(CipherError):
            kf.unlock(password="other-pw")

    def test_remove_protector_unknown_label_fails(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        kf.add_protector(
            "backup", password="other-pw", unlock_password="hunter2"
        )
        with pytest.raises(CipherError, match="No such protector slot"):
            kf.remove_protector("nope", unlock_password="hunter2")

    def test_remove_last_protector_fails(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2")
        with pytest.raises(CipherError, match="last protector slot"):
            kf.remove_protector("password", unlock_password="hunter2")

    def test_list_protectors(self, key_path):
        kf = KeyFile.create(key_path, password="hunter2", label="primary")
        kf.add_protector(
            "backup", password="other-pw", unlock_password="hunter2"
        )
        labels = {p["label"] for p in kf.list_protectors()}
        assert labels == {"primary", "backup"}
        for p in kf.list_protectors():
            assert p["protection"] == "password"

    def test_add_remove_uses_atomic_write(self, key_path):
        """No leftover temp files after slot mutations."""
        kf = KeyFile.create(key_path, password="hunter2")
        kf.add_protector(
            "backup", password="other-pw", unlock_password="hunter2"
        )
        kf.remove_protector("backup", unlock_password="hunter2")
        leftovers = [
            f for f in os.listdir(key_path.parent) if f.startswith(".")
        ]
        assert leftovers == []


class TestHardware:
    def test_is_available_returns_bool(self):
        from mjooln.encryption import hardware

        assert isinstance(hardware.is_available(), bool)

    def test_hardware_roundtrip(self, key_path):
        from mjooln.encryption import hardware

        if not hardware.is_available():
            pytest.skip("No FIDO2 device with hmac-secret connected")
        # Requires two touches: enroll + derive
        kf = KeyFile.create(key_path, hardware=True)
        master = kf.unlock()
        assert master.decrypt(master.encrypt(b"data")) == b"data"

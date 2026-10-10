# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import base64

import pytest

from mjooln import Cipher, CipherError, MasterKey
from mjooln.encryption import cipher as cipher_module


@pytest.fixture
def fast_scrypt(monkeypatch):
    """Lower scrypt cost for test speed; the envelope stores the params."""
    monkeypatch.setattr(cipher_module, "_SCRYPT_LOG2_N", 12)


def test_generate_key():
    key = Cipher.generate_key()
    assert isinstance(key, bytes)
    assert len(key) == 44
    assert len(base64.urlsafe_b64decode(key)) == 32
    assert key != Cipher.generate_key()


def test_encrypt_decrypt_with_b64_key():
    key = Cipher.generate_key()
    data = b"some secret data"
    encrypted = Cipher.encrypt(data, key)
    assert encrypted != data
    assert encrypted.startswith(cipher_module.MAGIC)
    assert Cipher.decrypt(encrypted, key) == data


def test_encrypt_decrypt_with_raw_key():
    key = base64.urlsafe_b64decode(Cipher.generate_key())
    assert len(key) == 32
    data = b"raw key data"
    assert Cipher.decrypt(Cipher.encrypt(data, key), key) == data


def test_raw_and_b64_key_are_interchangeable():
    key_b64 = Cipher.generate_key()
    key_raw = base64.urlsafe_b64decode(key_b64)
    encrypted = Cipher.encrypt(b"data", key_b64)
    assert Cipher.decrypt(encrypted, key_raw) == b"data"


def test_unique_ciphertext_per_call():
    key = Cipher.generate_key()
    assert Cipher.encrypt(b"same", key) != Cipher.encrypt(b"same", key)


def test_wrong_key_fails():
    encrypted = Cipher.encrypt(b"data", Cipher.generate_key())
    with pytest.raises(CipherError):
        Cipher.decrypt(encrypted, Cipher.generate_key())


def test_invalid_key_fails():
    with pytest.raises(CipherError):
        Cipher.encrypt(b"data", b"too short")
    with pytest.raises(CipherError):
        Cipher.encrypt(b"data", "not bytes")


def test_non_bytes_data_fails():
    with pytest.raises(CipherError):
        Cipher.encrypt("not bytes", Cipher.generate_key())


def test_tampered_ciphertext_fails():
    key = Cipher.generate_key()
    encrypted = bytearray(Cipher.encrypt(b"data", key))
    encrypted[-1] ^= 0x01
    with pytest.raises(CipherError):
        Cipher.decrypt(bytes(encrypted), key)


def test_tampered_header_fails():
    key = Cipher.generate_key()
    encrypted = bytearray(Cipher.encrypt(b"data", key))
    # Flip a bit in the wrap nonce (first header field after the fixed part)
    encrypted[8] ^= 0x01
    with pytest.raises(CipherError):
        Cipher.decrypt(bytes(encrypted), key)


def test_bad_magic_fails():
    key = Cipher.generate_key()
    with pytest.raises(CipherError, match="magic"):
        Cipher.decrypt(b"XXXX" + b"\x00" * 100, key)


def test_unsupported_version_fails():
    key = Cipher.generate_key()
    encrypted = bytearray(Cipher.encrypt(b"data", key))
    encrypted[4] = 99
    with pytest.raises(CipherError, match="version"):
        Cipher.decrypt(bytes(encrypted), key)


def test_truncated_envelope_fails():
    key = Cipher.generate_key()
    encrypted = Cipher.encrypt(b"data", key)
    with pytest.raises(CipherError, match="[Tt]runcated"):
        Cipher.decrypt(encrypted[:20], key)


def test_password_roundtrip(fast_scrypt):
    data = b"password protected data"
    encrypted = Cipher.encrypt_with_password(data, "correct horse")
    assert Cipher.decrypt_with_password(encrypted, "correct horse") == data


def test_wrong_password_fails(fast_scrypt):
    encrypted = Cipher.encrypt_with_password(b"data", "right")
    with pytest.raises(CipherError):
        Cipher.decrypt_with_password(encrypted, "wrong")


def test_empty_password_fails():
    with pytest.raises(CipherError):
        Cipher.encrypt_with_password(b"data", "")


def test_password_salt_is_unique(fast_scrypt):
    a = Cipher.encrypt_with_password(b"same", "pw")
    b = Cipher.encrypt_with_password(b"same", "pw")
    # Salt lives in the extra field right after the fixed header
    assert a[8:24] != b[8:24]


def test_kdf_params_out_of_bounds_fails(fast_scrypt):
    encrypted = bytearray(Cipher.encrypt_with_password(b"data", "pw"))
    # log2_n byte sits right after the 16-byte salt in the extra field
    encrypted[24] = 30
    with pytest.raises(CipherError, match="out of bounds"):
        Cipher.decrypt_with_password(bytes(encrypted), "pw")


def test_kdf_params_memory_bound_fails(fast_scrypt):
    encrypted = bytearray(Cipher.encrypt_with_password(b"data", "pw"))
    encrypted[24] = 20  # log2_n
    encrypted[25] = 32  # r -> 4 GiB
    with pytest.raises(CipherError, match="out of bounds"):
        Cipher.decrypt_with_password(bytes(encrypted), "pw")


@pytest.mark.parametrize("params", [(17, 8, 1), (20, 8, 1)])
def test_check_scrypt_params_accepts(params):
    cipher_module._check_scrypt_params(*params)


@pytest.mark.parametrize(
    "params",
    [(20, 9, 1), (20, 8, 3), (9, 8, 1), (True, 8, 1), ("17", 8, 1)],
)
def test_check_scrypt_params_rejects(params):
    with pytest.raises(CipherError, match="out of bounds"):
        cipher_module._check_scrypt_params(*params)


def test_mode_mismatch_fails(fast_scrypt):
    key = Cipher.generate_key()
    key_encrypted = Cipher.encrypt(b"data", key)
    pw_encrypted = Cipher.encrypt_with_password(b"data", "pw")
    with pytest.raises(CipherError, match="mode"):
        Cipher.decrypt_with_password(key_encrypted, "pw")
    with pytest.raises(CipherError, match="mode"):
        Cipher.decrypt(pw_encrypted, key)


class TestMasterKey:
    def test_generate_and_roundtrip(self):
        master = MasterKey.generate()
        data = b"master key data"
        encrypted = master.encrypt(data)
        assert master.decrypt(encrypted) == data

    def test_key_id_is_hex(self):
        master = MasterKey.generate()
        assert len(master.key_id) == 32
        int(master.key_id, 16)

    def test_wrong_master_key_fails(self):
        encrypted = MasterKey.generate().encrypt(b"data")
        with pytest.raises(CipherError, match="different master key"):
            MasterKey.generate().decrypt(encrypted)

    def test_mode_mismatch_fails(self):
        master = MasterKey.generate()
        key_encrypted = Cipher.encrypt(b"data", Cipher.generate_key())
        with pytest.raises(CipherError, match="mode"):
            master.decrypt(key_encrypted)

    def test_invalid_construction_fails(self):
        with pytest.raises(CipherError):
            MasterKey(b"short", b"x" * 16)
        with pytest.raises(CipherError):
            MasterKey(b"x" * 32, b"short")

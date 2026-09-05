# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import File, Folder, Cipher, Crypt, MasterKey
from mjooln.core import FileError


class TestFileCreation:
    def test_from_path_string(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        assert isinstance(fi, File)

    def test_glass_pattern(self, tmp_path):
        fi1 = File(str(tmp_path / "test.txt"))
        fi2 = File(fi1)
        assert fi1 is fi2

    def test_no_args_raises(self):
        with pytest.raises(FileError):
            File()

    def test_repr(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        assert repr(fi) == f"File('{fi}')"

    def test_at_home(self):
        fi = File.at_home("test.txt")
        assert isinstance(fi, File)
        assert fi.name == "test.txt"


class TestFileProperties:
    def test_extension(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        assert fi.extension == "txt"

    def test_extension_none(self, tmp_path):
        fi = File(str(tmp_path / "noext"))
        assert fi.extension is None

    def test_extensions_multiple(self, tmp_path):
        fi = File(str(tmp_path / "test.json.gz.aes"))
        assert fi.extensions == ["json", "gz", "aes"]

    def test_is_compressed(self, tmp_path):
        assert File(str(tmp_path / "test.txt.gz")).is_compressed
        assert not File(str(tmp_path / "test.txt")).is_compressed

    def test_is_encrypted(self, tmp_path):
        assert File(str(tmp_path / "test.txt.mjc")).is_encrypted
        assert File(str(tmp_path / "test.txt.aes")).is_encrypted
        assert not File(str(tmp_path / "test.txt")).is_encrypted

    def test_stub(self, tmp_path):
        fi = File(str(tmp_path / "myfile.json.gz.aes"))
        assert fi.stub == "myfile"

    def test_stub_hidden(self, tmp_path):
        fi = File(str(tmp_path / ".hidden.json"))
        assert fi.stub == "hidden"

    def test_is_hidden(self, tmp_path):
        assert File(str(tmp_path / ".secret")).is_hidden
        assert not File(str(tmp_path / "visible.txt")).is_hidden

    def test_folder_property(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        assert isinstance(fi.folder, Folder)
        assert str(fi.folder) == str(tmp_path)


class TestFileWriteRead:
    def test_write_read_text(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello world")
        assert fi.read() == "hello world"

    def test_write_read_binary(self, tmp_path):
        fi = File(str(tmp_path / "test.bin"))
        fi.write(b"\x00\x01\x02", mode="wb")
        assert fi.read(mode="rb") == b"\x00\x01\x02"

    def test_write_creates_parent_dirs(self, tmp_path):
        fi = File(str(tmp_path / "a" / "b" / "test.txt"))
        fi.write("nested")
        assert fi.read() == "nested"


class TestFileJson:
    def test_write_read_json(self, tmp_path):
        fi = File(str(tmp_path / "data.json"))
        data = {"key": "value", "number": 42}
        fi.write_json(data)
        result = fi.read_json()
        assert result == data

    def test_write_read_yaml(self, tmp_path):
        fi = File(str(tmp_path / "data.yaml"))
        data = {"key": "value", "items": [1, 2, 3]}
        fi.write_yaml(data)
        result = fi.read_yaml()
        assert result == data


class TestFileOperations:
    def test_touch_untouch(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.touch()
        assert fi.exists()
        fi.untouch()
        assert not fi.exists()

    def test_untouch_nonempty_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("content")
        with pytest.raises(FileError):
            fi.untouch()

    def test_delete(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("content")
        fi.delete()
        assert not fi.exists()

    def test_delete_missing_raises(self, tmp_path):
        fi = File(str(tmp_path / "nope.txt"))
        with pytest.raises(FileError):
            fi.delete()

    def test_delete_missing_ok(self, tmp_path):
        fi = File(str(tmp_path / "nope.txt"))
        fi.delete(missing_ok=True)  # should not raise

    def test_read_nonexistent_raises(self, tmp_path):
        fi = File(str(tmp_path / "nope.txt"))
        with pytest.raises(FileError):
            fi.read()


class TestFileRename:
    def test_rename(self, tmp_path):
        fi = File(str(tmp_path / "old.txt"))
        fi.write("content")
        fi2 = fi.rename("new.txt")
        assert fi2.exists()
        assert fi2.name == "new.txt"
        assert not fi.exists()

    def test_rename_with_absolute_path(self, tmp_path):
        fi = File(str(tmp_path / "old.txt"))
        fi.write("content")
        dest = tmp_path / "sub"
        dest.mkdir()
        fi2 = fi.rename(str(dest / "moved.txt"))
        assert fi2.exists()
        assert fi2.name == "moved.txt"
        assert not fi.exists()


class TestFileMoveCopy:
    def test_move(self, tmp_path):
        src = File(str(tmp_path / "test.txt"))
        src.write("content")
        dest = Folder(str(tmp_path / "dest"))
        moved = src.move(dest)
        assert moved.exists()
        assert not src.exists()
        assert moved.read() == "content"

    def test_copy(self, tmp_path):
        src = File(str(tmp_path / "test.txt"))
        src.write("content")
        dest = Folder(str(tmp_path / "dest"))
        copied = src.copy(dest)
        assert copied.exists()
        assert src.exists()
        assert copied.read() == "content"

    def test_copy_same_folder_raises(self, tmp_path):
        src = File(str(tmp_path / "test.txt"))
        src.write("content")
        with pytest.raises(FileError):
            src.copy(Folder(str(tmp_path)))

    def test_move_nonexistent_raises(self, tmp_path):
        fi = File(str(tmp_path / "nope.txt"))
        with pytest.raises(FileError):
            fi.move(Folder(str(tmp_path / "dest")))

    def test_move_overwrite(self, tmp_path):
        src = File(str(tmp_path / "test.txt"))
        src.write("new content")
        dest = Folder(str(tmp_path / "dest"))
        dest.touch()
        existing = dest * "test.txt"
        existing.write("old content")
        with pytest.raises(FileError):
            src.move(dest)
        moved = src.move(dest, overwrite=True)
        assert moved.read() == "new content"

    def test_copy_overwrite(self, tmp_path):
        src = File(str(tmp_path / "test.txt"))
        src.write("new content")
        dest = Folder(str(tmp_path / "dest"))
        dest.touch()
        existing = dest * "test.txt"
        existing.write("old content")
        with pytest.raises(FileError):
            src.copy(dest)
        copied = src.copy(dest, overwrite=True)
        assert copied.read() == "new content"
        assert src.exists()

    def test_copy_with_new_name(self, tmp_path):
        src = File(str(tmp_path / "test.txt"))
        src.write("content")
        dest = Folder(str(tmp_path / "dest"))
        copied = src.copy(dest, new_name="renamed.txt")
        assert copied.name == "renamed.txt"
        assert copied.read() == "content"


class TestFileChecksum:
    def test_sha256(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello")
        assert isinstance(fi.sha256, str)
        assert len(fi.sha256) == 64

    def test_checksum_deterministic(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello")
        assert fi.sha256 == fi.sha256

    def test_checksum_nonexistent_raises(self, tmp_path):
        fi = File(str(tmp_path / "nope.txt"))
        with pytest.raises(FileError):
            fi.checksum()


class TestFileSiblings:
    def test_siblings(self, tmp_path):
        for name in ("a.txt", "b.txt", "c.txt"):
            File(str(tmp_path / name)).write("x")
        fi = File(str(tmp_path / "a.txt"))
        sibs = list(fi.siblings())
        names = {s.name for s in sibs}
        assert "b.txt" in names
        assert "c.txt" in names
        assert "a.txt" not in names

    def test_new_sibling(self, tmp_path):
        fi = File(str(tmp_path / "a.txt"))
        sib = fi.new_sibling("b.txt")
        assert isinstance(sib, File)
        assert sib.name == "b.txt"
        assert sib.folder == fi.folder


class TestFileReadLines:
    def test_read_lines(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("line1\nline2\nline3\n")
        lines = list(fi.read_lines())
        assert lines == ["line1", "line2", "line3"]

    def test_read_lines_limit(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("a\nb\nc\nd\n")
        lines = list(fi.read_lines(num_lines=2))
        assert len(lines) == 2


class TestFileCompression:
    def test_compress_decompress(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello world " * 100)
        original_content = fi.read()
        compressed = fi.compress()
        assert compressed.is_compressed
        assert compressed.exists()
        assert not fi.exists()
        decompressed = compressed.decompress()
        assert decompressed.read() == original_content
        assert not compressed.exists()

    def test_compress_already_compressed_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello")
        compressed = fi.compress()
        with pytest.raises(FileError):
            compressed.compress()

    def test_write_read_compressed(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.gz"))
        fi.write("compressed content")
        assert fi.read() == "compressed content"

    def test_decompress_not_compressed_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("plain")
        with pytest.raises(FileError):
            fi.decompress()

    def test_compress_encrypted_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("data")
        key = Cipher.generate_key()
        enc = fi.encrypt(key)
        with pytest.raises(FileError):
            enc.compress()

    def test_decompress_encrypted_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("data")
        compressed = fi.compress()
        key = Cipher.generate_key()
        enc = compressed.encrypt(key)
        with pytest.raises(FileError):
            enc.decompress()

    def test_compress_keep_original(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello")
        compressed = fi.compress(delete_original=False)
        assert compressed.exists()
        assert fi.exists()

    def test_decompress_bz2(self, tmp_path):
        import bz2

        fi = File(str(tmp_path / "test.txt.bz2"))
        content = b"hello world" * 50
        fi.folder.touch()
        with bz2.open(fi, "wb") as f:
            f.write(content)
        decompressed = fi.decompress()
        assert decompressed.read() == content.decode()

    def test_decompress_xz(self, tmp_path):
        import lzma

        fi = File(str(tmp_path / "test.txt.xz"))
        content = b"hello world" * 50
        fi.folder.touch()
        with lzma.open(fi, "wb") as f:
            f.write(content)
        decompressed = fi.decompress()
        assert decompressed.read() == content.decode()

    def test_decompress_under_folder_with_compression_ext_in_name(
        self, tmp_path
    ):
        folder = tmp_path / "data.gz.backup"
        folder.mkdir()
        fi = File(str(folder / "test.txt.gz"))
        fi.write("hello")
        decompressed = fi.decompress()
        assert str(decompressed) == str(folder / "test.txt")
        assert decompressed.read() == "hello"


class TestFileEncryption:
    def test_encrypt_decrypt(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("secret data")
        key = Cipher.generate_key()
        encrypted = fi.encrypt(key)
        assert encrypted.is_encrypted
        assert encrypted.extension == "mjc"
        assert not fi.exists()
        decrypted = encrypted.decrypt(key)
        assert decrypted.read() == "secret data"

    def test_encrypt_decrypt_with_master_key(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("master secret")
        master = MasterKey.generate()
        encrypted = fi.encrypt(master)
        assert encrypted.extension == "mjc"
        assert encrypted.decrypt(master).read() == "master secret"

    def test_encrypt_already_encrypted_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("data")
        key = Cipher.generate_key()
        enc = fi.encrypt(key)
        with pytest.raises(FileError):
            enc.encrypt(key)

    def test_write_read_encrypted(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.mjc"))
        key = Cipher.generate_key()
        fi.write("secret", key=key)
        assert fi.read(key=key) == "secret"

    def test_write_read_encrypted_with_password(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.mjc"))
        fi.write("secret", password="mypass")
        assert fi.read(password="mypass") == "secret"

    def test_write_read_encrypted_with_master_key(self, tmp_path):
        fi = File(str(tmp_path / "data.json.mjc"))
        master = MasterKey.generate()
        fi.write_json({"a": 1}, key=master)
        assert fi.read_json(key=master) == {"a": 1}

    def test_write_read_compressed_encrypted(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.gz.mjc"))
        key = Cipher.generate_key()
        fi.write("secret compressed", key=key)
        assert fi.read(key=key) == "secret compressed"

    def test_decrypt_not_encrypted_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("plain")
        key = Cipher.generate_key()
        with pytest.raises(FileError):
            fi.decrypt(key)

    def test_encrypt_keep_original(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("data")
        key = Cipher.generate_key()
        enc = fi.encrypt(key, delete_original=False)
        assert enc.exists()
        assert fi.exists()

    def test_encrypt_missing_key_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.mjc"))
        with pytest.raises(FileError):
            fi.write("data")

    def test_encrypt_both_key_and_password_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.mjc"))
        key = Cipher.generate_key()
        with pytest.raises(FileError):
            fi.write("data", key=key, password="pass")

    def test_crypt_key_alias_is_deprecated(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.mjc"))
        key = Cipher.generate_key()
        with pytest.warns(DeprecationWarning, match="crypt_key"):
            fi.write("aliased", crypt_key=key)
        with pytest.warns(DeprecationWarning, match="crypt_key"):
            assert fi.read(crypt_key=key) == "aliased"


class TestFileLegacyEncryption:
    def test_write_read_aes_warns_and_works(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.aes"))
        key = Crypt.generate_key()
        with pytest.warns(DeprecationWarning, match="deprecated"):
            fi.write("legacy secret", key=key)
        with pytest.warns(DeprecationWarning, match="deprecated"):
            assert fi.read(key=key) == "legacy secret"

    def test_read_aes_with_password(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.aes"))
        with pytest.warns(DeprecationWarning):
            fi.write("secret", password="mypass")
        with pytest.warns(DeprecationWarning):
            assert fi.read(password="mypass") == "secret"

    def test_decrypt_aes(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.aes"))
        key = Crypt.generate_key()
        with pytest.warns(DeprecationWarning):
            fi.write("old data", key=key)
        with pytest.warns(DeprecationWarning):
            decrypted = fi.decrypt(key)
        assert decrypted.read() == "old data"
        assert not decrypted.is_encrypted

    def test_decrypt_aes_with_master_key_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.aes"))
        key = Crypt.generate_key()
        with pytest.warns(DeprecationWarning):
            fi.write("old data", key=key)
        master = MasterKey.generate()
        with pytest.warns(DeprecationWarning):
            with pytest.raises(FileError, match="MasterKey"):
                fi.decrypt(master)

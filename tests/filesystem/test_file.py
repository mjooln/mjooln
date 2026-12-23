# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import File, Folder, Cipher, MasterKey
from mjooln.core import FileError


class TestFileCreation:
    def test_from_path_string(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        assert isinstance(fi, File)

    def test_existing_file_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        with pytest.raises(FileError, match="Already a File"):
            File(fi)

    def test_from_string_of_existing_file(self, tmp_path):
        fi1 = File(str(tmp_path / "test.txt"))
        assert File(str(fi1)) == fi1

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
        fi = File(str(tmp_path / "test.json.gz.mjc"))
        assert fi.extensions == ["json", "gz", "mjc"]

    def test_is_compressed(self, tmp_path):
        assert File(str(tmp_path / "test.txt.gz")).is_compressed
        assert not File(str(tmp_path / "test.txt")).is_compressed

    def test_is_encrypted(self, tmp_path):
        assert File(str(tmp_path / "test.txt.mjc")).is_encrypted
        assert not File(str(tmp_path / "test.txt")).is_encrypted

    def test_stub(self, tmp_path):
        fi = File(str(tmp_path / "myfile.json.gz.mjc"))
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


class TestFileNew:
    def test_new(self, tmp_path):
        fi = File.new(str(tmp_path), "notes", "md")
        assert fi.name == "notes.md"
        assert fi.folder == Folder(str(tmp_path))
        assert not fi.exists()

    def test_new_hidden_no_extensions(self, tmp_path):
        fi = File.new(str(tmp_path), "notes", hidden=True)
        assert fi.name == ".notes"
        assert fi.is_hidden
        assert fi.extensions == []

    def test_new_several_extensions(self, tmp_path):
        fi = File.new(str(tmp_path), "data", "json", "gz")
        assert fi.extensions == ["json", "gz"]

    @pytest.mark.parametrize(
        "stub, exts",
        [("", ()), ("a.b", ()), ("a/b", ()), ("a", ("",)), ("a", ("x.y",))],
    )
    def test_new_rejects_invalid_parts(self, tmp_path, stub, exts):
        with pytest.raises(FileError):
            File.new(str(tmp_path), stub, *exts)


@pytest.fixture
def src(tmp_path):
    fi = File(str(tmp_path / "test.txt"))
    fi.write("content")
    return fi


class TestFileMove:
    def test_move_to_full_path(self, tmp_path, src):
        moved = src.move(str(tmp_path / "dest" / "moved.txt"))
        assert moved.name == "moved.txt"
        assert moved.read() == "content"
        assert not src.exists()

    def test_move_to_file_object(self, tmp_path, src):
        moved = src.move(File(str(tmp_path / "other.txt")))
        assert moved.read() == "content"

    def test_move_folder_keyword(self, tmp_path, src):
        moved = src.move(folder=str(tmp_path / "dest"))
        assert moved.name == "test.txt"
        assert moved.folder == Folder(str(tmp_path / "dest"))

    def test_move_stub_only(self, src):
        moved = src.move(stub="renamed")
        assert moved.name == "renamed.txt"
        assert moved.folder == src.folder

    def test_move_extensions_replaces_all(self, tmp_path):
        fi = File(str(tmp_path / "data.json.gz"))
        fi.write("x")
        moved = fi.move(extensions=["md"])
        assert moved.name == "data.md"

    def test_move_extensions_empty_removes(self, src):
        moved = src.move(extensions=[])
        assert moved.name == "test"

    def test_move_hide_and_unhide(self, src):
        hidden = src.move(hidden=True)
        assert hidden.name == ".test.txt"
        shown = hidden.move(hidden=False)
        assert shown.name == "test.txt"

    def test_keywords_apply_on_top_of_target(self, tmp_path, src):
        moved = src.move(str(tmp_path / "a" / "x.txt"), stub="y")
        assert moved == File(str(tmp_path / "a" / "y.txt"))

    def test_move_to_itself_raises(self, src):
        with pytest.raises(FileError):
            src.move()

    def test_move_to_folder_path_raises(self, tmp_path, src):
        (tmp_path / "dest").mkdir()
        with pytest.raises(FileError, match="folder"):
            src.move(str(tmp_path / "dest"))
        assert src.exists()

    def test_move_nonexistent_raises(self, tmp_path):
        fi = File(str(tmp_path / "nope.txt"))
        with pytest.raises(FileError):
            fi.move(stub="other")

    def test_move_overwrite(self, tmp_path, src):
        existing = File(str(tmp_path / "other.txt"))
        existing.write("old content")
        with pytest.raises(FileError):
            src.move(existing)
        assert existing.read() == "old content"
        moved = src.move(existing, overwrite=True)
        assert moved.read() == "content"

    def test_move_returns_file(self, src):
        assert type(src.move(stub="x")) is File


class TestFileCopy:
    def test_copy(self, tmp_path, src):
        copied = src.copy(folder=str(tmp_path / "dest"))
        assert copied.read() == "content"
        assert src.exists()

    def test_copy_to_full_path(self, tmp_path, src):
        copied = src.copy(str(tmp_path / "dest" / "renamed.txt"))
        assert copied.name == "renamed.txt"
        assert copied.read() == "content"

    def test_copy_to_itself_raises(self, src):
        with pytest.raises(FileError):
            src.copy()

    def test_copy_overwrite(self, tmp_path, src):
        existing = File(str(tmp_path / "other.txt"))
        existing.write("old content")
        with pytest.raises(FileError):
            src.copy(existing)
        copied = src.copy(existing, overwrite=True)
        assert copied.read() == "content"
        assert src.exists()

    def test_copy_leaves_no_temp_file(self, tmp_path, src):
        src.copy(stub="copy")
        assert sorted(p.name for p in tmp_path.iterdir()) == [
            "copy.txt",
            "test.txt",
        ]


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


class TestCompressorToolForPath:
    def test_plain_compressed(self):
        from mjooln import Compressor

        assert Compressor.tool_for_path("data.txt.bz2") == "bz2"

    def test_compressed_and_encrypted(self):
        from mjooln import Compressor

        assert Compressor.tool_for_path("data.txt.xz.mjc") == "xz"

    def test_no_compression(self):
        from mjooln import Compressor

        assert Compressor.tool_for_path("data.txt.mjc") is None
        assert Compressor.tool_for_path("data.txt") is None


class TestFileCompression:
    @pytest.mark.parametrize("tool", ["gz", "bz2", "xz"])
    def test_compress_decompress(self, tmp_path, tool):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello world " * 100)
        original_content = fi.read()
        compressed = fi.compress(tool=tool, delete_original=True)
        assert compressed.name == f"test.txt.{tool}"
        assert compressed.is_compressed
        assert compressed.exists()
        assert not fi.exists()
        decompressed = compressed.decompress(delete_original=True)
        assert decompressed.read() == original_content
        assert not compressed.exists()

    def test_compress_already_compressed_raises(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello")
        compressed = fi.compress()
        with pytest.raises(FileError):
            compressed.compress()

    @pytest.mark.parametrize("tool", ["gz", "bz2", "xz"])
    def test_write_read_compressed(self, tmp_path, tool):
        fi = File(str(tmp_path / f"test.txt.{tool}"))
        fi.write("compressed content")
        assert fi.read() == "compressed content"

    def test_write_read_compressed_json(self, tmp_path):
        fi = File(str(tmp_path / "data.json.bz2"))
        fi.write_json({"a": 1})
        assert fi.read_json() == {"a": 1}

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

    def test_compress_keeps_original_by_default(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("hello")
        compressed = fi.compress()
        assert compressed.exists()
        assert fi.read() == "hello"

    def test_decompress_keeps_original_by_default(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.gz"))
        fi.write("hello")
        out = fi.decompress()
        assert out.read() == "hello"
        assert fi.exists()

    @pytest.mark.parametrize("verb", ["compress", "decompress"])
    def test_existing_output_raises_and_is_kept(self, tmp_path, verb):
        plain = File(str(tmp_path / "test.txt"))
        plain.write("plain")
        packed = File(str(tmp_path / "test.txt.gz"))
        packed.write("packed")
        source, target = (
            (plain, packed) if verb == "compress" else (packed, plain)
        )
        before = target.read()
        with pytest.raises(FileError, match="overwrite=True"):
            getattr(source, verb)()
        assert target.read() == before
        assert source.exists()

    @pytest.mark.parametrize("verb", ["compress", "decompress"])
    def test_overwrite_replaces_output(self, tmp_path, verb):
        plain = File(str(tmp_path / "test.txt"))
        plain.write("plain")
        packed = File(str(tmp_path / "test.txt.gz"))
        packed.write("packed")
        source = plain if verb == "compress" else packed
        out = getattr(source, verb)(overwrite=True)
        assert out.read() == ("plain" if verb == "compress" else "packed")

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
        encrypted = fi.encrypt(key, delete_original=True)
        assert encrypted.is_encrypted
        assert encrypted.extension == "mjc"
        assert not fi.exists()
        decrypted = encrypted.decrypt(key, delete_original=True)
        assert decrypted.read() == "secret data"
        assert not encrypted.exists()

    def test_encrypt_decrypt_keep_originals_by_default(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("secret data")
        key = Cipher.generate_key()
        encrypted = fi.encrypt(key)
        assert fi.exists()
        with pytest.raises(FileError, match="overwrite=True"):
            encrypted.decrypt(key)
        assert encrypted.decrypt(key, overwrite=True).read() == "secret data"
        assert encrypted.exists()

    def test_encrypt_decrypt_with_master_key(self, tmp_path):
        fi = File(str(tmp_path / "test.txt"))
        fi.write("master secret")
        master = MasterKey.generate()
        encrypted = fi.encrypt(master, delete_original=True)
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

    @pytest.mark.parametrize("tool", ["gz", "bz2", "xz"])
    def test_write_read_compressed_encrypted_all_tools(self, tmp_path, tool):
        fi = File(str(tmp_path / f"test.txt.{tool}.mjc"))
        key = Cipher.generate_key()
        fi.write("secret compressed", key=key)
        assert fi.read(key=key) == "secret compressed"

    def test_write_read_compressed_encrypted_with_password(self, tmp_path):
        fi = File(str(tmp_path / "test.txt.bz2.mjc"))
        fi.write("secret compressed", password="mypass")
        assert fi.read(password="mypass") == "secret compressed"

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

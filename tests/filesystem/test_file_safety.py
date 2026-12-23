# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Symlinks, temp files and permissions in File and Folder writes
(security review F1, F2, F4, F7)."""

import os
import stat
import tempfile

import pytest

from mjooln import File, Folder
from mjooln.core import FileError
from mjooln.encryption import Cipher

KEY = Cipher.generate_key()


def mode(path) -> int:
    return stat.S_IMODE(os.lstat(str(path)).st_mode)


@pytest.fixture
def shared(tmp_path):
    folder = tmp_path / "shared"
    folder.mkdir()
    return folder


@pytest.fixture
def private(tmp_path):
    folder = tmp_path / "private"
    folder.mkdir()
    return folder


class TestEncryptDecryptLinks:
    def test_decrypt_refuses_symlinked_source(self, shared, private):
        secret = File(str(private / "secret.txt"))
        secret.write("TOP SECRET")
        encrypted = secret.encrypt(KEY)
        link = shared / "leak.txt.mjc"
        link.symlink_to(str(encrypted))

        with pytest.raises(FileError, match="symbolic link"):
            File(str(link)).decrypt(KEY)

        assert not (shared / "leak.txt").exists()
        assert encrypted.exists()

    def test_encrypt_refuses_symlinked_source(self, shared, private):
        key_file = private / "id_key"
        key_file.write_text("private key")
        link = shared / "x.txt"
        link.symlink_to(str(key_file))

        with pytest.raises(FileError, match="symbolic link"):
            File(str(link)).encrypt(KEY)

        assert not (shared / "x.txt.mjc").exists()
        assert key_file.read_text() == "private key"

    def test_decrypt_does_not_write_through_link_at_target(
        self, shared, private
    ):
        important = private / "important"
        important.write_text("keep me")
        plain = File(str(shared / "note"))
        plain.write("hello")
        encrypted = plain.encrypt(KEY, delete_original=True)
        (shared / "note").symlink_to(str(important))

        with pytest.raises(FileError, match="exists"):
            encrypted.decrypt(KEY)
        decrypted = encrypted.decrypt(KEY, overwrite=True)

        assert important.read_text() == "keep me"
        assert not os.path.islink(decrypted)
        assert decrypted.read() == "hello"

    def test_encrypt_does_not_write_through_link_at_target(
        self, shared, private
    ):
        important = private / "important"
        important.write_text("keep me")
        plain = File(str(shared / "x.txt"))
        plain.write("hello")
        (shared / "x.txt.mjc").symlink_to(str(important))

        with pytest.raises(FileError, match="exists"):
            plain.encrypt(KEY)
        encrypted = plain.encrypt(KEY, overwrite=True)

        assert important.read_text() == "keep me"
        assert not os.path.islink(encrypted)

    @pytest.mark.parametrize("verb", ["compress", "decompress"])
    def test_compression_refuses_symlinked_source(self, shared, private, verb):
        name = "data.txt" if verb == "compress" else "data.txt.gz"
        target = File(str(private / "data.txt"))
        target.write("x")
        if verb == "decompress":
            target = target.compress()
        link = shared / name
        link.symlink_to(str(target))
        with pytest.raises(FileError, match="symbolic link"):
            getattr(File(str(link)), verb)()

    def test_decompress_does_not_write_through_link_at_target(
        self, shared, private
    ):
        important = private / "important"
        important.write_text("keep me")
        plain = File(str(shared / "x.txt"))
        plain.write("hello")
        compressed = plain.compress(delete_original=True)
        (shared / "x.txt").symlink_to(str(important))

        with pytest.raises(FileError, match="exists"):
            compressed.decompress()
        out = compressed.decompress(overwrite=True)

        assert important.read_text() == "keep me"
        assert out.read() == "hello"

    def test_folder_skips_symlinked_files(self, shared, private, caplog):
        outside = private / "secret.txt"
        outside.write_text("secret")
        (shared / "a.txt").write_text("a")
        (shared / "link.txt").symlink_to(str(outside))

        encrypted = Folder(str(shared)).encrypt(KEY)

        assert [f.name for f in encrypted] == ["a.txt.mjc"]
        assert os.path.islink(shared / "link.txt")
        assert outside.read_text() == "secret"
        assert "symbolic link" in caplog.text

        decrypted = Folder(str(shared)).decrypt(KEY)
        assert [f.name for f in decrypted] == ["a.txt"]


class TestPermissions:
    def test_decrypt_keeps_owner_only_mode(self, tmp_path):
        fi = File(str(tmp_path / "s.txt"))
        fi.write("secret")
        os.chmod(fi, 0o600)
        decrypted = fi.encrypt(KEY, delete_original=True).decrypt(KEY)
        assert mode(decrypted) == 0o600

    def test_copy_keeps_source_mode(self, tmp_path):
        fi = File(str(tmp_path / "a.txt"))
        fi.write("x")
        os.chmod(fi, 0o640)
        assert mode(fi.copy(stub="b")) == 0o640

    def test_compress_keeps_source_mode(self, tmp_path):
        fi = File(str(tmp_path / "a.txt"))
        fi.write("x")
        os.chmod(fi, 0o600)
        assert mode(fi.compress()) == 0o600


class TestTempFiles:
    def test_copy_uses_unpredictable_temp_name(self, tmp_path, monkeypatch):
        names = []
        real = tempfile.mkstemp

        def spy(*args, **kwargs):
            fd, path = real(*args, **kwargs)
            names.append(os.path.basename(path))
            return fd, path

        monkeypatch.setattr(tempfile, "mkstemp", spy)
        fi = File(str(tmp_path / "a.txt"))
        fi.write("x")
        fi.copy(stub="b")
        fi.copy(stub="c")

        assert len(names) == 2
        assert all(n.startswith(".") and n.endswith(".tmp") for n in names)
        assert str(os.getpid()) not in names[0]
        assert names[0] != names[1]

    def test_planted_old_style_temp_link_is_ignored(self, tmp_path, private):
        captured = private / "captured"
        dst = tmp_path / "dst"
        dst.mkdir()
        (dst / f".d.bin.{os.getpid()}.tmp").symlink_to(str(captured))
        src = File(str(tmp_path / "d.bin"))
        src.write(b"payload", mode="wb")

        out = src.copy(folder=str(dst))

        assert not captured.exists()
        assert not os.path.islink(out)
        assert out.read(mode="rb") == b"payload"

    def test_copy_replaces_link_at_target_without_following(
        self, tmp_path, private
    ):
        important = private / "important"
        important.write_text("keep me")
        dst = tmp_path / "dst"
        dst.mkdir()
        (dst / "a.txt").symlink_to(str(important))
        src = File(str(tmp_path / "a.txt"))
        src.write("new")

        out = src.copy(folder=str(dst), overwrite=True)

        assert important.read_text() == "keep me"
        assert not os.path.islink(out)
        assert out.read() == "new"

    def test_failed_write_leaves_no_temp_file(self, tmp_path):
        target = File(str(tmp_path / "a.txt"))

        def boom(out):
            out.write(b"partial")
            raise OSError("disk full")

        with pytest.raises(OSError, match="disk full"):
            target._replace_with(boom)
        assert os.listdir(str(tmp_path)) == []


class TestDecryptName:
    def test_mjc_in_folder_name_is_kept(self, tmp_path):
        folder = tmp_path / "backup.mjc"
        folder.mkdir()
        fi = File(str(folder / "a.txt"))
        fi.write("x")
        decrypted = fi.encrypt(KEY, delete_original=True).decrypt(KEY)
        assert str(decrypted) == str(folder / "a.txt")
        assert decrypted.read() == "x"

    def test_only_trailing_mjc_is_removed(self, tmp_path):
        fi = File(str(tmp_path / "doc.mjcx"))
        fi.write("x")
        decrypted = fi.encrypt(KEY, delete_original=True).decrypt(KEY)
        assert decrypted.name == "doc.mjcx"

    def test_is_encrypted_needs_trailing_mjc(self, tmp_path):
        assert File(str(tmp_path / "x.txt.mjc")).is_encrypted
        assert File(str(tmp_path / "x.gz.mjc")).is_encrypted
        assert not File(str(tmp_path / "x.mjc.gz")).is_encrypted
        assert not File(str(tmp_path / "x.txt")).is_encrypted


class TestCopyMoveLinks:
    """Security review F12: copy and move refuse a symlinked source."""

    @pytest.fixture
    def planted(self, shared, private):
        important = private / "important"
        important.write_text("original")
        link = shared / "planted.txt"
        link.symlink_to(str(important))
        return File(str(link))

    def test_copy_refuses_link(self, planted, tmp_path):
        with pytest.raises(FileError, match="symbolic link"):
            planted.copy(folder=str(tmp_path / "out"))
        assert not (tmp_path / "out").exists()

    def test_move_refuses_link(self, planted, tmp_path):
        with pytest.raises(FileError, match="symbolic link"):
            planted.move(folder=str(tmp_path / "out"))
        assert os.path.islink(planted)

    def test_store_add_refuses_link(self, planted, tmp_path, monkeypatch):
        from mjooln import Atom, Store
        from mjooln.core import StoreError, settings

        monkeypatch.setattr(settings, "HOME", str(tmp_path / "home"))
        store_folder = Folder(str(tmp_path / "store"))
        store_folder.create()
        store = Store.create(store_folder)
        with pytest.raises(StoreError, match="symbolic link"):
            store.add(planted, Atom("p"))
        assert list(store) == []


class TestNoFollowOpen:
    """Security review F14: the source is opened without following a
    link, so swapping it for a link after the check does not help."""

    @pytest.mark.parametrize("verb", ["encrypt", "compress", "copy"])
    def test_swap_after_check_is_refused(
        self, shared, private, monkeypatch, verb
    ):
        if not hasattr(os, "O_NOFOLLOW"):
            pytest.skip("platform has no O_NOFOLLOW")
        secret = private / "secret"
        secret.write_text("secret")
        fi = File(str(shared / "x.txt"))
        fi.write("harmless")

        def swap(self, action):
            # Pass the check, then swap the file for a link.
            os.unlink(fi)
            os.symlink(str(secret), fi)

        monkeypatch.setattr(File, "_refuse_link", swap)
        args = (KEY,) if verb == "encrypt" else ()
        kwargs = {"stub": "y"} if verb == "copy" else {}
        with pytest.raises(FileError, match="symbolic link"):
            getattr(fi, verb)(*args, **kwargs)


def _competitor(monkeypatch, content: str):
    """After the existence check in copy/move, another writer creates the
    target: simulates two writers racing for the same name."""
    original = File._prepare_target

    def racing(self, new_file, overwrite):
        original(self, new_file, overwrite)
        with open(new_file, "w") as f:
            f.write(content)

    monkeypatch.setattr(File, "_prepare_target", racing)


class TestExclusiveCreate:
    @pytest.mark.parametrize("verb", ["copy", "move"])
    def test_racing_writer_wins_and_is_kept(self, tmp_path, monkeypatch, verb):
        src = File(str(tmp_path / "a.txt"))
        src.write("mine")
        target = tmp_path / "out" / "a.txt"
        _competitor(monkeypatch, "theirs")
        with pytest.raises(FileError, match="exists"):
            getattr(src, verb)(str(target))
        assert target.read_text() == "theirs"
        assert src.read() == "mine"
        assert sorted(os.listdir(target.parent)) == ["a.txt"]

    def test_existing_dangling_link_is_not_replaced(self, tmp_path):
        dst = tmp_path / "dst"
        dst.mkdir()
        (dst / "a.txt").symlink_to(str(tmp_path / "missing"))
        src = File(str(tmp_path / "a.txt"))
        src.write("new")
        with pytest.raises(FileError, match="exists"):
            src.copy(folder=str(dst))
        assert os.path.islink(dst / "a.txt")

    def test_falls_back_without_hard_links(self, tmp_path, monkeypatch):
        def no_link(*args, **kwargs):
            raise PermissionError(1, "Operation not permitted")

        monkeypatch.setattr(os, "link", no_link)
        src = File(str(tmp_path / "a.txt"))
        src.write("mine")
        out = src.copy(str(tmp_path / "out" / "a.txt"))
        assert out.read() == "mine"
        with pytest.raises(FileError, match="exists"):
            src.copy(str(out))
        moved = src.move(str(tmp_path / "out" / "b.txt"))
        assert moved.read() == "mine" and not src.exists()
        assert sorted(os.listdir(tmp_path / "out")) == ["a.txt", "b.txt"]


class TestWriteModes:
    @pytest.mark.parametrize("tool", ["gz", "bz2", "xz"])
    def test_compressed_append_keeps_earlier_content(self, tmp_path, tool):
        fi = File(str(tmp_path / f"log.txt.{tool}"))
        fi.write("one\n")
        fi.write("two\n", mode="a")
        assert fi.read() == "one\ntwo\n"

    @pytest.mark.parametrize("tool", ["gz", "bz2", "xz"])
    def test_compressed_write_replaces(self, tmp_path, tool):
        fi = File(str(tmp_path / f"log.txt.{tool}"))
        fi.write("one\n")
        fi.write("two\n")
        assert fi.read() == "two\n"

    def test_encrypted_append_raises_and_keeps_content(self, tmp_path):
        key = Cipher.generate_key()
        fi = File(str(tmp_path / "secret.txt.mjc"))
        fi.write("one", key=key)
        with pytest.raises(FileError, match="append"):
            fi.write("two", mode="a", key=key)
        assert fi.read(key=key) == "one"


class TestInterruptedCompression:
    def test_failure_keeps_original_and_leaves_nothing(
        self, tmp_path, monkeypatch
    ):
        fi = File(str(tmp_path / "a.txt"))
        fi.write("keep me")

        def boom(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr("shutil.copyfileobj", boom)
        with pytest.raises(OSError, match="disk full"):
            fi.compress(delete_original=True)
        monkeypatch.undo()
        assert fi.read() == "keep me"
        assert os.listdir(str(tmp_path)) == ["a.txt"]

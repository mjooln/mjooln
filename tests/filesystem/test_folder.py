# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os

import pytest

from mjooln import Folder, File
from mjooln.core import FolderError


class TestFolderCreation:
    def test_from_string(self, tmp_path):
        fo = Folder(str(tmp_path))
        assert isinstance(fo, Folder)
        assert fo.exists()

    def test_repr(self, tmp_path):
        fo = Folder(str(tmp_path))
        assert repr(fo) == f"Folder('{fo}')"

    def test_home(self):
        fo = Folder.home()
        assert fo.exists()
        assert str(fo) == os.path.expanduser("~")

    def test_current(self):
        fo = Folder()
        assert str(fo) == os.getcwd()

    def test_temp(self):
        fo = Folder.temp()
        assert fo.exists()
        fo.remove()
        assert not fo.exists()

    def test_temp_context(self):
        with Folder.temp_context() as fo:
            assert fo.exists()
            path_str = str(fo)
        assert not os.path.exists(path_str)


class TestFolderOperators:
    def test_truediv_string(self, tmp_path):
        fo = Folder(str(tmp_path))
        child = fo / "sub"
        assert isinstance(child, Folder)
        assert str(child) == os.path.join(str(fo), "sub")

    def test_folder_creates_file(self, tmp_path):
        fo = Folder(str(tmp_path))
        fi = fo.file("test.txt")
        assert isinstance(fi, File)

    def test_folder_method_creates_folder(self, tmp_path):
        fo = Folder(str(tmp_path))
        sub = fo.folder("sub")
        assert isinstance(sub, Folder)
        assert str(sub) == os.path.join(str(fo), "sub")

    def test_relative_to_descendant(self, tmp_path):
        parent = Folder(str(tmp_path))
        child = parent / "a" / "b"
        assert child.relative_to(parent) == "a/b"

    def test_relative_to_identical_returns_empty(self, tmp_path):
        fo = Folder(str(tmp_path))
        assert fo.relative_to(fo) == ""

    def test_relative_to_sibling_with_shared_prefix_raises(self, tmp_path):
        a = Folder(str(tmp_path / "a"))
        b = Folder(str(tmp_path / "ab"))
        with pytest.raises(FolderError):
            b.relative_to(a)

    def test_relative_to_unrelated_raises(self, tmp_path):
        a = Folder(str(tmp_path / "a"))
        b = Folder(str(tmp_path / "b"))
        with pytest.raises(FolderError):
            a.relative_to(b)


class TestFolderCreateRemove:
    def test_create_and_remove(self, tmp_path):
        fo = Folder(str(tmp_path / "new_dir"))
        assert not fo.exists()
        fo.create()
        assert fo.exists()
        fo.remove()
        assert not fo.exists()

    def test_touch_idempotent(self, tmp_path):
        fo = Folder(str(tmp_path / "new_dir"))
        fo.touch()
        fo.touch()  # should not raise
        assert fo.exists()
        fo.remove()

    def test_untouch(self, tmp_path):
        fo = Folder(str(tmp_path / "new_dir"))
        fo.touch()
        fo.untouch()
        assert not fo.exists()

    def test_untouch_nonexistent_is_ok(self, tmp_path):
        fo = Folder(str(tmp_path / "nonexistent"))
        fo.untouch()  # should not raise

    def test_remove_nonexistent_raises(self, tmp_path):
        fo = Folder(str(tmp_path / "nonexistent"))
        with pytest.raises(FolderError):
            fo.remove()


class TestFolderContents:
    def test_is_empty(self, tmp_path):
        fo = Folder(str(tmp_path))
        assert fo.is_empty()

    def test_is_empty_false_with_hidden_files(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / ".hidden.txt").write_text("h")
        assert not fo.is_empty()

    def test_is_empty_false_with_hidden_folders(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / ".hidden_dir").mkdir()
        assert not fo.is_empty()

    def test_empty_clears_contents(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "a.txt").write_text("hi")
        (tmp_path / "subdir").mkdir()
        assert not fo.is_empty()
        fo.empty()
        assert fo.is_empty()

    def test_list_files(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "a.txt").write_text("a")
        (tmp_path / "b.txt").write_text("b")
        (tmp_path / "sub").mkdir()
        files = fo.list_files()
        assert len(files) == 2
        assert all(isinstance(f, File) for f in files)

    def test_list_folders(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "sub1").mkdir()
        (tmp_path / "sub2").mkdir()
        (tmp_path / "a.txt").write_text("a")
        folders = fo.list_folders()
        assert len(folders) == 2
        assert all(isinstance(f, Folder) for f in folders)


class TestFolderProperties:
    def test_parent(self, tmp_path):
        fo = Folder(str(tmp_path / "child"))
        assert isinstance(fo.parent, Folder)
        assert str(fo.parent) == str(tmp_path)

    def test_is_hidden(self, tmp_path):
        fo = Folder(str(tmp_path / ".hidden"))
        assert fo.is_hidden
        fo2 = Folder(str(tmp_path / "visible"))
        assert not fo2.is_hidden

    def test_siblings(self, tmp_path):
        (tmp_path / "a").mkdir()
        (tmp_path / "b").mkdir()
        (tmp_path / "c").mkdir()
        fo = Folder(str(tmp_path / "a"))
        sibs = fo.siblings()
        names = {s.name for s in sibs}
        assert "b" in names
        assert "c" in names
        assert "a" not in names


class TestFolderAppend:
    def test_append_string(self, tmp_path):
        fo = Folder(str(tmp_path))
        child = fo.append("a", "b")
        assert str(child).endswith("a/b")

    def test_append_list(self, tmp_path):
        fo = Folder(str(tmp_path))
        child = fo.append(["a", "b"])
        assert str(child).endswith("a/b")


class TestFolderWalkGenerators:
    def test_files_generator(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "a.txt").write_text("a")
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "b.txt").write_text("b")
        assert fo.count(files=True, folders=False) == 2

    def test_folders_generator(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "sub1").mkdir()
        (tmp_path / "sub1" / "sub2").mkdir()
        assert fo.count(files=False, folders=True) == 2

    def test_list_recursive(self, tmp_path):
        fo = Folder(str(tmp_path))
        sub = tmp_path / "sub"
        sub.mkdir()
        (tmp_path / "a.txt").write_text("a")
        (sub / "b.txt").write_text("b")
        files = fo.list_files("*.txt", recursive=True)
        assert len(files) == 2

    def test_list_hidden_pattern(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "visible.txt").write_text("v")
        (tmp_path / ".hidden.txt").write_text("h")
        hidden = fo.list_files(".*")
        assert len(hidden) == 1
        assert hidden[0].name == ".hidden.txt"


class TestFolderCountHidden:
    def test_count_excludes_hidden_by_default(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "visible.txt").write_text("v")
        (tmp_path / ".hidden.txt").write_text("h")
        assert fo.count(files=True, folders=False) == 1

    def test_count_includes_hidden(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "visible.txt").write_text("v")
        (tmp_path / ".hidden.txt").write_text("h")
        assert fo.count(files=True, folders=False, include_hidden=True) == 2


class TestFolderRemoveEmptyFolders:
    def test_remove_empty_subfolders(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "empty1").mkdir()
        (tmp_path / "empty2").mkdir()
        notempty = tmp_path / "notempty"
        notempty.mkdir()
        (notempty / "file.txt").write_text("keep")
        fo.remove_empty_folders()
        assert not (tmp_path / "empty1").exists()
        assert not (tmp_path / "empty2").exists()
        assert notempty.exists()

    def test_remove_nested_empty(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "a" / "b" / "c").mkdir(parents=True)
        fo.remove_empty_folders()
        # Deepest empty dirs removed (walk is top-down, so single pass
        # removes leaf empties)
        assert not (tmp_path / "a" / "b" / "c").exists()


class TestFolderDiskUsage:
    def test_disk_usage(self, tmp_path):
        fo = Folder(str(tmp_path))
        (tmp_path / "a.txt").write_text("hello")
        assert fo.disk_usage() > 0

    def test_disk_usage_nonexistent_raises(self, tmp_path):
        fo = Folder(str(tmp_path / "nope"))
        with pytest.raises(FolderError):
            fo.disk_usage()


class TestFolderEncryption:
    @pytest.fixture
    def tree(self, tmp_path):
        """Folder with nested files, a hidden file and a hidden folder."""
        fo = Folder(str(tmp_path / "data"))
        fo.file("a.txt").write("alpha")
        sub = fo / "sub"
        sub.touch()
        sub.file("b.txt").write("beta")
        fo.file(".hidden.txt").write("hidden")
        git = fo / ".git"
        git.touch()
        git.file("config").write("git stuff")
        return fo

    def test_encrypt_decrypt_roundtrip(self, tree):
        from mjooln import Cipher

        key = Cipher.generate_key()
        encrypted = tree.encrypt(key)
        assert len(encrypted) == 2
        assert all(fi.extension == "mjc" for fi in encrypted)
        assert not tree.file("a.txt").exists()
        decrypted = tree.decrypt(key)
        assert len(decrypted) == 2
        assert tree.file("a.txt").read() == "alpha"
        assert (tree / "sub").file("b.txt").read() == "beta"

    def test_encrypt_skips_hidden(self, tree):
        from mjooln import Cipher

        key = Cipher.generate_key()
        tree.encrypt(key)
        assert tree.file(".hidden.txt").read() == "hidden"
        assert (tree / ".git").file("config").read() == "git stuff"

    def test_encrypt_skips_already_encrypted(self, tree):
        from mjooln import Cipher

        key = Cipher.generate_key()
        first = tree.encrypt(key)
        assert len(first) == 2
        second = tree.encrypt(key)
        assert second == []

    def test_encrypt_with_master_key(self, tree):
        from mjooln import MasterKey

        master = MasterKey.generate()
        tree.encrypt(master)
        tree.decrypt(master)
        assert tree.file("a.txt").read() == "alpha"

    def test_encrypt_nonexistent_raises(self, tmp_path):
        from mjooln import Cipher

        fo = Folder(str(tmp_path / "nope"))
        with pytest.raises(FolderError):
            fo.encrypt(Cipher.generate_key())

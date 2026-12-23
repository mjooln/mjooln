# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
import shutil
import threading
from datetime import datetime, timedelta, timezone

import pytest

from mjooln import Atom, AtomFile, Store, File, Folder
from mjooln.core import AtomError, StoreError, FileError

from tests.filesystem.test_file_safety import _competitor

T = datetime(2026, 12, 31, 23, 59, 58, 123456, tzinfo=timezone.utc)


@pytest.fixture
def store(folder):
    return Store.create(folder)


@pytest.fixture
def out(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    return Folder(str(out))


def rel(store, file):
    return os.path.relpath(str(file), str(store.folder))


class TestLayout:
    @pytest.mark.parametrize(
        "depth, time_parts",
        [
            ("year", "2026"),
            ("month", "2026/12"),
            ("day", "2026/12/31"),
            ("hour", "2026/12/31/23"),
            ("minute", "2026/12/31/23/59"),
            ("second", "2026/12/31/23/59/58"),
        ],
    )
    def test_depths(self, folder, src, depth, time_parts):
        store = Store.create(folder, depth=depth)
        atom = Atom("house__kitchen__temp", time=T)
        stored = store.add(src("a.json", "{}"), atom)

        assert rel(store, stored) == (
            f"{time_parts}/house/kitchen/temp/{atom}.json"
        )

    def test_time_is_utc(self, store, src):
        plus2 = datetime(2027, 1, 1, 1, 30, tzinfo=timezone(timedelta(hours=2)))
        stored = store.add(src("a.txt"), Atom("a", time=plus2))
        assert rel(store, stored).startswith("2026/12/31/a/")

    def test_extensions_kept(self, store, src):
        stored = store.add(src("a.tar.gz", "x"), Atom("a", time=T))
        assert stored.extensions == ["tar", "gz"]

    def test_no_extension(self, store, src):
        atom = Atom("a", time=T)
        stored = store.add(src("a"), atom)
        assert stored.name == str(atom)
        assert store.exists(atom)

    def test_hidden_source_is_stored_visible(self, store, src):
        stored = store.add(src(".a.txt", "x"), Atom("a", time=T))
        assert not stored.is_hidden


class TestAdd:
    def test_copy_keeps_source(self, store, src):
        source = src("a.txt", "hello")
        stored = store.add(source, Atom("a", time=T))

        assert isinstance(stored, AtomFile)
        assert source.exists()
        assert stored.read() == "hello"

    def test_move_removes_source(self, store, src):
        source = src("a.txt", "hello")
        stored = store.add(source, Atom("a", time=T), move=True)

        assert not source.exists()
        assert stored.read() == "hello"

    def test_accepts_path_string(self, store, src):
        stored = store.add(str(src("a.txt", "x")), Atom("a", time=T))
        assert stored.exists()

    def test_atom_from_file_stub(self, store, src):
        atom = Atom("a__b", time=T)
        stored = store.add(src(f"{atom}.md", "x"))
        assert stored.atom == atom
        assert store.exists(atom)

    def test_atom_argument_wins_over_stub(self, store, src):
        stub_atom = Atom("a", time=T)
        atom = Atom("b", time=T)
        stored = store.add(src(f"{stub_atom}.md"), atom)
        assert stored.atom == atom
        assert not store.exists(stub_atom)

    def test_way_string_raises(self, store, src):
        with pytest.raises(AtomError, match="Not an atom"):
            store.add(src("a.txt"), "notes__daily")

    def test_no_atom_raises(self, store, src):
        with pytest.raises(StoreError, match="not an atom"):
            store.add(src("plain.txt"))

    def test_missing_file_raises(self, store, tmp_path):
        with pytest.raises(StoreError, match="Not a file"):
            store.add(str(tmp_path / "nope.txt"), "a")

    def test_folder_raises(self, store, tmp_path):
        with pytest.raises(StoreError, match="Not a file"):
            store.add(str(tmp_path), "a")

    @pytest.mark.parametrize(
        "parts", [("x.txt",), ("2026", "x.txt"), (".atom", "x.txt")]
    )
    def test_source_inside_store_raises(self, store, parts):
        path = os.path.join(str(store.folder), *parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        File(path).write("x")
        with pytest.raises(StoreError, match="inside the store"):
            store.add(path, Atom("a", time=T))
        with pytest.raises(StoreError, match="inside the store"):
            store.add(path, Atom("a", time=T), move=True)
        assert os.path.exists(path)
        assert list(store) == []

    def test_stored_file_cannot_be_added_again(self, store, src):
        stored = store.add(src("a.txt"), Atom("a", time=T))
        with pytest.raises(StoreError, match="inside the store"):
            store.add(stored, Atom("b", time=T))

    def test_source_linked_from_store_raises(self, store, tmp_path):
        inside = store.folder.file("x.txt")
        inside.write("x")
        link = tmp_path / "link.txt"
        link.symlink_to(str(inside))
        with pytest.raises(StoreError, match="symbolic link"):
            store.add(str(link), Atom("a", time=T))

    def test_existing_atom_raises(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "1"), atom)
        with pytest.raises(StoreError, match="Already stored"):
            store.add(src("b.txt", "2"), atom)

    def test_identical_retry_warns_and_succeeds(self, store, src, caplog):
        atom = Atom("a", time=T)
        first = store.add(src("a.txt", "same"), atom)
        source = src("b.txt", "same")
        with caplog.at_level("WARNING"):
            again = store.add(source, atom)
        assert again == first and again.read() == "same"
        assert "identical" in caplog.text
        assert source.exists()

    def test_identical_retry_with_move_keeps_source(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "same"), atom)
        source = src("b.txt", "same")
        store.add(source, atom, move=True)
        assert source.exists()

    @pytest.mark.parametrize("move", [False, True])
    def test_racing_writer_different_bytes(self, store, src, monkeypatch, move):
        atom = Atom("a", time=T)
        source = src("a.txt", "mine")
        _competitor(monkeypatch, "theirs")
        with pytest.raises(StoreError, match="Already stored"):
            store.add(source, atom, move=move)
        assert store._files(atom)[0].read() == "theirs"
        assert source.read() == "mine"

    @pytest.mark.parametrize("move", [False, True])
    def test_racing_writer_same_bytes(
        self, store, src, monkeypatch, caplog, move
    ):
        atom = Atom("a", time=T)
        source = src("a.txt", "same")
        _competitor(monkeypatch, "same")
        with caplog.at_level("WARNING"):
            stored = store.add(source, atom, move=move)
        assert stored.read() == "same"
        assert "identical" in caplog.text
        assert source.exists()

    def test_concurrent_writers_exactly_one_wins(self, store, src):
        atom = Atom("a", time=T)
        sources = [src(f"{i}.txt", f"content {i}") for i in range(8)]
        barrier = threading.Barrier(len(sources))
        results: list = []

        def add(source):
            barrier.wait()
            try:
                results.append(store.add(source, atom))
            except StoreError as e:
                results.append(e)

        threads = [threading.Thread(target=add, args=(s,)) for s in sources]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        won = [r for r in results if not isinstance(r, Exception)]
        assert len(won) == 1
        assert [f.read() for f in store._files(atom)] == [won[0].read()]
        assert all(s.exists() for s in sources)

    def test_other_extension_is_added(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "1"), atom)
        store.add(src("a.md", "2"), atom)
        store.add(src("a.1.md", "3"), atom)
        names = [f.name for f in store._files(atom)]
        assert names == [f"{atom}.1.md", f"{atom}.md", f"{atom}.txt"]
        assert list(store) == [atom]

    def test_overwrite_same_extension(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "1"), atom)
        stored = store.add(src("b.txt", "2"), atom, overwrite=True)
        assert stored.read() == "2"

    def test_overwrite_replaces_only_same_name(self, store, src):
        atom = Atom("a", time=T)
        TestGet._two(None, store, atom)
        store.add(src("x.md", "new"), atom, overwrite=True)
        assert store._selected(atom, "md")[0].read() == "new"
        assert store._selected(atom, "txt")[0].read() == "txt"

    def test_replace_after_remove(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "1"), atom)
        store.remove(atom)
        store.add(src("a.md", "2"), atom)
        assert store.get(atom, out).extensions == ["md"]

    def test_overwrite_with_move(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "1"), atom)
        source = src("b.txt", "2")
        stored = store.add(source, atom, move=True, overwrite=True)
        assert stored.read() == "2"
        assert not source.exists()

    def test_failed_copy_leaves_nothing(self, store, src, monkeypatch):
        atom = Atom("a", time=T)

        def boom(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr(shutil, "copyfileobj", boom)
        with pytest.raises(OSError, match="disk full"):
            store.add(src("a.txt", "x"), atom)

        assert not store.exists(atom)
        assert list(store) == []
        assert os.listdir(str(store.folder)) == [".atom"]


class TestGet:
    def test_copy_out(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "hello"), atom)

        got = store.get(atom, out)

        assert isinstance(got, AtomFile)
        assert got.folder == out
        assert got.name == f"{atom}.txt"
        assert got.read() == "hello"
        assert store.exists(atom)

    def test_move_out(self, store, src, out):
        atom = Atom("a__b", time=T)
        store.add(src("a.txt", "hello"), atom)

        got = store.get(atom, out, move=True)

        assert got.read() == "hello"
        assert not store.exists(atom)
        assert os.listdir(str(store.folder)) == [".atom"]

    def test_accepts_atom_string(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "x"), atom)
        assert store.get(str(atom), str(out)).exists()

    def test_creates_target_folder(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "x"), atom)
        got = store.get(atom, out / "new" / "deep")
        assert got.exists()

    def test_missing_raises(self, store, out):
        with pytest.raises(StoreError, match="Not stored"):
            store.get(Atom("a", time=T), out)

    @pytest.mark.parametrize(
        "parts", [(), ("2026",), ("2026", "12", "31", "a"), ("new", "deep")]
    )
    def test_target_inside_store_raises(self, store, src, parts):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        target = os.path.join(str(store.folder), *parts)
        with pytest.raises(StoreError, match="inside the store"):
            store.get(atom, target)
        with pytest.raises(StoreError, match="inside the store"):
            store.get(atom, target, move=True)
        assert store.exists(atom)
        assert not os.path.exists(os.path.join(str(store.folder), "new"))

    def test_target_link_into_store_raises(self, store, src, tmp_path):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        link = tmp_path / "link"
        link.symlink_to(str(store.folder))
        with pytest.raises(StoreError, match="inside the store"):
            store.get(atom, str(link))

    def test_sibling_with_same_prefix_is_allowed(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        sibling = str(store.folder) + "_out"
        assert store.get(atom, sibling).exists()

    def test_existing_target_raises(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "x"), atom)
        store.get(atom, out)
        with pytest.raises(FileError):
            store.get(atom, out)

    def _two(self, store, atom):
        leaf = store._leaf(atom)
        leaf.touch()
        File.new(leaf, str(atom), "md").write("md")
        File.new(leaf, str(atom), "txt").write("txt")

    def test_multiple_files_raise(self, store, out):
        atom = Atom("a", time=T)
        self._two(store, atom)
        with pytest.raises(StoreError, match="multiple=True"):
            store.get(atom, out)

    def test_multiple_returns_list(self, store, out):
        atom = Atom("a", time=T)
        self._two(store, atom)
        got = store.get(atom, out, multiple=True)
        assert [f.extensions for f in got] == [["md"], ["txt"]]

    def test_multiple_single_file_returns_list(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        got = store.get(atom, out, multiple=True)
        assert isinstance(got, list) and len(got) == 1

    def test_default_target_is_current_folder(
        self, store, src, out, monkeypatch
    ):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "x"), atom)
        monkeypatch.chdir(str(out))
        got = store.get(atom)
        assert got.folder == out and got.read() == "x"

    @pytest.mark.parametrize(
        "extension, content", [("md", "md"), ("txt", "txt"), ("1.md", "1md")]
    )
    def test_extension_picks_whole_extension(
        self, store, out, extension, content
    ):
        atom = Atom("a", time=T)
        self._two(store, atom)
        File.new(store._leaf(atom), str(atom), "1", "md").write("1md")
        got = store.get(atom, out, extension=extension)
        assert got.read() == content

    def test_extension_not_stored_raises(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.1.md"), atom)
        with pytest.raises(StoreError, match="extension 'md'"):
            store.get(atom, out, extension="md")

    def test_empty_extension_picks_bare_file(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a", "bare"), atom)
        store.add(src("a.txt", "txt"), atom)
        assert store.get(atom, out, extension="").read() == "bare"

    def test_file_target_renames(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt", "x"), atom)
        got = store.get(atom, File(str(out / "report.txt")))
        assert type(got) is File
        assert got.name == "report.txt" and got.read() == "x"

    def test_file_target_with_multiple_raises(self, store, src, out):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        with pytest.raises(StoreError, match="one file"):
            store.get(atom, File(str(out / "x.txt")), multiple=True)

    def test_file_target_inside_store_raises(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        inside = File(str(store.folder / "x.txt"))
        with pytest.raises(StoreError, match="inside the store"):
            store.get(atom, inside)

    def test_similar_atom_names_not_mixed(self, store, src, out):
        # Same time and way, another space: a different atom.
        atom = Atom("a", time=T)
        store.add(src("x.txt"), Atom("a", time=T))
        assert not store.exists(atom)


class TestExistsRemove:
    def test_exists(self, store, src):
        atom = Atom("a", time=T)
        assert not store.exists(atom)
        store.add(src("a.txt"), atom)
        assert store.exists(atom)

    def test_remove(self, store, src):
        atom = Atom("a", time=T)
        store.add(src("a.txt"), atom)
        store.remove(atom)
        assert not store.exists(atom)

    def test_remove_prunes_empty_folders(self, store, src):
        atom = Atom("a__b__c", time=T)
        store.add(src("a.txt"), atom)
        store.remove(atom)
        assert os.listdir(str(store.folder)) == [".atom"]

    def test_remove_keeps_folders_in_use(self, store, src):
        a = Atom("a__b", time=T)
        b = Atom("a__c", time=T)
        store.add(src("a.txt"), a)
        store.add(src("b.txt"), b)
        store.remove(a)
        assert list(store) == [b]

    def test_remove_several_raises(self, store):
        atom = Atom("a", time=T)
        TestGet._two(None, store, atom)
        with pytest.raises(StoreError, match="multiple=True"):
            store.remove(atom)
        assert len(store._files(atom)) == 2

    def test_exists_with_extension(self, store):
        atom = Atom("a", time=T)
        TestGet._two(None, store, atom)
        assert store.exists(atom, "md")
        assert not store.exists(atom, "csv")

    def test_remove_with_extension(self, store):
        atom = Atom("a", time=T)
        TestGet._two(None, store, atom)
        store.remove(atom, "md")
        assert [f.extensions for f in store._files(atom)] == [["txt"]]

    def test_remove_multiple(self, store):
        atom = Atom("a", time=T)
        TestGet._two(None, store, atom)
        store.remove(atom, multiple=True)
        assert not store.exists(atom)
        assert os.listdir(str(store.folder)) == [".atom"]

    def test_remove_missing_raises(self, store):
        with pytest.raises(StoreError, match="Not stored"):
            store.remove(Atom("a", time=T))


class TestRoundTrip:
    @pytest.mark.parametrize("depth", ["year", "day", "second"])
    def test_across_time_boundaries(self, folder, src, out, depth):
        store = Store.create(folder, depth=depth)
        times = [
            datetime(2025, 12, 31, 23, 59, 59, 999999, tzinfo=timezone.utc),
            datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
            datetime(2026, 2, 28, 23, 59, 59, tzinfo=timezone.utc),
            datetime(2026, 3, 1, 0, 0, 0, 1, tzinfo=timezone.utc),
            datetime(2028, 2, 29, 12, 0, 0, tzinfo=timezone.utc),
        ]
        atoms = [Atom("x__y", time=t) for t in times]
        for i, atom in enumerate(reversed(atoms)):
            store.add(src(f"{i}.txt", str(atom)), atom)

        assert list(store) == atoms
        for atom in atoms:
            assert store.get(atom, out).read() == str(atom)

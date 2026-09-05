# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import Folder, Store
from mjooln.core import settings
from mjooln.core.exception import StoreError


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(settings, "HOME", str(home))
    yield home


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    return Folder(str(root))


class TestStoreMake:
    def test_make_creates_marker(self, root):
        folder = root / "my_store"
        folder.create()
        s = Store.make(folder)
        assert isinstance(s, Store)
        assert Store.is_store(folder)
        assert s.name == "my_store"

    def test_make_raises_if_already_store(self, root):
        folder = root / "my_store"
        folder.create()
        Store.make(folder)
        with pytest.raises(FileExistsError):
            Store.make(folder)

    def test_make_raises_if_parent_missing(self, root):
        folder = root / "missing_parent" / "my_store"
        with pytest.raises(FileNotFoundError):
            Store.make(folder)

    def test_make_raises_on_invalid_name(self, root):
        folder = root / "My-Store"
        folder.create()
        with pytest.raises(StoreError):
            Store.make(folder)


class TestStoreOpen:
    def test_open_existing_store(self, root):
        folder = root / "my_store"
        folder.create()
        Store.make(folder)

        s = Store(folder)
        assert s.name == "my_store"

    def test_open_reuses_same_atom(self, root):
        folder = root / "my_store"
        folder.create()
        s1 = Store.make(folder)
        s2 = Store(folder)
        assert s1.atom == s2.atom

    def test_open_non_store_raises(self, root):
        folder = root / "not_a_store"
        folder.create()
        with pytest.raises(StoreError):
            Store(folder)

    def test_store_is_a_folder(self, root):
        folder = root / "my_store"
        folder.create()
        s = Store.make(folder)
        assert isinstance(s, Folder)
        assert s == Folder(folder)

    def test_store_lists_like_folder_and_ignores_marker(self, root):
        folder = root / "my_store"
        folder.create()
        s = Store.make(folder)
        s.file("data.txt").write("hello")
        names = [f.name for f in s.list()]
        assert names == ["data.txt"]


class TestStoreGetAndSearch:
    def test_get_by_name(self, root):
        folder = root / "my_store"
        folder.create()
        Store.make(folder)

        found = Store.get("my_store")
        assert found is not None
        assert found == Folder(folder)

    def test_get_unknown_name_returns_none(self):
        assert Store.get("does_not_exist") is None

    def test_search_finds_store(self, root):
        folder = root / "my_store"
        folder.create()
        Store.make(folder)

        found = Store.search(root)
        assert len(found) == 1
        assert found[0].name == "my_store"

    def test_search_does_not_descend_into_store(self, root):
        folder = root / "my_store"
        folder.create()
        Store.make(folder)
        (folder / "sub").create()

        found = Store.search(root)
        assert len(found) == 1


class TestStoreUnmake:
    def test_unmake_deletes_marker_and_central_registry(self, root):
        folder = root / "my_store"
        folder.create()
        s = Store.make(folder)
        s.unmake()

        assert not Store.is_store(folder)
        assert Store.get("my_store") is None
        assert folder.exists()

    def test_unmake_leaves_content_and_junk_files_in_place(self, root):
        folder = root / "my_store"
        folder.create()
        s = Store.make(folder)
        s.file("data.txt").write("hello")
        folder.file(".DS_Store").write("junk")

        s.unmake()

        assert not Store.is_store(folder)
        assert folder.file("data.txt").exists()
        assert folder.file(".DS_Store").exists()


class TestStoreEmpty:
    def test_empty_wipes_content_but_restores_store_status(self, root):
        folder = root / "my_store"
        folder.create()
        s = Store.make(folder)
        s.file("data.txt").write("hello")
        atom_before = s.atom

        s.empty()

        assert Store.is_store(folder)
        assert not folder.file("data.txt").exists()
        reopened = Store(folder)
        assert reopened.atom == atom_before
        assert Store.get("my_store") == folder


class TestStoreCollision:
    def test_make_raises_on_name_collision(self, root, tmp_path):
        folder_a = root / "shared_name"
        folder_a.create()
        Store.make(folder_a)

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "shared_name"
        folder_b.create()

        with pytest.raises(StoreError, match="shared_name"):
            Store.make(folder_b)

        # Rejected folder must not be left half-initialized as a store
        assert not Store.is_store(folder_b)

    def test_name_collision_raises(self, root, tmp_path):
        folder_a = root / "shared_name"
        folder_a.create()
        Store.make(folder_a)

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "shared_name"
        folder_b.create()
        (folder_b / Store._MARKER).create()
        # Seed folder_b's local registry with an unrelated atom so it
        # collides with folder_a's central registry entry.
        from mjooln.core import Atom

        bogus_atom = Atom("shared_name")
        (folder_b / Store._MARKER).file(str(bogus_atom)).write(str(folder_b))

        with pytest.raises(StoreError):
            Store(folder_b)


class TestStoreRegistryTrimming:
    def test_latest_atom_file_trims_excess(self, root):
        from mjooln.core import Atom

        registry = root / "registry"
        registry.create()
        base_epoch = 1_600_000_000.0
        atoms = [
            Atom("shared_name", base_epoch + i)
            for i in range(Store._MAX_REGISTRY_FILES + 3)
        ]
        for atom in atoms:
            registry.file(str(atom)).write(str(root))

        latest = Store._latest_atom_file(registry)

        remaining = list(registry.atom_files())
        assert len(remaining) == Store._MAX_REGISTRY_FILES
        assert latest is not None
        assert Atom(latest.stub) == atoms[-1]
        remaining_atoms = {Atom(f.stub) for f in remaining}
        for stale_atom in atoms[:3]:
            assert stale_atom not in remaining_atoms

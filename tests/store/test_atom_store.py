# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import AtomFolder, AtomStore, Folder
from mjooln.core import AtomStoreError


class TestMake:
    def test_make_creates_store(self, folder):
        store = AtomStore.make(folder, extension="json")

        assert isinstance(store, AtomStore)
        assert store.way == "sensor"
        assert store.config.extension == "json"
        assert store.config.compression is None
        assert isinstance(store.folder, AtomFolder)
        assert AtomFolder.is_atom_folder(folder)

    def test_make_with_compression_and_way(self, folder):
        store = AtomStore.make(
            folder, extension="csv", way="my_tag", compression="gz"
        )

        assert store.way == "my_tag"
        assert store.config.compression == "gz"
        assert AtomStore.get("my_tag") is not None

    def test_store_is_not_a_path(self, folder):
        store = AtomStore.make(folder, extension="json")
        assert not isinstance(store, Folder)
        assert not isinstance(store, str)

    @pytest.mark.parametrize("ext", ["gz", "mjc", "Json", "a.b", ""])
    def test_make_rejects_invalid_extension(self, folder, ext):
        with pytest.raises(AtomStoreError):
            AtomStore.make(folder, extension=ext)
        assert not AtomFolder.is_atom_folder(folder)

    def test_make_rejects_invalid_compression(self, folder):
        with pytest.raises(AtomStoreError):
            AtomStore.make(folder, extension="json", compression="zip")
        assert not AtomFolder.is_atom_folder(folder)

    def test_make_on_existing_atom_folder_raises(self, folder):
        AtomFolder.make(folder)
        with pytest.raises(FileExistsError):
            AtomStore.make(folder, extension="json")

    def test_registries_hold_config_and_path(self, folder):
        store = AtomStore.make(folder, extension="json")

        local = store.folder.config_file
        assert local is not None
        assert local.extension == "toml"
        assert local.atom == store.atom
        central = list(AtomFolder._central_registry("sensor").atom_files())
        assert {f.extension for f in central} == {"path"}
        assert store.atom.space == store.folder.atom.space


class TestOpen:
    def test_open_reads_config(self, folder):
        AtomStore.make(folder, extension="json", compression="gz")

        store = AtomStore(folder)
        assert store.config.extension == "json"
        assert store.config.compression == "gz"

    def test_open_plain_atom_folder_raises(self, folder):
        AtomFolder.make(folder)
        with pytest.raises(AtomStoreError):
            AtomStore(folder)

    def test_open_plain_folder_raises_atom_folder_error(self, folder):
        with pytest.raises(OSError):
            AtomStore(folder)

    def test_unknown_config_key_raises(self, folder):
        store = AtomStore.make(folder, extension="json")
        store.folder.write_config("toml", 'extension = "json"\nfoo = 1\n')
        with pytest.raises(AtomStoreError, match="foo"):
            AtomStore(folder)

    def test_missing_extension_raises(self, folder):
        store = AtomStore.make(folder, extension="json")
        store.folder.write_config("toml", 'compression = "gz"\n')
        with pytest.raises(AtomStoreError, match="no extension"):
            AtomStore(folder)

    def test_malformed_toml_raises(self, folder):
        store = AtomStore.make(folder, extension="json")
        store.folder.write_config("toml", "not = = toml")
        with pytest.raises(AtomStoreError):
            AtomStore(folder)

    def test_non_toml_config_raises(self, folder):
        af = AtomFolder.make(folder)
        af.write_config("json", "{}")
        with pytest.raises(AtomStoreError):
            AtomStore(folder)


class TestGet:
    def test_get_by_way(self, folder):
        AtomStore.make(folder, extension="json")

        store = AtomStore.get("sensor")
        assert store is not None
        assert store.folder == folder

    def test_get_unknown_way_returns_none(self):
        assert AtomStore.get("nothing_here") is None

    def test_get_plain_atom_folder_raises(self, folder):
        AtomFolder.make(folder)
        with pytest.raises(AtomStoreError):
            AtomStore.get("sensor")


class TestSearch:
    def test_search_returns_only_stores(self, root):
        store_folder = root / "sensor"
        store_folder.create()
        AtomStore.make(store_folder, extension="json")
        plain_folder = root / "plain"
        plain_folder.create()
        AtomFolder.make(plain_folder)

        found = AtomStore.search(root)
        assert [s.way for s in found] == ["sensor"]
        assert {f.way for f in AtomFolder.search(root)} == {
            "plain",
            "sensor",
        }

    def test_atom_folder_search_returns_stores(self, root):
        store_folder = root / "sensor"
        store_folder.create()
        AtomStore.make(store_folder, extension="json")

        found = AtomFolder.search(root)
        assert [f.way for f in found] == ["sensor"]


class TestMoved:
    def test_moved_store_keeps_config_and_data(self, folder, root):
        import os

        store = AtomStore.make(folder, extension="json")
        atom = store.put("house", {"t": 1})
        new = root / "sensor_moved"
        os.rename(str(folder), str(new))

        moved = AtomStore(new)

        assert moved.config.extension == "json"
        assert moved.fetch(atom) == {"t": 1}
        found = AtomStore.get("sensor")
        assert found is not None
        assert found.folder == new

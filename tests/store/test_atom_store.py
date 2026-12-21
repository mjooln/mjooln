# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import json
import os
from datetime import datetime, timezone

import pytest

from mjooln import Atom, AtomFolder, AtomStore, Folder
from mjooln.core import AtomStoreError
from mjooln.store import AtomStoreConfig


class TestMake:
    def test_make_creates_store(self, folder):
        store = AtomStore.make(folder)

        assert isinstance(store, AtomStore)
        assert store.way == "sensor"
        assert store.config.depth == "day"
        assert store.config.version == 1
        assert isinstance(store.folder, AtomFolder)
        assert AtomFolder.is_atom_folder(folder)

    def test_make_with_way_and_depth(self, folder):
        store = AtomStore.make(folder, way="my_tag", depth="minute")

        assert store.way == "my_tag"
        assert store.config.depth == "minute"
        assert AtomStore.named("my_tag") is not None

    def test_store_is_not_a_path(self, folder):
        store = AtomStore.make(folder)
        assert not isinstance(store, Folder)
        assert not isinstance(store, str)

    @pytest.mark.parametrize("depth", ["week", "Day", "", "millisecond"])
    def test_make_rejects_invalid_depth(self, folder, depth):
        with pytest.raises(AtomStoreError):
            AtomStore.make(folder, depth=depth)
        assert not AtomFolder.is_atom_folder(folder)

    def test_make_on_existing_atom_folder_raises(self, folder):
        AtomFolder.make(folder)
        with pytest.raises(FileExistsError):
            AtomStore.make(folder)

    def test_config_is_json_revision(self, folder):
        store = AtomStore.make(folder, depth="hour")

        local = store.folder.config_file
        assert local is not None
        assert local.extension == "json"
        assert local.atom == store.atom
        assert json.loads(local.read()) == {"version": 1, "depth": "hour"}
        central = list(AtomFolder._central_registry("sensor").atom_files())
        assert {f.extension for f in central} == {"path"}


class TestConfig:
    def test_levels(self):
        assert AtomStoreConfig("year").levels == 1
        assert AtomStoreConfig().levels == 3
        assert AtomStoreConfig("second").levels == 6

    def test_unsupported_version_raises(self):
        with pytest.raises(AtomStoreError, match="version"):
            AtomStoreConfig(version=2)


class TestOpen:
    def test_open_reads_config(self, folder):
        AtomStore.make(folder, depth="month")

        store = AtomStore(folder)
        assert store.config.depth == "month"

    def test_open_plain_atom_folder_raises(self, folder):
        AtomFolder.make(folder)
        with pytest.raises(AtomStoreError):
            AtomStore(folder)

    def test_open_plain_folder_raises_atom_folder_error(self, folder):
        with pytest.raises(OSError):
            AtomStore(folder)

    def test_unknown_config_key_raises(self, folder):
        store = AtomStore.make(folder)
        store.folder.write_config(
            "json", '{"version": 1, "depth": "day", "foo": 1}'
        )
        with pytest.raises(AtomStoreError, match="foo"):
            AtomStore(folder)

    def test_missing_key_raises(self, folder):
        store = AtomStore.make(folder)
        store.folder.write_config("json", '{"depth": "day"}')
        with pytest.raises(AtomStoreError, match="version"):
            AtomStore(folder)

    def test_malformed_json_raises(self, folder):
        store = AtomStore.make(folder)
        store.folder.write_config("json", "{not json")
        with pytest.raises(AtomStoreError):
            AtomStore(folder)

    def test_non_object_json_raises(self, folder):
        store = AtomStore.make(folder)
        store.folder.write_config("json", "[1, 2]")
        with pytest.raises(AtomStoreError, match="object"):
            AtomStore(folder)

    def test_old_toml_store_raises(self, folder):
        af = AtomFolder.make(folder)
        af.write_config("toml", 'extension = "json"\n')
        with pytest.raises(AtomStoreError):
            AtomStore(folder)


class TestNamed:
    def test_named(self, folder):
        AtomStore.make(folder)

        store = AtomStore.named("sensor")
        assert store is not None
        assert store.folder == folder

    def test_unknown_way_returns_none(self):
        assert AtomStore.named("nothing_here") is None

    def test_plain_atom_folder_raises(self, folder):
        AtomFolder.make(folder)
        with pytest.raises(AtomStoreError):
            AtomStore.named("sensor")


class TestSearch:
    def test_search_returns_only_stores(self, root):
        store_folder = root / "sensor"
        store_folder.create()
        AtomStore.make(store_folder)
        plain_folder = root / "plain"
        plain_folder.create()
        AtomFolder.make(plain_folder)
        other_folder = root / "other"
        other_folder.create()
        AtomFolder.make(other_folder).write_config("json", '{"a": 1}')

        found = AtomStore.search(root)
        assert [s.way for s in found] == ["sensor"]
        assert {f.way for f in AtomFolder.search(root)} == {
            "other",
            "plain",
            "sensor",
        }


class TestMoved:
    def test_moved_store_keeps_config_and_files(self, folder, root, src):
        store = AtomStore.make(folder, depth="hour")
        atom = Atom(
            "house", time=datetime.fromtimestamp(1_600_000_000.0, timezone.utc)
        )
        store.add(src("a.txt", "hi"), atom)
        new = root / "sensor_moved"
        os.rename(str(folder), str(new))

        moved = AtomStore(new)

        assert moved.config.depth == "hour"
        assert list(moved) == [atom]
        found = AtomStore.named("sensor")
        assert found is not None
        assert found.folder == new

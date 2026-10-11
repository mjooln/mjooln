# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import Atom, AtomStore
from mjooln.core import AtomStoreError


@pytest.fixture
def json_store(folder):
    return AtomStore.make(folder, extension="json")


class TestPutFetch:
    def test_json_roundtrip(self, json_store):
        atom = json_store.put("house__kitchen", {"t": 21.5})

        assert isinstance(atom, Atom)
        assert atom.way == "house__kitchen"
        assert json_store.fetch(atom) == {"t": 21.5}

    def test_put_atom_keeps_atom(self, json_store):
        atom = Atom("house__kitchen")
        assert json_store.put(atom, {"a": 1}) is atom

    def test_file_is_named_after_atom(self, json_store, folder):
        atom = json_store.put("sensor_a", {"a": 1})
        assert folder.file(f"{atom}.json").exists()

    def test_text_roundtrip(self, folder):
        store = AtomStore.make(folder, extension="txt")
        atom = store.put("note", "hello")
        assert store.fetch(atom) == "hello"

    def test_bytes_roundtrip(self, folder):
        store = AtomStore.make(folder, extension="bin")
        atom = store.put("blob", b"\x00\x01\xff")
        assert store.fetch(atom, binary=True) == b"\x00\x01\xff"

    def test_text_fetched_as_bytes(self, folder):
        store = AtomStore.make(folder, extension="txt")
        atom = store.put("note", "hello")
        assert store.fetch(atom, binary=True) == b"hello"

    def test_compressed_roundtrip(self, folder):
        store = AtomStore.make(folder, extension="json", compression="gz")
        atom = store.put("sensor_a", {"a": 1})

        assert folder.file(f"{atom}.json.gz").exists()
        assert store.fetch(atom) == {"a": 1}

    def test_compressed_bytes_roundtrip(self, folder):
        store = AtomStore.make(folder, extension="bin", compression="gz")
        atom = store.put("blob", b"\x00\x01\xff")
        assert store.fetch(atom, binary=True) == b"\x00\x01\xff"

    def test_put_same_atom_twice_raises(self, json_store):
        atom = json_store.put("sensor_a", {"a": 1})
        with pytest.raises(AtomStoreError, match="Already stored"):
            json_store.put(atom, {"a": 2})
        assert json_store.fetch(atom) == {"a": 1}

    def test_json_store_rejects_non_dict(self, json_store):
        with pytest.raises(AtomStoreError, match="dict"):
            json_store.put("sensor_a", "text")

    def test_raw_store_rejects_dict(self, folder):
        store = AtomStore.make(folder, extension="txt")
        with pytest.raises(AtomStoreError, match="str or bytes"):
            store.put("note", {"a": 1})

    def test_json_store_cannot_fetch_binary(self, json_store):
        atom = json_store.put("sensor_a", {"a": 1})
        with pytest.raises(AtomStoreError, match="bytes"):
            json_store.fetch(atom, binary=True)

    def test_fetch_missing_raises(self, json_store):
        with pytest.raises(AtomStoreError, match="Not stored"):
            json_store.fetch(Atom("sensor_a"))

    def test_invalid_way_raises(self, json_store):
        with pytest.raises(ValueError):
            json_store.put("Not-A-Way", {"a": 1})


class TestExistsRemove:
    def test_exists(self, json_store):
        atom = json_store.put("sensor_a", {"a": 1})
        assert json_store.exists(atom)
        assert not json_store.exists(Atom("sensor_a"))

    def test_remove(self, json_store):
        atom = json_store.put("sensor_a", {"a": 1})
        json_store.remove(atom)
        assert not json_store.exists(atom)

    def test_remove_missing_raises(self, json_store):
        with pytest.raises(AtomStoreError, match="Not stored"):
            json_store.remove(Atom("sensor_a"))

    def test_only_data_files_are_listed(self, json_store, folder):
        json_store.put("sensor_a", {"a": 1})
        names = [f.name for f in folder.list()]
        assert len(names) == 1


class TestCompressionChange:
    def test_files_written_before_config_change_stay_reachable(self, folder):
        store = AtomStore.make(folder, extension="json")
        atom = store.put("sensor_a", {"a": 1})

        # Same folder, new config: compression is applied on write only.
        store.folder.write_config(
            "toml", 'extension = "json"\ncompression = "gz"\n'
        )
        reopened = AtomStore(folder)

        assert reopened.config.compression == "gz"
        assert reopened.fetch(atom) == {"a": 1}
        assert reopened.exists(atom)

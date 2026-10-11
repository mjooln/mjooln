# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import logging

import pytest

from mjooln import Atom, AtomStore

_BASE_EPOCH = 1_600_000_000.0


@pytest.fixture
def json_store(folder):
    return AtomStore.make(folder, extension="json")


class TestIteration:
    def test_empty_store(self, json_store):
        assert list(json_store) == []

    def test_yields_atoms(self, json_store):
        atom = json_store.put("sensor_a", {"a": 1})
        assert list(json_store) == [atom]

    def test_time_ordered(self, json_store):
        atoms = [Atom("sensor_a", _BASE_EPOCH + i) for i in range(5)]
        for atom in [atoms[3], atoms[0], atoms[4], atoms[1], atoms[2]]:
            json_store.put(atom, {"a": 1})

        assert list(json_store) == atoms

    def test_ordered_across_ways(self, json_store):
        later = Atom("sensor_a", _BASE_EPOCH + 2)
        earlier = Atom("sensor_b", _BASE_EPOCH + 1)
        json_store.put(later, {"a": 1})
        json_store.put(earlier, {"a": 1})

        assert list(json_store) == [earlier, later]

    def test_repeatable(self, json_store):
        json_store.put("sensor_a", {"a": 1})
        assert list(json_store) == list(json_store)

    def test_compressed_and_plain_files_both_listed_once(self, folder):
        store = AtomStore.make(folder, extension="json")
        plain = store.put(Atom("sensor_a", _BASE_EPOCH), {"a": 1})
        store.folder.write_config(
            "toml", 'extension = "json"\ncompression = "gz"\n'
        )
        store = AtomStore(folder)
        compressed = store.put(Atom("sensor_a", _BASE_EPOCH + 1), {"a": 2})

        assert list(store) == [plain, compressed]


class TestSkipsNonData:
    def test_skips_other_files(self, json_store, folder):
        atom = json_store.put("sensor_a", {"a": 1})
        other = Atom("sensor_b", _BASE_EPOCH)
        folder.file(".DS_Store").write("junk")
        folder.file("notes.txt").write("junk")
        folder.file(f"{other}.csv").write("junk")
        folder.file(f"{other}.json.mjc").touch()
        folder.file(f".{other}.json").write("{}")

        assert list(json_store) == [atom]

    def test_skips_subfolders(self, json_store, folder):
        atom = json_store.put("sensor_a", {"a": 1})
        sub = folder / "sub"
        sub.create()
        sub.file(f"{Atom('sensor_b')}.json").write("{}")

        assert list(json_store) == [atom]

    def test_does_not_list_registry(self, json_store):
        assert list(json_store) == []


class TestLargeFolderWarning:
    def test_warns_above_threshold(self, json_store, monkeypatch, caplog):
        monkeypatch.setattr(AtomStore, "_WARN_FILE_COUNT", 2)
        for i in range(3):
            json_store.put(Atom("sensor_a", _BASE_EPOCH + i), {"a": 1})

        with caplog.at_level(logging.WARNING, logger="mjooln.store"):
            list(json_store)

        assert "3 files" in caplog.text

    def test_silent_at_threshold(self, json_store, monkeypatch, caplog):
        monkeypatch.setattr(AtomStore, "_WARN_FILE_COUNT", 2)
        for i in range(2):
            json_store.put(Atom("sensor_a", _BASE_EPOCH + i), {"a": 1})

        with caplog.at_level(logging.WARNING, logger="mjooln.store"):
            list(json_store)

        assert caplog.text == ""

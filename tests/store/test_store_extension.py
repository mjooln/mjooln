# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Stores with one fixed extension (B22, D62), and config versions."""

import json

import pytest

from mjooln import Atom, Store
from mjooln.core import StoreError
from mjooln.store import StoreConfig


@pytest.fixture
def csv_store(folder):
    return Store.create(folder, extension="csv")


class TestCreate:
    @pytest.mark.parametrize("ext", ["csv", "csv.gz", "tar.gz", "mp3", "7z"])
    def test_valid_extensions(self, folder, ext):
        store = Store.create(folder, extension=ext)
        assert store.extension == ext
        assert Store(folder).extension == ext

    @pytest.mark.parametrize(
        "ext", ["", ".csv", "CSV", "csv.", "csv..gz", "c_sv", "csv gz", "a/b"]
    )
    def test_invalid_extensions(self, folder, ext):
        with pytest.raises(StoreError, match="extension"):
            Store.create(folder, extension=ext)

    def test_config_file(self, csv_store):
        data = json.loads(csv_store.folder.config_file.read())
        assert data == {"version": 2, "depth": "day", "extension": "csv"}


class TestAdd:
    def test_matching_extension(self, csv_store, src):
        atom = Atom("data")
        stored = csv_store.add(src("a.csv", "x"), atom)
        assert stored.name == f"{atom}.csv"

    def test_compound_extension(self, folder, src):
        store = Store.create(folder, extension="csv.gz")
        atom = Atom("data")
        assert store.add(src("a.csv.gz", "x"), atom).name == f"{atom}.csv.gz"

    @pytest.mark.parametrize(
        "name", ["a.json", "a", "a.csv.gz", "a.v2.csv", "a.CSV"]
    )
    def test_other_extension_refused(self, csv_store, src, name):
        source = src(name, "x")
        with pytest.raises(StoreError, match="only .csv"):
            csv_store.add(source, Atom("data"))
        assert source.exists()
        assert list(csv_store) == []

    def test_refused_before_atom_check(self, csv_store, src):
        with pytest.raises(StoreError, match="only .csv"):
            csv_store.add(src("not_an_atom.json", "x"))


class TestDefaults:
    @pytest.fixture
    def stored(self, csv_store, src):
        atom = Atom("data")
        csv_store.add(src("a.csv", "x"), atom)
        return atom

    def test_exists(self, csv_store, stored):
        assert csv_store.exists(stored)
        assert not csv_store.exists(stored, "json")

    def test_get_without_extension(self, csv_store, stored, tmp_path):
        out = csv_store.get(stored, str(tmp_path / "out"))
        assert out.name == f"{stored}.csv"

    def test_stray_file_is_ignored(self, csv_store, stored, tmp_path):
        """A file put in by hand with another extension is not part of the
        store: not listed, not got, not removed."""
        stray = csv_store._leaf(stored).file(f"{stored}.json")
        stray.write("{}")
        other = Atom("data")
        csv_store._leaf(other).file(f"{other}.json").write("{}")

        assert list(csv_store) == [stored]
        assert csv_store.get(stored, str(tmp_path / "o")).name.endswith(".csv")
        csv_store.remove(stored)
        assert stray.exists()
        assert not csv_store.exists(other)


class TestConfigVersions:
    def test_version_1_still_read(self, folder):
        store = Store.create(folder)
        store.folder.write_config("json", '{"version": 1, "depth": "month"}')
        reopened = Store(folder)
        assert reopened.config.version == 1
        assert reopened.config.depth == "month"
        assert reopened.extension is None

    def test_version_1_with_extension_key_raises(self, folder):
        store = Store.create(folder)
        store.folder.write_config(
            "json", '{"version": 1, "depth": "day", "extension": "csv"}'
        )
        with pytest.raises(StoreError, match="extension"):
            Store(folder)

    def test_version_2_needs_extension_key(self, folder):
        store = Store.create(folder)
        store.folder.write_config("json", '{"version": 2, "depth": "day"}')
        with pytest.raises(StoreError, match="extension"):
            Store(folder)

    def test_unknown_version_raises(self, folder):
        store = Store.create(folder)
        store.folder.write_config(
            "json", '{"version": 3, "depth": "day", "extension": null}'
        )
        with pytest.raises(StoreError, match="version"):
            Store(folder)

    def test_version_1_cannot_have_extension(self):
        with pytest.raises(StoreError, match="version 1"):
            StoreConfig("day", "csv", version=1)

    def test_version_1_dumps_as_version_1(self):
        assert json.loads(StoreConfig(version=1).dumps()) == {
            "version": 1,
            "depth": "day",
        }

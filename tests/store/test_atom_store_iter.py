# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
from datetime import datetime, timezone

import pytest

from mjooln import Atom, AtomStore, File

T = datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def store(folder):
    return AtomStore.make(folder)


def at(day: int, hour: int = 12) -> datetime:
    return datetime(2026, 6, day, hour, tzinfo=timezone.utc)


class TestIteration:
    def test_empty_store(self, store):
        assert list(store) == []

    def test_time_ordered_across_folders(self, store, src):
        atoms = [
            Atom("z", at(1)),
            Atom("a__b", at(1, 13)),
            Atom("m", at(2, 0)),
            Atom("a", at(30)),
        ]
        for i, atom in enumerate(reversed(atoms)):
            store.add(src(f"{i}.txt"), atom)
        assert list(store) == atoms

    def test_same_time_ordered_by_way(self, store, src):
        b = Atom("b", T)
        a__x = Atom("a__x", T)
        store.add(src("1.txt"), b)
        store.add(src("2.txt"), a__x)
        assert list(store) == [a__x, b]

    def test_atom_with_several_extensions_counted_once(self, store):
        atom = Atom("a", T)
        leaf = store._leaf(atom)
        leaf.touch()
        File.new(leaf, str(atom), "md").write("")
        File.new(leaf, str(atom), "txt").write("")
        assert list(store) == [atom]

    def test_keeps_marker(self, store, src):
        set_ = Atom("sensor_a", 1_600_000_000.0)
        store.add(src("a.txt"), set_)
        assert [a.auto for a in store] == [False]

    def test_repeatable(self, store, src):
        store.add(src("a.txt"), Atom("a", T))
        assert list(store) == list(store)


class TestStrays:
    """Anything that is not a stored file is skipped, not an error."""

    @pytest.fixture
    def stored(self, store, src):
        atom = Atom("a__b", T)
        store.add(src("a.txt"), atom)
        return atom

    def write(self, store, *parts):
        path = os.path.join(str(store.folder), *parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("stray")

    def test_stray_files_at_every_level(self, store, stored):
        self.write(store, "README.md")
        self.write(store, "2026", "notes.txt")
        self.write(store, "2026", "06", "15", "plain.txt")
        self.write(store, "2026", "06", "15", "a", "b", "plain.txt")
        assert list(store) == [stored]

    def test_hidden_files_and_temp_files(self, store, stored):
        leaf = store._leaf(stored)
        self.write(
            store,
            os.path.relpath(str(leaf), str(store.folder)),
            f".{stored}.txt.123.tmp",
        )
        self.write(store, ".DS_Store")
        assert list(store) == [stored]

    def test_stray_folders(self, store, stored):
        for parts in [
            ("junk", "x.txt"),
            ("2026", "6", "x.txt"),
            ("2026", "06", "abc", "x.txt"),
            ("20266", "x.txt"),
            ("2026", ".hidden", "15", "x.txt"),
        ]:
            self.write(store, *parts)
        assert list(store) == [stored]

    def test_atom_file_in_wrong_place(self, store, stored):
        misplaced = Atom("c", T)
        self.write(store, "2026", "06", "16", "c", f"{misplaced}.txt")
        self.write(store, "2026", "06", "15", "a", f"{misplaced}.txt")
        self.write(store, f"{misplaced}.txt")
        assert list(store) == [stored]

    def test_file_where_folder_expected(self, store, stored):
        self.write(store, "2027")
        assert list(store) == [stored]

    def test_does_not_list_registry(self, store):
        assert list(store) == []

    def test_impossible_date_name_is_skipped(self, store, stored):
        bad = "20269915T120000Z___a__b___AB"
        self.write(store, "2026", "06", "15", "a", "b", f"{bad}.txt")
        assert list(store) == [stored]
        assert store.exists(stored)

# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
from datetime import datetime, timedelta, timezone

import pytest

from mjooln import Atom, Store
from mjooln.core import StoreError


def at(year, month, day, hour=12, minute=0, second=0, micro=0):
    return datetime(
        year, month, day, hour, minute, second, micro, tzinfo=timezone.utc
    )


# Spread over years, months, days and within a day, so the range check
# is exercised at every folder level.
TIMES = [
    at(2024, 3, 1),
    at(2025, 12, 31, 23, 59, 59, 999999),
    at(2026, 1, 1, 0),
    at(2026, 6, 15, 8),
    at(2026, 6, 15, 12, 30),
    at(2026, 6, 16),
    at(2027, 2, 28),
]


@pytest.fixture(params=["year", "day", "second"])
def store(request, folder, src):
    store = Store.create(folder, depth=request.param)
    for i, t in enumerate(TIMES):
        store.add(src(f"{i}.txt", str(i)), Atom("sensor__temp", time=t))
    return store


def times(atoms):
    return [a.time for a in atoms]


class TestBetween:
    def test_no_bounds_is_everything(self, store):
        assert list(store.between()) == list(store)
        assert times(store.between()) == TIMES

    def test_start_is_inclusive(self, store):
        assert times(store.between(start=at(2026, 6, 15, 8))) == TIMES[3:]

    def test_end_is_exclusive(self, store):
        assert times(store.between(end=at(2026, 6, 15, 8))) == TIMES[:3]

    def test_one_day(self, store):
        day = at(2026, 6, 15, 0)
        assert times(store.between(day, day + timedelta(days=1))) == TIMES[3:5]

    def test_across_year_boundary(self, store):
        got = store.between(at(2025, 12, 31, 0), at(2026, 1, 2, 0))
        assert times(got) == TIMES[1:3]

    def test_microsecond_precision(self, store):
        last = at(2025, 12, 31, 23, 59, 59, 999999)
        assert times(store.between(end=last)) == TIMES[:1]
        assert times(store.between(start=last))[0] == last

    def test_atom_bounds(self, store):
        atoms = list(store)
        assert list(store.between(atoms[2], atoms[5])) == atoms[2:5]
        assert list(store.between(start=str(atoms[4]))) == atoms[4:]

    def test_after_an_atom(self, store):
        # "New since the last one seen": start at it and skip it.
        atoms = list(store)
        seen = atoms[3]
        new = [a for a in store.between(start=seen) if a != seen]
        assert new == atoms[4:]

    def test_same_instant_ordered_like_iteration(self, store, src):
        t = at(2026, 6, 15, 8)
        extra = Atom("sensor__a", time=t)
        store.add(src("extra.txt"), extra)
        got = list(store.between(t, t + timedelta(microseconds=1)))
        assert got == sorted(got)
        assert extra in got and len(got) == 2

    def test_empty_and_reversed_ranges(self, store):
        t = at(2026, 6, 15, 8)
        assert list(store.between(t, t)) == []
        assert list(store.between(at(2027, 1, 1), at(2026, 1, 1))) == []
        assert list(store.between(start=at(2030, 1, 1))) == []
        assert list(store.between(end=at(2000, 1, 1))) == []

    def test_other_timezone(self, store):
        oslo = timezone(timedelta(hours=1))
        start = datetime(2026, 6, 15, 9, 0, tzinfo=oslo)  # 08:00 UTC
        assert times(store.between(start=start)) == TIMES[3:]

    def test_naive_datetime_raises(self, store):
        with pytest.raises(StoreError, match="timezone-aware"):
            list(store.between(start=datetime(2026, 1, 1)))

    def test_wrong_type_raises(self, store):
        with pytest.raises(TypeError):
            list(store.between(start=20260101))

    def test_skips_folders_outside_range(self, folder, src, monkeypatch):
        store = Store.create(folder, depth="day")
        for i, t in enumerate(TIMES):
            store.add(src(f"{i}.txt"), Atom("sensor__temp", time=t))
        seen = []
        real = Store._collect

        def spy(self, leaf, folder, atoms):
            seen.append(leaf)
            return real(self, leaf, folder, atoms)

        monkeypatch.setattr(Store, "_collect", spy)
        day = at(2026, 6, 15, 0)
        assert times(store.between(day, day + timedelta(days=1))) == TIMES[3:5]
        # Only the 2026/06/15 time folder was read (_collect also recurses
        # into its strand folders, with the same leaf).
        assert {os.path.relpath(leaf, str(folder)) for leaf in seen} == {
            os.path.join("2026", "06", "15")
        }


class TestPath:
    def test_returns_the_stored_file_in_place(self, folder, src):
        store = Store.create(folder)
        atom = Atom("notes__daily", time=at(2026, 6, 15))
        stored = store.add(src("a.md", "hello"), atom)
        path = store.path(atom)
        assert path == stored
        assert path.read() == "hello"
        assert store.exists(atom)  # nothing moved

    def test_extension_and_multiple(self, folder, src):
        store = Store.create(folder)
        atom = Atom("notes__daily", time=at(2026, 6, 15))
        store.add(src("a.md", "md"), atom)
        store.add(src("a.json", "{}"), atom)
        assert store.path(atom, "json").read() == "{}"
        assert [f.name for f in store.path(atom, multiple=True)] == [
            f"{atom}.json",
            f"{atom}.md",
        ]
        with pytest.raises(StoreError, match="multiple=True"):
            store.path(atom)

    def test_not_stored_raises(self, folder):
        store = Store.create(folder)
        with pytest.raises(StoreError, match="Not stored"):
            store.path(Atom("notes__daily"))

    def test_atom_string(self, folder, src):
        store = Store.create(folder)
        atom = Atom("notes__daily", time=at(2026, 6, 15))
        store.add(src("a.md"), atom)
        assert store.path(str(atom)).atom == atom


@pytest.mark.parametrize(
    "depth", ["year", "month", "day", "hour", "minute", "second"]
)
def test_matches_filtering_everything(folder, src, depth):
    """Random atoms and random bounds: between() gives exactly what
    filtering the full iteration gives."""
    import random

    rng = random.Random(f"between-{depth}")
    store = Store.create(folder, depth=depth)
    base = at(2025, 12, 30, 22)
    for i in range(80):
        t = base + timedelta(
            seconds=rng.randrange(0, 4 * 24 * 3600),
            microseconds=rng.randrange(0, 3),
        )
        store.add(src(f"{i}.txt"), Atom(rng.choice(["a", "b__c", "z"]), time=t))
    everything = list(store)
    for _ in range(60):
        lo = base + timedelta(seconds=rng.randrange(-3600, 5 * 24 * 3600))
        hi = lo + timedelta(seconds=rng.choice([0, 1, 59, 3600, 86400, 10**6]))
        expected = [a for a in everything if lo <= a.time < hi]
        assert list(store.between(lo, hi)) == expected
        expected_start = [a for a in everything if a.time >= lo]
        assert list(store.between(start=lo)) == expected_start
        pivot = rng.choice(everything)
        assert list(store.between(end=pivot)) == [
            a for a in everything if a < pivot
        ]

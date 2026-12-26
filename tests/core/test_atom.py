# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Atom tests. The shared, language-neutral cases live in spec/atom.json;
the tests here run them and cover the Python-specific API."""

import json
import logging
import pickle
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from mjooln import Atom, AtomError

UTC = timezone.utc
FIXTURES = json.loads(
    (Path(__file__).parents[2] / "spec" / "atom.json").read_text(
        encoding="utf-8"
    )
)
U1 = "39A238F6_83FE_40DB_BDA5_FABDE915016A"
T = datetime(2026, 12, 21, 14, 30, 52, 123456, tzinfo=UTC)
TEXT = f"20261221T143052u123456Z___weather__air_temperature___{U1}"


def _ids(cases, key="text"):
    return [str(c[key])[:60] for c in cases]


# ----------------------------------------------------------------------
# Shared fixtures


class TestSpecFixtures:
    @pytest.mark.parametrize(
        "case", FIXTURES["valid"], ids=_ids(FIXTURES["valid"])
    )
    def test_valid_roundtrip(self, case):
        a = Atom.parse(case["text"])
        assert str(a) == case["text"]
        assert a.time == datetime.fromisoformat(case["time"])
        assert a.way == case["way"]
        assert a.space == case["space"]
        assert a.strands == case["strands"]
        assert a.words == case["words"]
        rebuilt = Atom(a.way, time=a.time, space=a.space)
        assert rebuilt == a
        assert hash(rebuilt) == hash(a)

    @pytest.mark.parametrize(
        "case", FIXTURES["from_parts"], ids=_ids(FIXTURES["from_parts"], "time")
    )
    def test_from_parts(self, case):
        a = Atom(
            case["way"],
            time=datetime.fromisoformat(case["time"]),
            space=case["space"],
        )
        assert str(a) == case["text"]

    @pytest.mark.parametrize(
        "case",
        FIXTURES["invalid"],
        ids=[c["reason"] for c in FIXTURES["invalid"]],
    )
    def test_invalid_rejected(self, case):
        with pytest.raises(AtomError):
            Atom.parse(case["text"])
        assert not Atom.matches(case["text"])

    def test_order(self):
        texts = FIXTURES["order"]
        atoms = [Atom.parse(t) for t in texts]
        assert sorted(reversed(atoms)) == atoms
        assert sorted(texts) == texts
        for a, b in zip(atoms, atoms[1:]):
            assert a < b and a <= b and b > a and b >= a

    @pytest.mark.parametrize(
        "case", FIXTURES["find"], ids=_ids(FIXTURES["find"])
    )
    def test_find(self, case):
        assert [str(a) for a in Atom.find(case["text"])] == case["found"]


# ----------------------------------------------------------------------
# Python API


class TestCreate:
    def test_way_only_generates_time_and_space(self):
        before = datetime.now(UTC)
        a = Atom("sensor")
        assert a.way == "sensor"
        assert before <= a.time <= datetime.now(UTC)
        assert uuid.UUID(a.space.replace("_", "-")).version == 4

    def test_generated_spaces_unique(self):
        assert len({Atom("x").space for _ in range(100)}) == 100

    def test_all_parts(self):
        assert str(Atom("weather__air_temperature", time=T, space=U1)) == TEXT

    def test_time_and_space_are_keyword_only(self):
        with pytest.raises(TypeError):
            Atom("sensor", T)  # type: ignore[misc]

    def test_uuid_input(self):
        u = uuid.UUID(U1.replace("_", "-"))
        assert Atom("a", time=T, space=u).space == U1

    def test_uuid_other_version_rejected(self):
        with pytest.raises(AtomError, match="UUIDv4"):
            Atom("a", space=uuid.uuid1())

    @pytest.mark.parametrize(
        "space", ["OSLO", U1.lower(), U1.replace("_", "-"), ""]
    )
    def test_non_canonical_space_rejected(self, space):
        with pytest.raises(AtomError, match="Invalid space"):
            Atom("a", space=space)

    def test_space_wrong_type(self):
        with pytest.raises(TypeError):
            Atom("a", space=123)  # type: ignore[arg-type]

    def test_naive_datetime_rejected(self):
        with pytest.raises(AtomError, match="timezone-aware"):
            Atom("a", time=datetime(2026, 12, 21))

    @pytest.mark.parametrize(
        "time", [1589241600.0, 1589241600, "20261221T143052u123456Z"]
    )
    def test_non_datetime_time_rejected(self, time):
        with pytest.raises(TypeError):
            Atom("a", time=time)  # type: ignore[arg-type]

    def test_time_converted_to_utc(self):
        local = T.astimezone(timezone(timedelta(hours=2)))
        a = Atom("a", time=local, space=U1)
        assert a.time == T
        assert a.time.tzinfo == UTC

    @pytest.mark.parametrize(
        "way", ["Weather", "1a", "_a", "a_", "a___b", "", TEXT]
    )
    def test_invalid_way(self, way):
        with pytest.raises(AtomError, match="Invalid way"):
            Atom(way)

    def test_way_wrong_type(self):
        with pytest.raises(TypeError):
            Atom(None)  # type: ignore[arg-type]

    def test_no_pass_through(self):
        a = Atom("a")
        with pytest.raises(TypeError):
            Atom(a)  # type: ignore[arg-type]


class TestParse:
    def test_parse(self):
        a = Atom.parse(TEXT)
        assert (a.time, a.way, a.space) == (T, "weather__air_temperature", U1)

    def test_way_alone_is_not_an_atom(self):
        with pytest.raises(AtomError, match="Not an atom"):
            Atom.parse("weather__air_temperature")

    def test_impossible_date(self):
        with pytest.raises(AtomError, match="Invalid time"):
            Atom.parse(TEXT.replace("20261221", "20261399"))

    def test_not_a_str(self):
        with pytest.raises(TypeError):
            Atom.parse(Atom("a"))  # type: ignore[arg-type]
        assert not Atom.matches(Atom("a"))  # type: ignore[arg-type]

    def test_timestr(self):
        assert Atom.parse(TEXT).timestr == "20261221T143052u123456Z"

    def test_midnight_full_width(self):
        a = Atom("a", time=datetime(2026, 12, 21, tzinfo=UTC), space=U1)
        assert a.timestr == "20261221T000000u000000Z"

    def test_small_year_padded(self):
        a = Atom("a", time=datetime(5, 1, 2, tzinfo=UTC), space=U1)
        assert a.timestr == "00050102T000000u000000Z"


class TestFind:
    def test_find_one(self):
        assert Atom.find_one(f"see `{TEXT}`") == Atom.parse(TEXT)

    def test_find_one_none(self):
        with pytest.raises(AtomError, match="No atom"):
            Atom.find_one("nothing")

    def test_find_one_several(self):
        b = str(Atom("b"))
        with pytest.raises(AtomError, match="Found 2"):
            Atom.find_one(f"{TEXT} {b}")

    def test_find_one_ignores_invalid(self):
        bad = TEXT.replace("20261221", "20261399")
        assert Atom.find_one(f"{bad} {TEXT}") == Atom.parse(TEXT)

    def test_invalid_date_logs_warning(self, caplog):
        bad = TEXT.replace("20261221", "20261399")
        with caplog.at_level(logging.WARNING, logger="mjooln.core.atom"):
            assert Atom.find(bad) == []
        assert bad in caplog.text

    def test_matches_does_not_log(self, caplog):
        bad = TEXT.replace("20261221", "20261399")
        with caplog.at_level(logging.DEBUG, logger="mjooln.core.atom"):
            assert not Atom.matches(bad)
        assert caplog.records == []

    def test_is_way(self):
        assert Atom.is_way("a__b_c")
        assert not Atom.is_way("a___b")
        assert not Atom.is_way(None)  # type: ignore[arg-type]


class TestObject:
    def test_immutable(self):
        a = Atom("a")
        with pytest.raises(AttributeError):
            a.foo = 1  # type: ignore[attr-defined]
        with pytest.raises(AttributeError):
            del a._way

    def test_not_a_str(self):
        assert not isinstance(Atom("a"), str)

    def test_repr_evaluates(self):
        a = Atom.parse(TEXT)
        assert eval(repr(a), {"Atom": Atom}) == a

    def test_pickle(self):
        a = Atom.parse(TEXT)
        assert pickle.loads(pickle.dumps(a)) == a

    def test_eq_other_type(self):
        assert Atom.parse(TEXT) != TEXT

    def test_usable_as_key(self):
        assert {Atom.parse(TEXT): 1}[Atom.parse(TEXT)] == 1


class TestReplace:
    def test_keeps_the_other_parts(self):
        a = Atom("a__b")
        t = a.time + timedelta(seconds=1)
        b = a.replace(way="b__a", time=t)
        assert (b.way, b.time, b.space) == ("b__a", t, a.space)
        assert a.replace(space=uuid.uuid4()).way == a.way

    def test_nothing_replaced_is_equal(self):
        a = Atom("a__b")
        assert a.replace() == a

    def test_new_parts_are_checked(self):
        a = Atom("a__b")
        with pytest.raises(AtomError):
            a.replace(way="Not_valid")
        with pytest.raises(AtomError):
            a.replace(time=datetime(2026, 1, 1))
        with pytest.raises(AtomError):
            a.replace(space="not-a-uuid")

    def test_keyword_only(self):
        with pytest.raises(TypeError):
            Atom("a").replace("b")  # type: ignore[misc]

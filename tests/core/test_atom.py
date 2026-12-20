# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime, timezone

import pytest

from mjooln.core.atom import Atom


UTC = timezone.utc
TS = datetime(2020, 5, 12, 0, 0, 0, tzinfo=UTC)
TS_STR = "20200512TZ"
SERIALIZED = f"{TS_STR}___sensor___AB12"
SERIALIZED_SET = f"{TS_STR}S___sensor___AB12"

TS_SEC = datetime(2020, 5, 12, 12, 9, 6, tzinfo=UTC)
TS_SEC_STR = "20200512T120906Z"
TS_MICRO = datetime(2020, 5, 12, 12, 9, 6, 123456, tzinfo=UTC)
TS_MICRO_STR = "20200512T120906u123456Z"


class TestAtomConstruction:
    def test_way_only_generates_time_and_space(self):
        a = Atom("sensor")
        assert a.way == "sensor"
        assert isinstance(a.time, datetime)
        assert a.time.tzinfo == UTC
        assert Atom._SPACE_RE.fullmatch(a.space)

    def test_way_and_space(self):
        a = Atom("sensor", "AB12")
        assert a.way == "sensor"
        assert a.space == "AB12"

    def test_way_and_datetime(self):
        a = Atom("sensor", TS)
        assert a.time == TS
        assert Atom._SPACE_RE.fullmatch(a.space)

    def test_way_and_epoch_float(self):
        epoch = TS.timestamp()
        a = Atom("sensor", epoch)
        assert a.time == TS

    def test_way_and_epoch_int(self):
        epoch = int(TS.timestamp())
        a = Atom("sensor", epoch)
        assert a.time == TS

    def test_way_time_space_explicit(self):
        a = Atom("sensor", TS_STR, "AB12")
        assert str(a) == SERIALIZED_SET

    def test_serialized_string(self):
        a = Atom(SERIALIZED)
        assert a.way == "sensor"
        assert a.space == "AB12"
        assert a.time == TS

    def test_argument_order_irrelevant(self):
        a = Atom("AB12", TS, "sensor")
        b = Atom("sensor", TS, "AB12")
        assert a == b


class TestAtomTimeForms:
    @pytest.mark.parametrize(
        "form",
        ["20200512TZ", "20200512T000000Z", "20200512T000000u000000Z"],
    )
    def test_short_forms_canonicalize(self, form):
        a = Atom("sensor", form, "AB12")
        assert str(a) == SERIALIZED_SET

    @pytest.mark.parametrize(
        "ts, expected",
        [
            (TS, TS_STR),
            (TS_SEC, TS_SEC_STR),
            (TS_MICRO, TS_MICRO_STR),
        ],
    )
    def test_output_shortest_lossless(self, ts, expected):
        a = Atom("sensor", ts, "AB12")
        assert a.timestr == f"{expected}S"
        assert str(a) == f"{expected}S___sensor___AB12"

    def test_datetime_epoch_string_equivalent(self):
        from_dt = Atom("sensor", TS, "AB12")
        from_epoch = Atom("sensor", TS.timestamp(), "AB12")
        from_str = Atom("sensor", TS_STR, "AB12")
        assert from_dt == from_epoch == from_str

    def test_naive_datetime_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", datetime(2020, 5, 12))

    def test_non_utc_datetime_converted(self):
        from datetime import timedelta

        other = timezone(timedelta(hours=2))
        aware = datetime(2020, 5, 12, 2, 0, 0, tzinfo=other)
        a = Atom("sensor", aware, "AB12")
        assert a.time == TS


class TestAtomTimeMarker:
    def test_generated_time_is_auto(self):
        a = Atom("sensor")
        assert a.auto
        assert not a.timestr.endswith("S")
        assert a.timestr.endswith("Z")

    @pytest.mark.parametrize("time", [TS, TS.timestamp(), TS_STR, TS_STR + "S"])
    def test_time_argument_is_set(self, time):
        a = Atom("sensor", time, "AB12")
        assert not a.auto
        assert str(a) == SERIALIZED_SET

    def test_set_time_equal_to_now_is_still_set(self):
        assert not Atom("sensor", datetime.now(UTC)).auto

    def test_serialized_plain_z_is_auto(self):
        a = Atom(SERIALIZED)
        assert a.auto
        assert str(a) == SERIALIZED

    def test_serialized_marker_is_kept(self):
        a = Atom(SERIALIZED_SET)
        assert not a.auto
        assert a.time == TS
        assert str(a) == SERIALIZED_SET

    @pytest.mark.parametrize("ts_str", [TS_STR, TS_SEC_STR, TS_MICRO_STR])
    @pytest.mark.parametrize("marker", ["", "S"])
    def test_roundtrip(self, ts_str, marker):
        a = Atom(f"{ts_str}{marker}___sensor___AB12")
        assert a.auto == (marker == "")
        assert Atom(str(a)) == a
        assert str(a) == f"{ts_str}{marker}___sensor___AB12"

    def test_marker_is_part_of_identity(self):
        auto = Atom(SERIALIZED)
        set_ = Atom("sensor", TS_STR, "AB12")
        assert auto.time == set_.time
        assert auto != set_
        assert len({auto, set_}) == 2

    def test_sorting_time_first_then_marker(self):
        early_set = Atom("sensor", "20200101TZ", "AB12")
        late_auto = Atom("20210101TZ___sensor___AB12")
        assert sorted([late_auto, early_set]) == [early_set, late_auto]

    def test_marker_with_bare_time_and_serialized_raises(self):
        with pytest.raises(ValueError):
            Atom(SERIALIZED_SET, TS_STR)

    @pytest.mark.parametrize(
        "bad", ["20200512TZX", "20200512TZSS", "20200512TZs", "20200512TSZ"]
    )
    def test_invalid_marker_rejected(self, bad):
        assert not Atom.matches(f"{bad}___sensor___AB12")

    def test_scanners_find_both_markers(self):
        a1 = Atom("20200101TZ___sensor___AB12")
        a2 = Atom("sensor", "20210101TZ", "CD34")
        text = f"first {a1} then {a2}"
        assert Atom.matches(str(a2))
        assert Atom.find(text) == [a1, a2]

    def test_coerce_time_hook_runs_for_set_marker(self):
        class TruncatedAtom(Atom):
            @classmethod
            def _coerce_time(cls, time: datetime) -> datetime:
                return time.replace(microsecond=0)

        a = TruncatedAtom("20200512T120906u123456ZS___sensor___AB12")
        assert a.time.microsecond == 0
        assert not a.auto


class TestAtomDuplicates:
    def test_two_ways_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", "another")

    def test_two_spaces_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", "AB12", "CD34")

    def test_datetime_and_time_string_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", TS, TS_STR)

    def test_two_datetimes_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", TS, TS)

    def test_epoch_and_datetime_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", TS, TS.timestamp())

    def test_serialized_plus_key_raises(self):
        with pytest.raises(ValueError):
            Atom(SERIALIZED, "another")


class TestAtomValidation:
    def test_missing_way_raises(self):
        with pytest.raises(ValueError):
            Atom("AB12")  # only a space

    def test_unrecognized_string_raises(self):
        with pytest.raises(ValueError):
            Atom("Not A Valid Token!")

    def test_unsupported_type_raises(self):
        with pytest.raises(TypeError):
            Atom("sensor", object())

    def test_bool_rejected(self):
        with pytest.raises(TypeError):
            Atom("sensor", True)


class TestAtomProperties:
    def test_timestr_is_canonical(self):
        a = Atom("sensor", "20200512T000000u000000Z", "AB12")
        assert a.timestr == f"{TS_STR}S"

    def test_time_returns_aware_datetime(self):
        a = Atom("sensor", TS, "AB12")
        assert a.time.tzinfo == UTC

    def test_strands_single_strand(self):
        a = Atom("sensor", "AB12")
        assert a.strands == ["sensor"]

    def test_strands_multiple_strands(self):
        a = Atom("sensor__temperature__humidity", "AB12")
        assert a.strands == ["sensor", "temperature", "humidity"]

    def test_words_single_strand_single_word(self):
        a = Atom("sensor", "AB12")
        assert a.words == [["sensor"]]

    def test_words_single_strand_multiple_words(self):
        a = Atom("my_sensor", "AB12")
        assert a.words == [["my", "sensor"]]

    def test_words_multiple_strands_multiple_words(self):
        a = Atom("my_sensor__my_temperature__my_humidity", "AB12")
        assert a.words == [
            ["my", "sensor"],
            ["my", "temperature"],
            ["my", "humidity"],
        ]


class TestAtomImmutability:
    def test_set_attr_raises(self):
        a = Atom("sensor", "AB12")
        with pytest.raises(AttributeError):
            a._way = "x"

    def test_del_attr_raises(self):
        a = Atom("sensor", "AB12")
        with pytest.raises(AttributeError):
            del a._way

    def test_not_a_str(self):
        a = Atom("sensor", "AB12")
        assert not isinstance(a, str)


class TestAtomGlass:
    def test_glass_returns_same_instance(self):
        a = Atom("sensor", "AB12")
        assert Atom(a) is a


class TestAtomDunders:
    def test_str_roundtrip(self):
        a = Atom(SERIALIZED)
        assert str(a) == SERIALIZED

    def test_repr(self):
        a = Atom(SERIALIZED)
        assert repr(a) == f"Atom({SERIALIZED!r})"

    def test_equality_and_hash(self):
        a = Atom(SERIALIZED)
        b = Atom(str(a))
        assert a == b
        assert hash(a) == hash(b)
        assert len({a, b}) == 1

    def test_eq_other_type(self):
        a = Atom(SERIALIZED)
        assert a != SERIALIZED
        assert (a == 42) is False

    def test_sorting(self):
        early = Atom("sensor", "20200101TZ", "AB12")
        late = Atom("sensor", "20210101TZ", "AB12")
        assert sorted([late, early]) == [early, late]

    def test_sorting_mixed_width_is_chronological(self):
        # Midnight (short form) must sort before one second later
        # (long form), even though lexicographic string order disagrees.
        midnight = Atom("sensor", "20200512TZ", "AB12")
        one_sec = Atom("sensor", "20200512T000001Z", "AB12")
        assert str(midnight) > str(one_sec)  # string order is wrong
        assert midnight < one_sec  # atom order is chronological
        assert sorted([one_sec, midnight]) == [midnight, one_sec]


class TestAtomGeneratedSpace:
    def test_generated_space_matches_regex(self):
        a = Atom("sensor")
        assert Atom._SPACE_RE.fullmatch(a.space)

    def test_generated_spaces_unique(self):
        spaces = {Atom("sensor").space for _ in range(100)}
        assert len(spaces) == 100


class TestAtomWayRegex:
    def test_double_underscore_allowed(self):
        # double underscore is the strand separator — must be accepted
        a = Atom("sensor__temperature")
        assert a.way == "sensor__temperature"

    def test_triple_underscore_rejected(self):
        # triple underscore is the class separator — must be rejected
        with pytest.raises(ValueError):
            Atom("sensor___bad")

    def test_four_underscores_rejected(self):
        with pytest.raises(ValueError):
            Atom("a____b")

    def test_leading_underscore_rejected(self):
        with pytest.raises(ValueError):
            Atom("_sensor")

    def test_trailing_underscore_rejected(self):
        with pytest.raises(ValueError):
            Atom("sensor_")


class TestAtomScanners:
    def test_matches_serialized(self):
        assert Atom.matches(SERIALIZED)

    def test_matches_rejects_plain_string(self):
        assert not Atom.matches("sensor")
        assert not Atom.matches("not an atom")

    def test_found_in(self):
        a = Atom(SERIALIZED)
        assert Atom.found_in(f"here: {a}")
        assert not Atom.found_in("nothing here")

    def test_find(self):
        a1 = Atom("sensor", "20200101TZ", "AB12")
        a2 = Atom("sensor", "20210101TZ", "CD34")
        text = f"first {a1} then {a2}"
        found = Atom.find(text)
        assert found == [a1, a2]

    def test_find_one(self):
        a = Atom(SERIALIZED)
        found = Atom.find_one(f"here: {a}")
        assert found == a

    def test_find_one_none_raises(self):
        with pytest.raises(ValueError):
            Atom.find_one("nothing here")

    def test_find_one_multiple_raises(self):
        a1 = Atom("sensor", "20200101TZ", "AB12")
        a2 = Atom("sensor", "20210101TZ", "CD34")
        with pytest.raises(ValueError):
            Atom.find_one(f"{a1} and {a2}")


class TestAtomSubclassing:
    def test_init_subclass_recompiles_regex(self):
        class StrictAtom(Atom):
            WAY_REGEX = r"[a-z]+"  # letters only, no underscores

        # The compiled regex must reflect the subclass override
        assert StrictAtom._WAY_RE.fullmatch("sensor") is not None
        assert StrictAtom._WAY_RE.fullmatch("sensor__temp") is None

    def test_subclass_rejects_base_way(self):
        class StrictAtom(Atom):
            WAY_REGEX = r"[a-z]+"

        with pytest.raises(ValueError):
            StrictAtom("sensor__temp")  # double underscore not in [a-z]+

    def test_subclass_accepts_valid_way(self):
        class StrictAtom(Atom):
            WAY_REGEX = r"[a-z]+"

        a = StrictAtom("sensor")
        assert a.way == "sensor"

    def test_error_hook(self):
        class MyError(Exception):
            pass

        class MyAtom(Atom):
            _ERROR = MyError

        with pytest.raises(MyError):
            MyAtom.find_one("nothing here")

    def test_default_space_hook(self):
        class PrefixAtom(Atom):
            @classmethod
            def _default_space(cls) -> str:
                return "PREFIX_" + cls._generate_id()[:6]

        a = PrefixAtom("sensor")
        assert a.space.startswith("PREFIX_")

    def test_coerce_way_hook(self):
        class UpperAtom(Atom):
            # Store way as-is but uppercase it via coerce (contrived example)
            WAY_REGEX = r"[a-z]+"

            @classmethod
            def _coerce_way(cls, way: str) -> str:
                return way  # identity here; Molecule would return Way(way)

        a = UpperAtom("sensor")
        assert a.way == "sensor"

    def test_coerce_time_hook(self):
        class TruncatedAtom(Atom):
            @classmethod
            def _coerce_time(cls, time: datetime) -> datetime:
                return time.replace(microsecond=0)

        a = TruncatedAtom("sensor", datetime.now(timezone.utc))
        assert a.time.microsecond == 0

    def test_coerce_time_hook_runs_for_epoch(self):
        class TruncatedAtom(Atom):
            @classmethod
            def _coerce_time(cls, time: datetime) -> datetime:
                return time.replace(microsecond=0)

        a = TruncatedAtom("sensor", 1589241600.123456)
        assert a.time.microsecond == 0

    def test_coerce_time_hook_runs_for_time_string(self):
        class TruncatedAtom(Atom):
            @classmethod
            def _coerce_time(cls, time: datetime) -> datetime:
                return time.replace(microsecond=0)

        a = TruncatedAtom("sensor", "20200512T120906u123456Z")
        assert a.time.microsecond == 0

    def test_coerce_time_hook_runs_for_serialized_atom(self):
        class TruncatedAtom(Atom):
            @classmethod
            def _coerce_time(cls, time: datetime) -> datetime:
                return time.replace(microsecond=0)

        serialized = "20200512T120906u123456Z___sensor___AB12"
        a = TruncatedAtom(serialized)
        assert a.time.microsecond == 0

    def test_coerce_time_hook_not_called_for_default_time(self):
        calls = []

        class TrackedAtom(Atom):
            @classmethod
            def _coerce_time(cls, time: datetime) -> datetime:
                calls.append(time)
                return time

        TrackedAtom("sensor")
        assert calls == []

    def test_subclass_scanners_are_specialized(self):
        """find/find_one on a subclass only return that subclass's atoms."""

        class NarrowAtom(Atom):
            WAY_REGEX = r"[a-z]+"  # no underscores

        wide = Atom("sensor__temp", "20200101TZ", "AB12")
        narrow = NarrowAtom("sensor", "20200101TZ", "AB12")
        text = f"{wide} and {narrow}"

        # NarrowAtom.find should only pick up atoms whose way matches [a-z]+
        found_narrow = NarrowAtom.find(text)
        assert narrow in found_narrow
        # wide atom's way "sensor__temp" does NOT match [a-z]+, so it won't
        # appear as a NarrowAtom match (the way portion fails the narrow regex)
        assert not any(a.way == "sensor__temp" for a in found_narrow)


class TestImpossibleDates:
    """Security review F9: a name with the atom form but an impossible
    date is not an atom."""

    BAD = "20269920T120000Z___a___AB"

    def test_matches_is_false(self):
        assert not Atom.matches(self.BAD)

    def test_constructing_raises_value_error(self):
        with pytest.raises(ValueError, match="invalid time string"):
            Atom(self.BAD)

    def test_valid_atom_still_matches(self):
        assert Atom.matches("20261220T120000Z___a___AB")

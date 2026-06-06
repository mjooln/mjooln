from datetime import datetime, timezone

import pytest

from mjooln.core.atom import Atom


UTC = timezone.utc
TS = datetime(2020, 5, 12, 0, 0, 0, tzinfo=UTC)
TS_STR = "20200512TZ"
SERIALIZED = f"{TS_STR}___sensor___AB12"

TS_SEC = datetime(2020, 5, 12, 12, 9, 6, tzinfo=UTC)
TS_SEC_STR = "20200512T120906Z"
TS_MICRO = datetime(2020, 5, 12, 12, 9, 6, 123456, tzinfo=UTC)
TS_MICRO_STR = "20200512T120906u123456Z"


class TestAtomConstruction:
    def test_key_only_generates_utc_and_id(self):
        a = Atom("sensor")
        assert a.key == "sensor"
        assert isinstance(a.utc, datetime)
        assert a.utc.tzinfo == UTC
        assert Atom._ID_RE.fullmatch(a.id)

    def test_key_and_id(self):
        a = Atom("sensor", "AB12")
        assert a.key == "sensor"
        assert a.id == "AB12"

    def test_key_and_datetime(self):
        a = Atom("sensor", TS)
        assert a.utc == TS
        assert Atom._ID_RE.fullmatch(a.id)

    def test_key_and_epoch_float(self):
        epoch = TS.timestamp()
        a = Atom("sensor", epoch)
        assert a.utc == TS

    def test_key_and_epoch_int(self):
        epoch = int(TS.timestamp())
        a = Atom("sensor", epoch)
        assert a.utc == TS

    def test_key_utc_id_explicit(self):
        a = Atom("sensor", TS_STR, "AB12")
        assert str(a) == SERIALIZED

    def test_serialized_string(self):
        a = Atom(SERIALIZED)
        assert a.key == "sensor"
        assert a.id == "AB12"
        assert a.utc == TS

    def test_argument_order_irrelevant(self):
        a = Atom("AB12", TS, "sensor")
        b = Atom("sensor", TS, "AB12")
        assert a == b


class TestAtomUtcForms:
    @pytest.mark.parametrize(
        "form",
        ["20200512TZ", "20200512T000000Z", "20200512T000000u000000Z"],
    )
    def test_short_forms_canonicalize(self, form):
        a = Atom("sensor", form, "AB12")
        assert str(a) == SERIALIZED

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
        assert a.utcstr == expected
        assert str(a) == f"{expected}___sensor___AB12"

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
        assert a.utc == TS


class TestAtomDuplicates:
    def test_two_keys_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", "another")

    def test_two_ids_raises(self):
        with pytest.raises(ValueError):
            Atom("sensor", "AB12", "CD34")

    def test_datetime_and_utc_string_raises(self):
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
    def test_missing_key_raises(self):
        with pytest.raises(ValueError):
            Atom("AB12")  # only an id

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
    def test_utcstr_is_canonical(self):
        a = Atom("sensor", "20200512T000000u000000Z", "AB12")
        assert a.utcstr == TS_STR

    def test_utc_returns_aware_datetime(self):
        a = Atom("sensor", TS, "AB12")
        assert a.utc.tzinfo == UTC


class TestAtomImmutability:
    def test_set_attr_raises(self):
        a = Atom("sensor", "AB12")
        with pytest.raises(AttributeError):
            a._key = "x"

    def test_del_attr_raises(self):
        a = Atom("sensor", "AB12")
        with pytest.raises(AttributeError):
            del a._key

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
        b = Atom("sensor", "20200512TZ", "AB12")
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


class TestAtomGeneratedId:
    def test_generated_id_matches_regex(self):
        a = Atom("sensor")
        assert Atom._ID_RE.fullmatch(a.id)

    def test_generated_ids_unique(self):
        ids = {Atom("sensor").id for _ in range(100)}
        assert len(ids) == 100


class TestAtomKeyRegex:
    def test_double_underscore_allowed(self):
        # double underscore is the strand separator — must be accepted
        a = Atom("sensor__temperature")
        assert a.key == "sensor__temperature"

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
            KEY_REGEX = r"[a-z]+"  # letters only, no underscores

        # The compiled regex must reflect the subclass override
        assert StrictAtom._KEY_RE.fullmatch("sensor") is not None
        assert StrictAtom._KEY_RE.fullmatch("sensor__temp") is None

    def test_subclass_rejects_base_key(self):
        class StrictAtom(Atom):
            KEY_REGEX = r"[a-z]+"

        with pytest.raises(ValueError):
            StrictAtom("sensor__temp")  # double underscore not in [a-z]+

    def test_subclass_accepts_valid_key(self):
        class StrictAtom(Atom):
            KEY_REGEX = r"[a-z]+"

        a = StrictAtom("sensor")
        assert a.key == "sensor"

    def test_error_hook(self):
        class MyError(Exception):
            pass

        class MyAtom(Atom):
            _ERROR = MyError

        with pytest.raises(MyError):
            MyAtom.find_one("nothing here")

    def test_default_id_hook(self):
        class PrefixAtom(Atom):
            @classmethod
            def _default_id(cls) -> str:
                return "PREFIX_" + cls._generate_id()[:6]

        a = PrefixAtom("sensor")
        assert a.id.startswith("PREFIX_")

    def test_coerce_key_hook(self):
        class UpperAtom(Atom):
            # Store key as-is but uppercase it via coerce (contrived example)
            KEY_REGEX = r"[a-z]+"

            @classmethod
            def _coerce_key(cls, key: str) -> str:
                return key  # identity here; Molecule would return Way(key)

        a = UpperAtom("sensor")
        assert a.key == "sensor"

    def test_subclass_scanners_are_specialized(self):
        """find/find_one on a subclass only return that subclass's atoms."""

        class NarrowAtom(Atom):
            KEY_REGEX = r"[a-z]+"  # no underscores

        wide = Atom("sensor__temp", "20200101TZ", "AB12")
        narrow = NarrowAtom("sensor", "20200101TZ", "AB12")
        text = f"{wide} and {narrow}"

        # NarrowAtom.find should only pick up atoms whose key matches [a-z]+
        found_narrow = NarrowAtom.find(text)
        assert narrow in found_narrow
        # wide atom's key "sensor__temp" does NOT match [a-z]+, so it won't
        # appear as a NarrowAtom match (the key portion fails the narrow regex)
        assert not any(a.key == "sensor__temp" for a in found_narrow)

from datetime import datetime, timezone

import pytest

from mjooln.core import AtomError
from mjooln.primitives import Way, Space, Time
from mjooln.molecule import Molecule


UTC = timezone.utc
TS = datetime(2020, 5, 12, 0, 0, 0, tzinfo=UTC)
TS_STR = "20200512TZ"
SPACE_STR = "AB12"
SERIALIZED = f"{TS_STR}___sensor__temperature___{SPACE_STR}"


class TestMoleculeConstruction:
    def test_key_only(self):
        m = Molecule("sensor")
        assert m.key == "sensor"
        assert isinstance(m.way, Way)
        assert isinstance(m.time, Time)
        assert isinstance(m.space, Space)

    def test_multi_strand_key(self):
        m = Molecule("sensor__temperature")
        assert m.way == Way("sensor__temperature")

    def test_with_explicit_time(self):
        m = Molecule("sensor", TS)
        assert m.utc == TS
        assert m.time == Time(TS)

    def test_with_explicit_space(self):
        m = Molecule("sensor", SPACE_STR)
        assert m.space == Space(SPACE_STR)

    def test_all_parts_explicit(self):
        m = Molecule("sensor__temperature", TS_STR, SPACE_STR)
        assert str(m) == SERIALIZED

    def test_from_serialized_string(self):
        m = Molecule(SERIALIZED)
        assert m.way == Way("sensor__temperature")
        assert m.utc == TS
        assert m.space == Space(SPACE_STR)

    def test_argument_order_irrelevant(self):
        a = Molecule(SPACE_STR, TS, "sensor__temperature")
        b = Molecule("sensor__temperature", TS, SPACE_STR)
        assert a == b

    def test_glass_pattern(self):
        m = Molecule("sensor")
        assert Molecule(m) is m

    def test_epoch_as_time(self):
        m = Molecule("sensor", TS.timestamp(), SPACE_STR)
        assert m.utc == TS


class TestMoleculeTypedProperties:
    def test_way_type(self):
        m = Molecule("sensor__temperature", TS_STR, SPACE_STR)
        assert isinstance(m.way, Way)
        assert str(m.way) == "sensor__temperature"

    def test_time_type(self):
        m = Molecule("sensor", TS_STR, SPACE_STR)
        assert isinstance(m.time, Time)
        assert m.time == Time(TS)

    def test_space_type(self):
        m = Molecule("sensor", TS_STR, SPACE_STR)
        assert isinstance(m.space, Space)
        assert str(m.space) == SPACE_STR

    def test_way_equals_key(self):
        m = Molecule("sensor__temperature")
        assert str(m.way) == m.key

    def test_space_equals_id(self):
        m = Molecule("sensor", TS_STR, SPACE_STR)
        assert str(m.space) == m.id


class TestMoleculeValidation:
    def test_invalid_key_raises(self):
        # uppercase is not a valid key
        with pytest.raises((ValueError, Exception)):
            Molecule("Sensor")

    def test_triple_underscore_key_raises(self):
        with pytest.raises(ValueError):
            Molecule("bad___key")

    def test_missing_key_raises(self):
        with pytest.raises(ValueError):
            Molecule(SPACE_STR)  # only an id, no key

    def test_scanner_errors_are_atom_error(self):
        with pytest.raises(AtomError):
            Molecule.find_one("nothing here")


class TestMoleculeSerializion:
    def test_to_dict(self):
        m = Molecule("sensor__temperature", TS, SPACE_STR)
        d = m.to_dict()
        assert d["way"] == "sensor__temperature"
        assert d["space"] == SPACE_STR
        assert "time" in d

    def test_from_dict_roundtrip(self):
        m = Molecule("sensor__temperature", TS, SPACE_STR)
        d = m.to_dict()
        m2 = Molecule.from_dict(d)
        assert m == m2
        assert isinstance(m2.way, Way)
        assert isinstance(m2.time, Time)
        assert isinstance(m2.space, Space)

    def test_str_roundtrip(self):
        m = Molecule(SERIALIZED)
        assert str(m) == SERIALIZED


class TestMoleculeComparison:
    def test_equality(self):
        m1 = Molecule("sensor__temperature", TS_STR, SPACE_STR)
        m2 = Molecule("sensor__temperature", TS_STR, SPACE_STR)
        assert m1 == m2

    def test_inequality_different_key(self):
        m1 = Molecule("alpha", TS_STR, SPACE_STR)
        m2 = Molecule("beta", TS_STR, SPACE_STR)
        assert m1 != m2

    def test_hashable(self):
        m = Molecule("sensor", TS_STR, SPACE_STR)
        d = {m: "value"}
        assert d[m] == "value"

    def test_sort_chronological(self):
        m1 = Molecule("sensor", "20200101TZ", SPACE_STR)
        m2 = Molecule("sensor", "20200601TZ", SPACE_STR)
        m3 = Molecule("sensor", "20210101TZ", SPACE_STR)
        assert sorted([m3, m1, m2]) == [m1, m2, m3]


class TestMoleculeScanners:
    def test_matches(self):
        assert Molecule.matches(SERIALIZED)
        assert not Molecule.matches("sensor")

    def test_found_in(self):
        m = Molecule(SERIALIZED)
        assert Molecule.found_in(f"here: {m}")
        assert not Molecule.found_in("nothing here")

    def test_find(self):
        m1 = Molecule("alpha", "20200101TZ", SPACE_STR)
        m2 = Molecule("beta", "20210101TZ", SPACE_STR)
        text = f"first {m1} then {m2}"
        found = Molecule.find(text)
        assert found == [m1, m2]

    def test_find_one(self):
        m = Molecule(SERIALIZED)
        found = Molecule.find_one(f"here: {m}")
        assert found == m
        assert isinstance(found, Molecule)

    def test_find_one_none_raises_atom_error(self):
        with pytest.raises(AtomError):
            Molecule.find_one("nothing here")

    def test_find_one_multiple_raises_atom_error(self):
        m1 = Molecule("alpha", "20200101TZ", SPACE_STR)
        m2 = Molecule("beta", "20210101TZ", SPACE_STR)
        with pytest.raises(AtomError):
            Molecule.find_one(f"{m1} and {m2}")


class TestMoleculeImmutability:
    def test_set_attr_raises(self):
        m = Molecule("sensor")
        with pytest.raises(AttributeError):
            m._key = "x"

    def test_repr(self):
        m = Molecule(SERIALIZED)
        assert repr(m) == f"Molecule({SERIALIZED!r})"


class TestMoleculesCollection:
    def test_filter_by_way(self):
        from mjooln.molecule import Molecules

        m1 = Molecule("sensor__temperature", "20200101TZ", "AB12")
        m2 = Molecule("sensor__humidity", "20200101TZ", "CD34")
        m3 = Molecule("sensor__temperature", "20200102TZ", "EF56")

        molecules = Molecules([m1, m2, m3])
        filtered = molecules.filter(strands="sensor__temperature")
        assert len(filtered) == 2
        assert m1 in filtered
        assert m3 in filtered
        assert m2 not in filtered

    def test_filter_by_way_object(self):
        from mjooln.molecule import Molecules
        from mjooln.primitives import Way

        m1 = Molecule("sensor__temperature", "20200101TZ", "AB12")
        m2 = Molecule("sensor__humidity", "20200101TZ", "CD34")

        molecules = Molecules([m1, m2])
        filtered = molecules.filter(strands=Way("sensor__temperature"))
        assert len(filtered) == 1
        assert m1 in filtered

    def test_filter_none_returns_all(self):
        from mjooln.molecule import Molecules

        m1 = Molecule("sensor", "20200101TZ", "AB12")
        m2 = Molecule("meter", "20200101TZ", "CD34")

        molecules = Molecules([m1, m2])
        filtered = molecules.filter()
        assert len(filtered) == 2

    def test_filter_no_match(self):
        from mjooln.molecule import Molecules

        m1 = Molecule("sensor", "20200101TZ", "AB12")
        m2 = Molecule("meter", "20200101TZ", "CD34")

        molecules = Molecules([m1, m2])
        filtered = molecules.filter(strands="nonexistent")
        assert len(filtered) == 0

    def test_keys(self):
        from mjooln.molecule import Molecules
        from mjooln.primitives import Way

        m1 = Molecule("sensor__temperature", "20200101TZ", "AB12")
        m2 = Molecule("sensor__humidity", "20200101TZ", "CD34")
        m3 = Molecule("sensor__temperature", "20200102TZ", "EF56")

        molecules = Molecules([m1, m2, m3])
        keys = molecules.keys()
        assert len(keys) == 3
        assert keys[0] == Way("sensor__temperature")
        assert keys[1] == Way("sensor__humidity")
        assert keys[2] == Way("sensor__temperature")

    def test_molecules_inherits_atoms(self):
        from mjooln.molecule import Molecules

        m1 = Molecule("sensor", "20200101TZ", "AB12")
        m2 = Molecule("meter", "20200101TZ", "CD34")

        molecules = Molecules([m1, m2])
        assert len(molecules) == 2
        assert m1 in molecules
        unique = molecules.unique()
        assert len(unique) == 2

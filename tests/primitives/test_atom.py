import pytest

from mjooln.core import PRIMITIVES__CLASS_SEPARATOR as CLASS_SEPARATOR
from mjooln.exception import AtomError
from mjooln import Atom, Identity, Strands, Zulu


class TestAtomCreation:

    def test_create_with_strands(self):
        a = Atom("test")
        assert isinstance(a, Atom)
        assert a.strands == Strands("test")
        assert isinstance(a.zulu, Zulu)
        assert isinstance(a.identity, Identity)

    def test_create_with_all_parts(self):
        s = Strands("user__admin")
        z = Zulu(2023, 10, 15)
        i = Identity.generate()
        a = Atom(s, zulu=z, identity=i)
        assert a.strands == s
        assert a.zulu == z
        assert a.identity == i

    def test_glass_pattern(self):
        a = Atom("test")
        assert Atom(a) is a

    def test_str_format(self):
        s = Strands("test")
        z = Zulu(2020, 1, 1)
        i = Identity.generate()
        a = Atom(s, zulu=z, identity=i)
        expected = f"{z}{CLASS_SEPARATOR}{s}{CLASS_SEPARATOR}{i}"
        assert str(a) == expected


class TestAtomSeed:

    def test_is_seed(self):
        astr = "20200824T114429u214542Z___test___12B6F700_7D40_4EEB_B688_3389AB95AC53"
        assert Atom.is_seed(astr)

    def test_is_seed_invalid(self):
        assert not Atom.is_seed("not an atom")
        # Missing hex char in identity
        assert not Atom.is_seed(
            "20200824T114429u214542Z___test___12B6F00_7D40_4EEB_B688_3389AB95AC53"
        )
        # Wrong separator count
        assert not Atom.is_seed(
            "20200824T114429u214542Z__test___12B6F700_7D40_4EEB_B688_3389AB95AC53"
        )

    def test_from_seed(self):
        astr = "20200824T114429u214542Z___test___12B6F700_7D40_4EEB_B688_3389AB95AC53"
        a = Atom.from_seed(astr)
        assert a.strands == Strands("test")
        assert a.zulu == Zulu(2020, 8, 24, 11, 44, 29, 214542)
        assert str(a) == astr

    def test_from_seed_invalid_raises(self):
        with pytest.raises(AtomError):
            Atom.from_seed("not an atom")

    def test_seed_in(self):
        a = Atom("test")
        assert Atom.seed_in(f"text {a} here")
        assert not Atom.seed_in("no atom here")

    def test_find_seed(self):
        a = Atom("test", zulu=Zulu(2020, 1, 1))
        found = Atom.find_seed(f"text {a} here")
        assert found == a

    def test_find_seeds(self):
        a1 = Atom("alpha")
        a2 = Atom("beta")
        text = f"both {a1} and {a2}"
        found = Atom.find_seeds(text)
        assert len(found) == 2


class TestAtomDict:

    def test_to_dict(self):
        a = Atom("test", zulu=Zulu(2020, 1, 1))
        d = a.to_dict()
        assert d["strands"] == "test"
        assert d["zulu"] == a.zulu.iso()
        assert d["identity"] == str(a.identity)

    def test_from_dict_roundtrip(self):
        a = Atom("user__admin", zulu=Zulu(2023, 5, 10))
        d = a.to_dict()
        a2 = Atom.from_dict(d)
        assert a == a2


class TestAtomComparison:

    def test_equality(self):
        s = Strands("test")
        z = Zulu(2020, 1, 1)
        i = Identity.generate()
        a1 = Atom(s, zulu=z, identity=i)
        a2 = Atom(s, zulu=z, identity=i)
        assert a1 == a2

    def test_inequality(self):
        a1 = Atom("test")
        a2 = Atom("test")
        assert a1 != a2  # Different identity

    def test_hashable(self):
        a = Atom("test")
        d = {a: "value"}
        assert d[a] == "value"

    def test_sort_by_zulu(self):
        a1 = Atom("test", zulu=Zulu(2020, 1, 1))
        a2 = Atom("test", zulu=Zulu(2020, 1, 2))
        a3 = Atom("test", zulu=Zulu(2020, 1, 3))
        unordered = [a3, a1, a2]
        assert sorted(unordered) == [a1, a2, a3]

    def test_sort_by_strands(self):
        a1 = Atom("alpha", zulu=Zulu(2020, 1, 1))
        a2 = Atom("beta", zulu=Zulu(2020, 1, 1))
        a3 = Atom("gamma", zulu=Zulu(2020, 1, 1))
        unordered = [a3, a1, a2]
        assert sorted(unordered) == [a1, a2, a3]


class TestAtomParts:

    def test_parts_default(self):
        a = Atom("user__admin", zulu=Zulu(2023, 10, 15, 8, 30, 0))
        parts = a.parts()
        # Default: strands before datetimes, all date+time parts
        # Strands are split into individual Strand parts
        assert str(parts[0]) == "user"
        assert str(parts[1]) == "admin"
        assert "2023" in parts
        assert "10" in parts
        assert "15" in parts

    def test_parts_date_only(self):
        a = Atom("test", zulu=Zulu(2023, 10, 15))
        parts = a.parts(time_parts=slice(0, 0))
        assert "2023" in parts
        assert "10" in parts
        assert "15" in parts

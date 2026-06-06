import pytest

from mjooln.core import SpaceError
from mjooln import Space


class TestSpaceCreation:
    def test_generate(self):
        s = Space.generate()
        assert isinstance(s, Space)
        assert len(s) == 36  # 32 hex + 4 underscores

    def test_glass_pattern(self):
        s = Space.generate()
        assert Space(s) is s

    def test_from_seed_string(self):
        seed = "B92F736B_C59F_487C_861B_92A788CC385A"
        s = Space(seed)
        assert s == seed

    def test_open_format(self):
        # Space has the same openness as an Atom id
        assert Space("AB12") == "AB12"
        assert Space("A") == "A"

    def test_invalid_string(self):
        with pytest.raises(SpaceError):
            Space("Not a space")

    def test_double_underscore_rejected(self):
        with pytest.raises(SpaceError):
            Space("AB__CD")

    def test_leading_underscore_rejected(self):
        with pytest.raises(SpaceError):
            Space("_ABC")

    def test_repr(self):
        s = Space("B92F736B_C59F_487C_861B_92A788CC385A")
        assert repr(s) == "Space('B92F736B_C59F_487C_861B_92A788CC385A')"


class TestSpaceIs:
    def test_is_seed(self):
        assert Space.is_seed("B92F736B_C59F_487C_861B_92A788CC385A")
        assert not Space.is_seed("not a space")
        assert not Space.is_seed("b92f736b-c59f-487c-861b-92a788cc385a")


class TestSpaceSearch:
    def test_seed_in(self):
        s = Space.generate()
        assert Space.seed_in(f"some text {s} here")
        assert not Space.seed_in("no space here")

    def test_find_seeds(self):
        s1 = Space.generate()
        s2 = Space.generate()
        s3 = Space.generate()
        text = f"ids: {s1} and {s2} and {s3}"
        found = Space.find_seeds(text)
        assert found == [s1, s2, s3]

    def test_find_seeds_empty(self):
        assert Space.find_seeds("nothing here") == []

    def test_find_seed_single(self):
        s = Space.generate()
        text = f"one space {s} here"
        assert Space.find_seed(text) == s

    def test_find_seed_none_raises(self):
        with pytest.raises(SpaceError):
            Space.find_seed("no space here")

    def test_find_seed_multiple_raises(self):
        s1 = Space.generate()
        s2 = Space.generate()
        with pytest.raises(SpaceError):
            Space.find_seed(f"{s1} and {s2}")

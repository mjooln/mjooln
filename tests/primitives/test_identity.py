import pytest

from mjooln.exception import IdentityError
from mjooln import Identity


class TestIdentityCreation:

    def test_generate(self):
        i = Identity.generate()
        assert isinstance(i, Identity)
        assert len(i) == 36  # 32 hex + 4 underscores

    def test_glass_pattern(self):
        i = Identity.generate()
        assert Identity(i) is i

    def test_from_seed_string(self):
        seed = "B92F736B_C59F_487C_861B_92A788CC385A"
        i = Identity(seed)
        assert i == seed

    def test_invalid_string(self):
        with pytest.raises(IdentityError):
            Identity("Not an identity")

    def test_repr(self):
        i = Identity("B92F736B_C59F_487C_861B_92A788CC385A")
        assert repr(i) == "Identity('B92F736B_C59F_487C_861B_92A788CC385A')"


class TestIdentityFormats:

    def test_from_classic(self):
        classic = "b92f736b-c59f-487c-861b-92a788cc385a"
        i = Identity.from_classic(classic)
        assert i == "B92F736B_C59F_487C_861B_92A788CC385A"

    def test_classic_property(self):
        i = Identity("B92F736B_C59F_487C_861B_92A788CC385A")
        assert i.classic == "b92f736b-c59f-487c-861b-92a788cc385a"

    def test_from_compact(self):
        compact = "b92f736bc59f487c861b92a788cc385a"
        i = Identity.from_compact(compact)
        assert i == "B92F736B_C59F_487C_861B_92A788CC385A"

    def test_compact_property(self):
        i = Identity("B92F736B_C59F_487C_861B_92A788CC385A")
        assert i.compact == "b92f736bc59f487c861b92a788cc385a"

    def test_auto_detect_classic(self):
        classic = "b92f736b-c59f-487c-861b-92a788cc385a"
        i = Identity(classic)
        assert i == "B92F736B_C59F_487C_861B_92A788CC385A"

    def test_auto_detect_compact(self):
        compact = "b92f736bc59f487c861b92a788cc385a"
        i = Identity(compact)
        assert i == "B92F736B_C59F_487C_861B_92A788CC385A"


class TestIdentityIs:

    def test_is_seed(self):
        assert Identity.is_seed("B92F736B_C59F_487C_861B_92A788CC385A")
        assert not Identity.is_seed("not an id")
        assert not Identity.is_seed("b92f736b-c59f-487c-861b-92a788cc385a")

    def test_is_classic(self):
        assert Identity.is_classic("b92f736b-c59f-487c-861b-92a788cc385a")
        assert not Identity.is_classic("B92F736B_C59F_487C_861B_92A788CC385A")

    def test_is_compact(self):
        assert Identity.is_compact("b92f736bc59f487c861b92a788cc385a")
        assert not Identity.is_compact("B92F736B_C59F_487C_861B_92A788CC385A")


class TestIdentitySearch:

    def test_seed_in(self):
        i = Identity.generate()
        assert Identity.seed_in(f"some text {i} here")
        assert not Identity.seed_in("no id here")

    def test_find_seeds(self):
        i1 = Identity.generate()
        i2 = Identity.generate()
        i3 = Identity.generate()
        text = f"ids: {i1} and {i2} and {i3}"
        found = Identity.find_seeds(text)
        assert found == [i1, i2, i3]

    def test_find_seeds_empty(self):
        assert Identity.find_seeds("nothing here") == []

    def test_find_seed_single(self):
        i = Identity.generate()
        text = f"one id {i} here"
        assert Identity.find_seed(text) == i

    def test_find_seed_none_raises(self):
        with pytest.raises(IdentityError):
            Identity.find_seed("no id here")

    def test_find_seed_multiple_raises(self):
        i1 = Identity.generate()
        i2 = Identity.generate()
        with pytest.raises(IdentityError):
            Identity.find_seed(f"{i1} and {i2}")

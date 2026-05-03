import pytest

from mjooln.primitives.strand import Strand
from mjooln.primitives.strands import Strands
from mjooln.exception import BadStrands


class TestStrandsCreation:

    def test_valid_strands(self):
        s = Strands("user_one__user_two")
        assert s == "user_one__user_two"

    def test_single_strand(self):
        s = Strands("user_one")
        assert s == "user_one"

    def test_glass_pattern(self):
        s = Strands("user_one__user_two")
        assert Strands(s) is s

    def test_from_multiple_args(self):
        s = Strands("user_one", "user_two")
        assert s == "user_one__user_two"

    def test_from_tuple(self):
        s = Strands(("alpha", "beta_one"))
        assert s == "alpha__beta_one"

    def test_from_list(self):
        s = Strands(["first_part", "second_part"])
        assert s == "first_part__second_part"

    def test_invalid_triple_underscore(self):
        with pytest.raises(BadStrands):
            Strands("bad___value")

    def test_repr(self):
        assert repr(Strands("a__b")) == "Strands('a__b')"


class TestStrandsEmpty:

    def test_empty(self):
        s = Strands.empty()
        assert s == ""
        assert s.is_empty()

    def test_empty_is_falsy(self):
        assert not Strands.empty()


class TestStrandsParts:

    def test_parts_returns_strands(self):
        s = Strands("user_one__user_two__user_three")
        parts = s.parts()
        assert len(parts) == 3
        assert parts[0] == "user_one"
        assert parts[1] == "user_two"
        assert parts[2] == "user_three"
        assert all(isinstance(p, Strand) for p in parts)

    def test_parts_selector(self):
        s = Strands("a__b__c")
        assert s.parts(selector=0) == (Strand("a"),)
        assert s.parts(selector=-1) == (Strand("c"),)

    def test_parts_slice(self):
        s = Strands("a__b__c__d")
        assert s.parts(selector=slice(1, 3)) == (Strand("b"), Strand("c"))

    def test_parts_join(self):
        s = Strands("a__b__c")
        assert s.parts(join=True) == "a__b__c"

    def test_first_last(self):
        s = Strands("alpha__beta__gamma")
        assert s.first == "alpha"
        assert s.last == "gamma"

    def test_count(self):
        assert Strands("a__b__c").count == 3
        assert Strands("single").count == 1


class TestStrandsOperators:

    def test_add_strands(self):
        s1 = Strands("alpha")
        s2 = Strands("beta")
        result = s1 + s2
        assert isinstance(result, Strands)
        assert result == "alpha__beta"

    def test_add_strand_part(self):
        s = Strands("alpha__beta")
        result = s + Strand("gamma")
        assert isinstance(result, Strands)
        assert result == "alpha__beta__gamma"

    def test_sub_removes_trailing(self):
        s = Strands("alpha__beta__gamma")
        result = s - Strand("gamma")
        assert result == "alpha__beta"
        assert isinstance(result, Strands)

    def test_sub_no_match_returns_self(self):
        s = Strands("alpha__beta")
        result = s - Strand("other")
        assert result is s

    def test_invert_reverses(self):
        s = Strands("a__b__c")
        assert ~s == "c__b__a"


class TestStrandsSeed:

    def test_is_seed(self):
        assert Strands.is_seed("user_one__user_two")
        assert Strands.is_seed("single_strand")
        assert not Strands.is_seed("Invalid")
        assert not Strands.is_seed("")

    def test_find_seeds(self):
        # Strands regex also matches single words; use is_seed for validation
        results = Strands.find_seeds("alpha__beta")
        assert Strands("alpha__beta") in results

    def test_find_seed_exact(self):
        s = Strands.find_seed("user_one__user_two")
        assert s == "user_one__user_two"


class TestStrandsPromotion:

    def test_strand_plus_strand_gives_strands(self):
        s1 = Strand("user")
        s2 = Strand("admin")
        result = s1 + s2
        assert isinstance(result, Strands)
        assert result == "user__admin"


class TestStrandsUtilities:

    def test_filter(self):
        s = Strands("alpha__beta__gamma")
        result = s.filter(lambda p: str(p).startswith("a") or str(p).startswith("g"))
        assert result == "alpha__gamma"

    def test_unique(self):
        s = Strands("a__b__a__c")
        result = s.unique()
        assert result == "a__b__c"

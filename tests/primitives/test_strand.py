import pytest

from mjooln.primitives.strand import Strand
from mjooln.primitives.strands import Strands
from mjooln.primitives.word import Word
from mjooln.exception import BadStrand


class TestStrandCreation:

    def test_valid_strand(self):
        s = Strand("user_profile")
        assert s == "user_profile"
        assert isinstance(s, str)

    def test_single_word(self):
        s = Strand("user")
        assert s == "user"

    def test_glass_pattern(self):
        s = Strand("user_profile")
        assert Strand(s) is s

    def test_from_multiple_args(self):
        s = Strand("user", "profile")
        assert s == "user_profile"

    def test_from_tuple(self):
        s = Strand(("user", "profile", "data"))
        assert s == "user_profile_data"

    def test_from_list(self):
        s = Strand(["user", "profile"])
        assert s == "user_profile"

    def test_invalid_uppercase(self):
        with pytest.raises(BadStrand):
            Strand("User_Profile")

    def test_invalid_double_underscore(self):
        with pytest.raises(BadStrand):
            Strand("user__profile")

    def test_repr(self):
        assert repr(Strand("hello_world")) == "Strand('hello_world')"


class TestStrandEmpty:

    def test_empty(self):
        s = Strand.empty()
        assert s == ""
        assert s.is_empty()

    def test_empty_is_falsy(self):
        assert not Strand.empty()


class TestStrandParts:

    def test_parts_returns_words(self):
        s = Strand("user_profile_data")
        parts = s.parts()
        assert len(parts) == 3
        assert parts[0] == "user"
        assert parts[1] == "profile"
        assert parts[2] == "data"
        assert all(isinstance(p, Word) for p in parts)

    def test_parts_selector_int(self):
        s = Strand("a_b_c")
        assert s.parts(selector=0) == (Word("a"),)
        assert s.parts(selector=-1) == (Word("c"),)

    def test_parts_selector_slice(self):
        s = Strand("a_b_c_d")
        assert s.parts(selector=slice(1, 3)) == (Word("b"), Word("c"))

    def test_parts_join(self):
        s = Strand("a_b_c")
        assert s.parts(join=True) == "a_b_c"
        assert s.parts(selector=slice(0, 2), join=True) == "a_b"

    def test_first_last(self):
        s = Strand("user_profile_data")
        assert s.first == "user"
        assert s.last == "data"

    def test_count(self):
        assert Strand("a_b_c").count == 3
        assert Strand("single").count == 1


class TestStrandOperators:

    def test_add_strand_promotes_to_strands(self):
        s1 = Strand("user")
        s2 = Strand("profile")
        result = s1 + s2
        assert isinstance(result, Strands)
        assert result == "user__profile"

    def test_add_word_extends(self):
        s = Strand("user")
        result = s + Word("profile")
        assert isinstance(result, Strand)
        assert result == "user_profile"

    def test_sub_removes_trailing(self):
        s = Strand("user_profile_data")
        result = s - Word("data")
        assert result == "user_profile"
        assert isinstance(result, Strand)

    def test_sub_no_match_returns_self(self):
        s = Strand("user_profile")
        result = s - Word("other")
        assert result is s

    def test_invert_reverses(self):
        s = Strand("a_b_c")
        assert ~s == "c_b_a"


class TestStrandSeed:

    def test_is_seed(self):
        assert Strand.is_seed("user_profile")
        assert Strand.is_seed("single")
        assert not Strand.is_seed("User_Profile")
        assert not Strand.is_seed("")

    def test_find_seeds(self):
        # Single-word strings also match Strand regex
        results = Strand.find_seeds("user_one")
        assert Strand("user_one") in results

    def test_find_seed_exact(self):
        s = Strand.find_seed("user_profile")
        assert s == "user_profile"


class TestStrandUtilities:

    def test_filter(self):
        s = Strand("abc_def_ghi")
        result = s.filter(lambda w: str(w).startswith("a") or str(w).startswith("g"))
        assert result == "abc_ghi"

    def test_map(self):
        s = Strand("ab_cd_ef")
        # Reverse each word
        result = s.map(lambda w: str(w)[::-1])
        assert result == "ba_dc_fe"

    def test_unique(self):
        s = Strand("a_b_a_c_b")
        result = s.unique()
        assert result == "a_b_c"

import pytest

from mjooln.core.exception import StrandError
from mjooln.primitives.strand import Strand
from mjooln.primitives.way import Way
from mjooln.primitives.word import Word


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
        with pytest.raises(StrandError):
            Strand("User_Profile")

    def test_invalid_double_underscore(self):
        with pytest.raises(StrandError):
            Strand("user__profile")

    def test_repr(self):
        assert repr(Strand("hello_world")) == "Strand('hello_world')"


class TestStrandWords:
    def test_words_returns_words(self):
        s = Strand("user_profile_data")
        words = s.words
        assert len(words) == 3
        assert words[0] == "user"
        assert words[1] == "profile"
        assert words[2] == "data"
        assert all(isinstance(w, Word) for w in words)

    def test_getitem_int(self):
        s = Strand("a_b_c")
        assert s[0] == Word("a")
        assert s[-1] == Word("c")

    def test_getitem_slice(self):
        s = Strand("a_b_c_d")
        assert s[1:3] == Strand("b_c")
        assert s[:-1] == Strand("a_b_c")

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
        assert isinstance(result, Way)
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


class TestStrandMatches:
    def test_matches(self):
        assert Strand.matches("user_profile")
        assert Strand.matches("single")
        assert not Strand.matches("User_Profile")
        assert not Strand.matches("")


class TestStrandUtilities:
    def test_filter(self):
        s = Strand("abc_def_ghi")
        result = s.filter(
            lambda w: str(w).startswith("a") or str(w).startswith("g")
        )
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

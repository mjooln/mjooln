import pytest

from mjooln.primitives.word import Word
from mjooln.primitives.strand import Strand


class TestWordCreation:

    def test_valid_word(self):
        assert Word("user") == "user"
        assert Word("user123") == "user123"
        assert Word("abc") == "abc"
        assert Word("123") == "123"

    def test_glass_pattern(self):
        w = Word("user")
        assert Word(w) is w

    def test_invalid_uppercase(self):
        with pytest.raises(ValueError):
            Word("User")

    def test_invalid_underscore(self):
        with pytest.raises(ValueError):
            Word("user_name")

    def test_invalid_dash(self):
        with pytest.raises(ValueError):
            Word("user-name")

    def test_invalid_space(self):
        with pytest.raises(ValueError):
            Word("user name")

    def test_invalid_special_chars(self):
        with pytest.raises(ValueError):
            Word("user!")

    def test_repr(self):
        assert repr(Word("user")) == "Word('user')"

    def test_matches(self):
        assert Word.matches("abc")
        assert Word.matches("123")
        assert Word.matches("abc123")
        assert not Word.matches("ABC")
        assert not Word.matches("abc_def")
        assert not Word.matches("")


class TestWordAdd:

    def test_word_plus_word_gives_strand(self):
        result = Word("user") + Word("profile")
        assert isinstance(result, Strand)
        assert result == "user_profile"

    def test_word_plus_str_gives_strand(self):
        result = Word("user") + "profile"
        assert isinstance(result, Strand)
        assert result == "user_profile"

    def test_str_plus_word_gives_strand(self):
        result = "user" + Word("profile")
        assert isinstance(result, Strand)
        assert result == "user_profile"


class TestWordProperties:

    def test_is_numeric(self):
        assert Word("123").is_numeric
        assert not Word("abc").is_numeric
        assert not Word("abc123").is_numeric

    def test_is_alpha(self):
        assert Word("abc").is_alpha
        assert not Word("123").is_alpha
        assert not Word("abc123").is_alpha

    def test_length(self):
        assert Word("abc").length == 3
        assert Word("hello").length == 5

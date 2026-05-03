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

    def test_empty_word(self):
        w = Word("")
        assert w == ""
        assert w.is_empty()
        assert not w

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

    def test_is_seed(self):
        assert Word.is_seed("abc")
        assert Word.is_seed("123")
        assert Word.is_seed("abc123")
        assert not Word.is_seed("ABC")
        assert not Word.is_seed("abc_def")
        assert not Word.is_seed("")

    def test_is_valid(self):
        assert Word.is_valid("abc")
        assert not Word.is_valid("")
        assert not Word.is_valid("ABC")

    def test_from_seed(self):
        w = Word.from_seed("hello")
        assert w == "hello"
        assert isinstance(w, Word)


class TestWordEmpty:

    def test_empty_is_empty_string(self):
        assert Word.empty() == ""

    def test_empty_is_falsy(self):
        assert not Word.empty()

    def test_is_empty_true(self):
        assert Word.empty().is_empty()
        assert Word("").is_empty()

    def test_is_empty_false(self):
        assert not Word("user").is_empty()

    def test_none_alias(self):
        assert Word.none() == Word.empty()
        assert Word("").is_none()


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


class TestWordSub:

    def test_subtract_same_gives_empty(self):
        result = Word("user") - Word("user")
        assert result.is_empty()
        assert isinstance(result, Word)

    def test_subtract_same_str_gives_empty(self):
        result = Word("user") - "user"
        assert result.is_empty()

    def test_subtract_different_is_no_op(self):
        w = Word("user")
        result = w - Word("other")
        assert result == w
        assert result is w

    def test_subtract_str_different_is_no_op(self):
        w = Word("user")
        result = w - "other"
        assert result is w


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

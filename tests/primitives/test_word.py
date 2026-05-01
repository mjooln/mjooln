import pytest

from mjooln.primitives.word import Word
from mjooln.primitives.sentence import Sentence


class TestWordCreation:

    def test_valid_word(self):
        assert Word("user") == "user"
        assert Word("user123") == "user123"
        assert Word("abc") == "abc"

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

    def test_repr(self):
        assert repr(Word("user")) == "Word('user')"


class TestWordNone:

    def test_none_is_empty_string(self):
        assert Word.none() == ""

    def test_none_is_falsy(self):
        assert not Word.none()

    def test_is_none_true(self):
        assert Word.none().is_none()
        assert Word("").is_none()

    def test_is_none_false(self):
        assert not Word("user").is_none()


class TestWordAdd:

    def test_word_plus_word_gives_sentence(self):
        result = Word("user") + Word("profile")
        assert isinstance(result, Sentence)
        assert result == "user_profile"

    def test_word_plus_str_gives_sentence(self):
        result = Word("user") + "profile"
        assert isinstance(result, Sentence)
        assert result == "user_profile"

    def test_str_plus_word_gives_sentence(self):
        result = "user" + Word("profile")
        assert isinstance(result, Sentence)
        assert result == "user_profile"


class TestWordSub:

    def test_subtract_same_gives_none(self):
        result = Word("user") - Word("user")
        assert result.is_none()
        assert isinstance(result, Word)

    def test_subtract_same_str_gives_none(self):
        result = Word("user") - "user"
        assert result.is_none()

    def test_subtract_different_is_no_op(self):
        w = Word("user")
        result = w - Word("other")
        assert result == w
        assert result is w

    def test_subtract_str_different_is_no_op(self):
        w = Word("user")
        result = w - "other"
        assert result is w


class TestWordMul:

    def test_word_times_word_concatenates(self):
        result = Word("user") * Word("123")
        assert isinstance(result, Word)
        assert result == "user123"

    def test_word_times_str_concatenates(self):
        result = Word("user") * "abc"
        assert isinstance(result, Word)
        assert result == "userabc"

    def test_str_times_word_concatenates(self):
        result = "abc" * Word("user")
        assert isinstance(result, Word)
        assert result == "abcuser"

    def test_mul_invalid_raises(self):
        with pytest.raises(ValueError):
            Word("user") * "INVALID"


class TestWordDiv:

    def test_remove_last_occurrence(self):
        result = Word("abcabc") / "abc"
        assert result == "abc"

    def test_remove_only_occurrence(self):
        result = Word("user123") / "123"
        assert isinstance(result, Word)
        assert result == "user"

    def test_remove_from_middle(self):
        result = Word("user123data") / "123"
        assert result == "userdata"

    def test_not_found_lenient(self):
        w = Word("user")
        result = w / "xyz"
        assert result is w

    def test_full_removal_gives_none(self):
        result = Word("abc") / "abc"
        assert result.is_none()


class TestWordInvert:

    def test_reverse_string(self):
        result = ~Word("abc")
        assert isinstance(result, Word)
        assert result == "cba"

    def test_reverse_alphanumeric(self):
        result = ~Word("user123")
        assert result == "321resu"

    def test_double_invert_is_identity(self):
        w = Word("user123")
        assert ~~w == w

    def test_remove_first_via_invert(self):
        # To remove first occurrence: ~(~word / ~Word(substr))
        # Reversing the word means the first occurrence becomes the last,
        # but the substring also needs to be reversed to match.
        w = Word("abcxyzabc")
        substr = Word("abc")
        result = ~(~w / ~substr)
        assert result == "xyzabc"

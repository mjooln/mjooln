import pytest

from mjooln.environment import WORD__MINIMUM_LENGTH
from mjooln.exception import BadWord
from mjooln.primitives.word import Word
from mjooln.primitives.key import Key
from mjooln.primitives.tok import Tok


class TestWordCreation:
    """Test Word creation and validation"""
    
    def test_valid_word(self):
        """Test creating valid words"""
        word = Word("some_word")
        assert word == "some_word"
        assert str(word) == "some_word"
        assert repr(word) == "Word('some_word')"
    
    def test_invalid_uppercase(self):
        """Test that uppercase is rejected"""
        with pytest.raises(BadWord):
            Word("Invalidword")
    
    def test_invalid_spaces(self):
        """Test that spaces are rejected"""
        with pytest.raises(BadWord):
            Word("invalid word")
    
    def test_invalid_leading_underscore(self):
        """Test that leading underscore is rejected"""
        with pytest.raises(BadWord):
            Word("_invalidword")
    
    def test_invalid_double_underscore(self):
        """Test that double underscore is rejected (reserved for Key separator)"""
        with pytest.raises(BadWord):
            Word("invalid__separator")


class TestWordValidation:
    """Test Word.is_seed validation method"""
    
    def test_valid_words(self):
        """Test valid word patterns"""
        assert Word.is_seed("valid_key")
        assert Word.is_seed("2valid_word")
        assert Word.is_seed("valid_word_2")
        assert Word.is_seed("valid_2")
        assert Word.is_seed("valid2")
        assert Word.is_seed("2_valid")
        assert Word.is_seed("2valid")
        assert Word.is_seed("a_b")
        assert Word.is_seed("12")
        assert Word.is_seed("1ab")
        assert Word.is_seed("a2b")
        assert Word.is_seed("ab3")
        assert Word.is_seed("a44")
        assert Word.is_seed("55a")
    
    def test_invalid_double_underscore(self):
        """Test that double underscore is invalid"""
        assert not Word.is_seed("invalid__word__for_real")
        assert not Word.is_seed("invalid__word__no2")
    
    def test_invalid_leading_underscore(self):
        """Test that leading underscore is invalid"""
        assert not Word.is_seed("_invalid_word")
        assert not Word.is_seed("__invalid_word")
        assert not Word.is_seed("_ab")
        assert not Word.is_seed("_a")
        assert not Word.is_seed("__a")
    
    def test_invalid_trailing_underscore(self):
        """Test that trailing underscore is invalid"""
        assert not Word.is_seed("invalid_word_")
        assert not Word.is_seed("invalid_word__")
        assert not Word.is_seed("ab_")
        assert not Word.is_seed("a__")
    
    def test_invalid_spaces(self):
        """Test that spaces are invalid"""
        assert not Word.is_seed("invalid word")
    
    def test_minimum_length(self):
        """Test minimum word length validation"""
        # The regex requires at least 2 characters: [a-z0-9][a-z_0-9]*[a-z0-9]
        # Single character words fail is_seed regardless of WORD__MINIMUM_LENGTH
        assert not Word.is_seed("a")
        assert Word.is_seed("ab")
        assert Word.is_seed("abc")


class TestWordEquality:
    """Test Word equality and comparison"""
    
    def test_equality_with_string(self):
        """Test equality with string"""
        assert Word("test") == "test"
        assert "test" == Word("test")
    
    def test_equality_with_word(self):
        """Test equality between Words"""
        assert Word("test") == Word("test")
    
    def test_inequality(self):
        """Test inequality"""
        assert Word("test") != Word("other")
        assert Word("test") != "other"


class TestWordAddition:
    """Test Word addition operations"""
    
    def test_word_plus_string(self):
        """Test Word + string creates Word"""
        result = Word("user") + "data"
        assert result == Word("user_data")
        assert isinstance(result, Word)
    
    def test_string_plus_word(self):
        """Test string + Word creates Word"""
        result = "data" + Word("user")
        assert result == Word("data_user")
        assert isinstance(result, Word)
    
    def test_word_plus_word(self):
        """Test Word + Word creates Key"""
        result = Word("user") + Word("profile")
        assert result == Key("user__profile")
        assert isinstance(result, Key)
    
    def test_word_plus_tok(self):
        """Test Word + Tok creates Word"""
        result = Word("user") + Tok("data")
        assert result == Word("user_data")
        assert isinstance(result, Word)
    
    def test_chaining_words(self):
        """Test chaining Word additions creates Key"""
        result = Word("user") + Word("profile") + Word("data")
        assert result == Key("user__profile__data")
        assert isinstance(result, Key)


class TestWordSubtraction:
    """Test Word subtraction (removing toks)"""
    
    def test_basic_subtraction(self):
        """Test basic subtraction removes tok"""
        word = Word("user_profile_data")
        result = word - "profile"
        assert result == Word("user_data")
        assert isinstance(result, Word)
    
    def test_subtract_first_occurrence_only(self):
        """Test that only first occurrence is removed"""
        word = Word("admin_user_admin")
        result = word - "admin"
        assert result == Word("user_admin")
    
    def test_subtract_from_beginning(self):
        """Test removing tok from beginning"""
        word = Word("first_middle_last")
        result = word - "first"
        assert result == Word("middle_last")
    
    def test_subtract_from_end(self):
        """Test removing tok from end"""
        word = Word("first_middle_last")
        result = word - "last"
        assert result == Word("first_middle")
    
    def test_chaining_subtractions(self):
        """Test chaining multiple subtractions"""
        word = Word("a_b_c_d")
        result = word - "b" - "d"
        assert result == Word("a_c")
    
    def test_tok_not_found_lenient(self):
        """Test returns unchanged when tok not found in lenient mode (default)"""
        word = Word("user_profile")
        result = word - "data"
        
        # Lenient mode (default): returns unchanged
        assert result == word
        assert result == "user_profile"
    
    def test_empty_result_lenient(self):
        """Test returns Word.none() when subtraction results in empty word in lenient mode (default)"""
        word = Word("single")
        result = word - "single"
        
        # Lenient mode (default): returns Word.none()
        assert result.is_none()
        assert result == "n_o_n_e"
    
    def test_two_tok_reduction(self):
        """Test reducing two-tok word to one tok"""
        word = Word("user_profile")
        result = word - "user"
        assert result == Word("profile")
    
    def test_subtract_with_tok(self):
        """Test subtracting Tok from Word"""
        word = Word("user_profile")
        tok = Tok("user")
        result = word - tok
        assert result == Word("profile")


class TestWordDivision:
    """Test Word division (remove LAST occurrence of tok)"""
    
    def test_basic_division(self):
        """Test basic division removes last tok"""
        word = Word("user_profile_data")
        result = word / "data"
        assert result == Word("user_profile")
        assert isinstance(result, Word)
    
    def test_divide_last_occurrence(self):
        """Test that LAST occurrence is removed (not first)"""
        word = Word("admin_user_admin")
        result = word / "admin"
        assert result == Word("admin_user")
    
    def test_divide_from_beginning(self):
        """Test removing tok from beginning (when only one occurrence)"""
        word = Word("first_middle_last")
        result = word / "first"
        assert result == Word("middle_last")
    
    def test_divide_from_end(self):
        """Test removing tok from end"""
        word = Word("first_middle_last")
        result = word / "last"
        assert result == Word("first_middle")
    
    def test_chaining_divisions(self):
        """Test chaining multiple divisions"""
        word = Word("a_b_c_d")
        result = word / "d" / "b"  # Remove from right to left
        assert result == Word("a_c")
    
    def test_tok_not_found_lenient(self):
        """Test returns unchanged when tok not found in lenient mode (default)"""
        word = Word("user_profile")
        result = word / "data"
        
        # Lenient mode (default): returns unchanged
        assert result == word
        assert result == "user_profile"
    
    def test_empty_result_lenient(self):
        """Test returns Word.none() when division results in empty word in lenient mode (default)"""
        word = Word("single")
        result = word / "single"
        
        # Lenient mode (default): returns Word.none()
        assert result.is_none()
        assert result == "n_o_n_e"
    
    def test_divide_with_tok(self):
        """Test dividing by a Tok"""
        word = Word("user_profile_data")
        tok = Tok("data")
        result = word / tok
        assert result == Word("user_profile")
    
    def test_multiply_divide_inverse(self):
        """Test that division is inverse of multiplication"""
        word1 = Word("user_profile")
        tok = Tok("data")
        
        # Word + Tok, then divide should return original
        extended = word1 + tok  # Word("user_profile_data")
        divided = extended / tok
        
        assert divided == word1


class TestWordFloorDivision:
    """Test Word floor division (remove FIRST occurrence of tok)"""
    
    def test_basic_floor_division(self):
        """Test basic floor division removes first tok"""
        word = Word("user_profile_data")
        result = word // "user"
        assert result == Word("profile_data")
        assert isinstance(result, Word)
    
    def test_floordiv_first_occurrence(self):
        """Test that FIRST occurrence is removed (not last)"""
        word = Word("admin_user_admin")
        result = word // "admin"
        assert result == Word("user_admin")
    
    def test_floordiv_from_beginning(self):
        """Test removing tok from beginning"""
        word = Word("first_middle_last")
        result = word // "first"
        assert result == Word("middle_last")
    
    def test_floordiv_from_end(self):
        """Test removing tok from end (when only one occurrence)"""
        word = Word("first_middle_last")
        result = word // "last"
        assert result == Word("first_middle")
    
    def test_chaining_floor_divisions(self):
        """Test chaining multiple floor divisions"""
        word = Word("a_b_c_d")
        result = word // "a" // "c"  # Remove from left to right
        assert result == Word("b_d")
    
    def test_tok_not_found_lenient(self):
        """Test returns unchanged when tok not found in lenient mode (default)"""
        word = Word("user_profile")
        result = word // "data"
        
        # Lenient mode (default): returns unchanged
        assert result == word
        assert result == "user_profile"
    
    def test_empty_result_lenient(self):
        """Test returns Word.none() when floor division results in empty word in lenient mode (default)"""
        word = Word("single")
        result = word // "single"
        
        # Lenient mode (default): returns Word.none()
        assert result.is_none()
        assert result == "n_o_n_e"
    
    def test_floordiv_with_tok(self):
        """Test floor dividing by a Tok"""
        word = Word("user_profile_data")
        tok = Tok("user")
        result = word // tok
        assert result == Word("profile_data")
    
    def test_division_vs_floor_division(self):
        """Test difference between / and // with multiple occurrences"""
        word = Word("admin_user_admin")
        
        # / removes LAST occurrence
        result_div = word / "admin"
        assert result_div == Word("admin_user")
        
        # // removes FIRST occurrence
        result_floordiv = word // "admin"
        assert result_floordiv == Word("user_admin")


class TestWordTokOperations:
    """Test Word operations on toks"""
    
    def test_toks_method(self):
        """Test splitting word into toks"""
        word = Word("user_profile_data")
        toks = word.toks()
        
        assert len(toks) == 3
        assert toks[0] == "user"
        assert toks[1] == "profile"
        assert toks[2] == "data"
        assert all(isinstance(t, Tok) for t in toks)
    
    def test_single_tok_word(self):
        """Test word with single tok"""
        word = Word("single")
        toks = word.toks()
        
        assert len(toks) == 1
        assert toks[0] == "single"
    
    def test_first_tok_property(self):
        """Test first_tok property"""
        word = Word("user_profile_data")
        assert word.first_tok == "user"
        assert isinstance(word.first_tok, Tok)
    
    def test_last_tok_property(self):
        """Test last_tok property"""
        word = Word("user_profile_data")
        assert word.last_tok == "data"
        assert isinstance(word.last_tok, Tok)
    
    def test_tok_count_property(self):
        """Test tok_count property"""
        assert Word("user_profile_data").tok_count == 3
        assert Word("single").tok_count == 1
        assert Word("a_b").tok_count == 2
    
    def test_filter_toks(self):
        """Test filtering toks"""
        word = Word("a_bb_ccc")
        result = word.filter_toks(lambda t: len(t) > 1)
        
        assert result == Word("bb_ccc")
        assert isinstance(result, Word)
    
    def test_filter_toks_empty_raises_error(self):
        """Test that filtering to empty raises error"""
        word = Word("user_profile")
        
        with pytest.raises(BadWord, match="empty word"):
            word.filter_toks(lambda t: len(t) > 100)
    
    def test_map_toks(self):
        """Test mapping function over toks"""
        word = Word("user_profile_data")
        result = word.map_toks(lambda t: t[:3])
        
        assert result == Word("use_pro_dat")
        assert isinstance(result, Word)
    
    def test_map_toks_with_numbers(self):
        """Test mapping with numeric transformation"""
        word = Word("a_bb_ccc")
        result = word.map_toks(lambda t: Tok(str(len(t))))
        
        assert result == Word("1_2_3")


class TestWordNone:
    """Test Word.none() functionality"""
    
    def test_none_constant(self):
        """Test NONE constant"""
        assert Word.NONE == "n_o_n_e"
    
    def test_none_method(self):
        """Test none() class method"""
        none_word = Word.none()
        assert none_word == "n_o_n_e"
        assert isinstance(none_word, Word)
    
    def test_is_none_method(self):
        """Test is_none() method"""
        none_word = Word.none()
        assert none_word.is_none()
        
        regular_word = Word("regular")
        assert not regular_word.is_none()

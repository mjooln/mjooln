import pytest

from mjooln.primitives.tok import Tok
from mjooln.primitives.word import Word


class TestTokCreation:
    """Test Tok creation and validation"""
    
    def test_valid_tok(self):
        """Test creating valid toks"""
        tok = Tok("user123")
        assert tok == "user123"
        assert str(tok) == "user123"
        assert repr(tok) == "Tok('user123')"
    
    def test_lowercase_only(self):
        """Test that tok accepts only lowercase letters"""
        tok = Tok("user")
        assert tok == "user"
    
    def test_digits_allowed(self):
        """Test that digits are allowed"""
        tok = Tok("user123")
        assert tok == "user123"
        
        tok2 = Tok("123")
        assert tok2 == "123"
    
    def test_alphanumeric(self):
        """Test mixed letters and digits"""
        tok = Tok("abc123def456")
        assert tok == "abc123def456"
    
    def test_invalid_uppercase(self):
        """Test that uppercase letters are rejected"""
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("User")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("USER")
    
    def test_invalid_underscore(self):
        """Test that underscores are rejected"""
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user_name")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("_user")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user_")
    
    def test_invalid_special_chars(self):
        """Test that special characters are rejected"""
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user-name")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user.name")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user@name")
    
    def test_empty_tok_allowed(self):
        """Test that empty string is allowed for Tok.none()"""
        tok = Tok("")
        assert tok == ""
        assert tok.is_none()
    
    def test_spaces_rejected(self):
        """Test that spaces are rejected"""
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user name")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok(" user")
        
        with pytest.raises(ValueError, match="Invalid tok"):
            Tok("user ")


class TestTokValidation:
    """Test Tok validation methods"""
    
    def test_is_valid(self):
        """Test is_valid class method"""
        assert Tok.is_valid("user123")
        assert Tok.is_valid("abc")
        assert Tok.is_valid("123")
        assert Tok.is_valid("a1b2c3")
        
        assert not Tok.is_valid("User")
        assert not Tok.is_valid("user_name")
        assert not Tok.is_valid("user-name")
        assert not Tok.is_valid("")
        assert not Tok.is_valid("user name")
    
    def test_is_numeric(self):
        """Test is_numeric property"""
        tok1 = Tok("123")
        assert tok1.is_numeric
        
        tok2 = Tok("abc123")
        assert not tok2.is_numeric
        
        tok3 = Tok("abc")
        assert not tok3.is_numeric
    
    def test_is_alpha(self):
        """Test is_alpha property"""
        tok1 = Tok("abc")
        assert tok1.is_alpha
        
        tok2 = Tok("abc123")
        assert not tok2.is_alpha
        
        tok3 = Tok("123")
        assert not tok3.is_alpha
    
    def test_length(self):
        """Test length property"""
        tok1 = Tok("a")
        assert tok1.length == 1
        
        tok2 = Tok("user123")
        assert tok2.length == 7


class TestTokAddition:
    """Test Tok addition to create Words"""
    
    def test_tok_plus_tok(self):
        """Test adding two Toks creates a Word"""
        tok1 = Tok("user")
        tok2 = Tok("profile")
        result = tok1 + tok2
        
        assert isinstance(result, Word)
        assert result == "user_profile"
        assert str(result) == "user_profile"
    
    def test_tok_plus_string(self):
        """Test adding Tok and string creates a Word"""
        tok = Tok("user")
        result = tok + "data"
        
        assert isinstance(result, Word)
        assert result == "user_data"
    
    def test_string_plus_tok(self):
        """Test adding string and Tok creates a Word"""
        tok = Tok("user")
        result = "admin" + tok
        
        assert isinstance(result, Word)
        assert result == "admin_user"
    
    def test_chaining_toks(self):
        """Test chaining multiple Toks"""
        tok1 = Tok("user")
        tok2 = Tok("profile")
        tok3 = Tok("data")
        result = tok1 + tok2 + tok3
        
        assert isinstance(result, Word)
        assert result == "user_profile_data"
        
        # Verify it can be split back into toks
        toks = result.toks()
        assert len(toks) == 3
        assert toks[0] == "user"
        assert toks[1] == "profile"
        assert toks[2] == "data"
    
    def test_addition_validates_result(self):
        """Test that addition still validates the resulting Word"""
        tok = Tok("user")
        # This should work
        result = tok + "valid"
        assert isinstance(result, Word)


class TestTokSubtraction:
    """Test Tok subtraction behavior (lenient mode - default)"""
    
    def test_tok_minus_string_lenient(self):
        """Test that subtracting from Tok returns unchanged in lenient mode (default)"""
        tok = Tok("user")
        result = tok - "u"
        
        # Lenient mode (default): returns unchanged
        assert result == tok
        assert result == "user"
        assert isinstance(result, Tok)
    
    def test_tok_minus_tok_lenient(self):
        """Test that subtracting Tok from Tok returns unchanged in lenient mode"""
        tok1 = Tok("user")
        tok2 = Tok("admin")
        result = tok1 - tok2
        
        # Lenient mode (default): returns unchanged
        assert result == tok1
        assert result == "user"
    
    def test_chaining_subtraction_lenient(self):
        """Test chaining subtractions in lenient mode returns unchanged"""
        tok = Tok("user")
        result = tok - "u" - "s" - "e"
        
        # All operations return unchanged
        assert result == tok
        assert result == "user"


class TestTokMultiplication:
    """Test Tok multiplication (concatenation)"""
    
    def test_tok_times_tok(self):
        """Test multiplying two Toks creates concatenated Tok"""
        tok1 = Tok("user")
        tok2 = Tok("123")
        result = tok1 * tok2
        
        assert isinstance(result, Tok)
        assert result == "user123"
        assert str(result) == "user123"
    
    def test_tok_times_string(self):
        """Test multiplying Tok and string creates Tok"""
        tok = Tok("user")
        result = tok * "data"
        
        assert isinstance(result, Tok)
        assert result == "userdata"
    
    def test_string_times_tok(self):
        """Test multiplying string and Tok creates Tok"""
        tok = Tok("user")
        result = "admin" * tok
        
        assert isinstance(result, Tok)
        assert result == "adminuser"
    
    def test_chaining_multiplication(self):
        """Test chaining multiple Tok multiplications"""
        tok1 = Tok("a")
        tok2 = Tok("b")
        tok3 = Tok("c")
        result = tok1 * tok2 * tok3
        
        assert isinstance(result, Tok)
        assert result == "abc"
    
    def test_multiplication_validates_result(self):
        """Test that multiplication validates the resulting Tok"""
        tok = Tok("user")
        
        # This should fail - underscore not allowed in Tok
        with pytest.raises(ValueError, match="Invalid tok"):
            tok * "_invalid"
        
        # This should fail - uppercase not allowed
        with pytest.raises(ValueError, match="Invalid tok"):
            tok * "CAPS"
    
    def test_difference_between_add_and_mul(self):
        """Test that + and * produce different results"""
        tok1 = Tok("user")
        tok2 = Tok("admin")
        
        # Addition creates Word with separator
        add_result = tok1 + tok2
        assert isinstance(add_result, Word)
        assert add_result == "user_admin"
        
        # Multiplication creates Tok without separator
        mul_result = tok1 * tok2
        assert isinstance(mul_result, Tok)
        assert mul_result == "useradmin"
    
    def test_numeric_multiplication(self):
        """Test multiplying numeric toks"""
        tok1 = Tok("123")
        tok2 = Tok("456")
        result = tok1 * tok2
        
        assert isinstance(result, Tok)
        assert result == "123456"
    
    def test_alphanumeric_multiplication(self):
        """Test multiplying alphanumeric toks"""
        tok1 = Tok("user")
        tok2 = Tok("123")
        tok3 = Tok("data")
        result = tok1 * tok2 * tok3
        
        assert isinstance(result, Tok)
        assert result == "user123data"


class TestTokDivision:
    """Test Tok division (remove LAST occurrence)"""
    
    def test_basic_division(self):
        """Test basic division removes substring"""
        tok = Tok("user123")
        result = tok / "123"
        
        assert isinstance(result, Tok)
        assert result == "user"
    
    def test_remove_from_beginning(self):
        """Test removing substring from beginning (when only one occurrence)"""
        tok = Tok("adminuser")
        result = tok / "admin"
        
        assert isinstance(result, Tok)
        assert result == "user"
    
    def test_remove_from_middle(self):
        """Test removing substring from middle"""
        tok = Tok("user123data")
        result = tok / "123"
        
        assert isinstance(result, Tok)
        assert result == "userdata"
    
    def test_remove_from_end(self):
        """Test removing substring from end"""
        tok = Tok("userdata")
        result = tok / "data"
        
        assert isinstance(result, Tok)
        assert result == "user"
    
    def test_last_occurrence_removed(self):
        """Test that LAST occurrence is removed (not first)"""
        tok = Tok("abcdefabc")
        result = tok / "abc"
        
        assert isinstance(result, Tok)
        assert result == "abcdef"  # Removed last "abc"
    
    def test_multiple_occurrences(self):
        """Test removing last occurrence when there are multiple"""
        tok = Tok("adminuseradmin")
        result = tok / "admin"
        
        assert isinstance(result, Tok)
        assert result == "adminuser"  # Removed last "admin"
    
    def test_substring_not_found_lenient(self):
        """Test returns unchanged when substring not found in lenient mode (default)"""
        tok = Tok("user")
        result = tok / "xyz"
        
        # Lenient mode (default): returns unchanged
        assert result == tok
        assert result == "user"
    
    def test_empty_result_lenient(self):
        """Test returns Tok.none() when division results in empty tok in lenient mode (default)"""
        tok = Tok("user")
        result = tok / "user"
        
        # Lenient mode (default): returns Tok.none()
        assert result.is_none()
        assert result == ""
    
    def test_division_with_tok(self):
        """Test dividing by another Tok"""
        tok1 = Tok("user123")
        tok2 = Tok("123")
        result = tok1 / tok2
        
        assert isinstance(result, Tok)
        assert result == "user"
    
    def test_multiplication_division_inverse(self):
        """Test that division is inverse of multiplication"""
        tok1 = Tok("user")
        tok2 = Tok("123")
        
        # Multiply then divide should return original
        multiplied = tok1 * tok2
        divided = multiplied / tok2
        
        assert divided == tok1
        assert isinstance(divided, Tok)
    
    def test_chaining_division(self):
        """Test chaining multiple divisions"""
        tok = Tok("abc123def456")
        result = tok / "456" / "123"  # Remove from right to left
        
        assert isinstance(result, Tok)
        assert result == "abcdef"
    
    def test_numeric_division(self):
        """Test dividing numeric toks"""
        tok = Tok("123456")
        result = tok / "456"
        
        assert isinstance(result, Tok)
        assert result == "123"
    
    def test_partial_match(self):
        """Test that partial matches work correctly"""
        tok = Tok("username")
        result = tok / "name"
        
        assert isinstance(result, Tok)
        assert result == "user"


class TestTokFloorDivision:
    """Test Tok floor division (remove FIRST occurrence)"""
    
    def test_basic_floor_division(self):
        """Test basic floor division removes substring"""
        tok = Tok("user123")
        result = tok // "user"
        
        assert isinstance(result, Tok)
        assert result == "123"
    
    def test_remove_from_beginning(self):
        """Test removing substring from beginning"""
        tok = Tok("adminuser")
        result = tok // "admin"
        
        assert isinstance(result, Tok)
        assert result == "user"
    
    def test_remove_from_middle(self):
        """Test removing substring from middle"""
        tok = Tok("user123data")
        result = tok // "123"
        
        assert isinstance(result, Tok)
        assert result == "userdata"
    
    def test_remove_from_end(self):
        """Test removing substring from end (when only one occurrence)"""
        tok = Tok("userdata")
        result = tok // "data"
        
        assert isinstance(result, Tok)
        assert result == "user"
    
    def test_first_occurrence_removed(self):
        """Test that FIRST occurrence is removed (not last)"""
        tok = Tok("abcdefabc")
        result = tok // "abc"
        
        assert isinstance(result, Tok)
        assert result == "defabc"  # Removed first "abc"
    
    def test_multiple_occurrences(self):
        """Test removing first occurrence when there are multiple"""
        tok = Tok("adminuseradmin")
        result = tok // "admin"
        
        assert isinstance(result, Tok)
        assert result == "useradmin"  # Removed first "admin"
    
    def test_substring_not_found_lenient(self):
        """Test returns unchanged when substring not found in lenient mode (default)"""
        tok = Tok("user")
        result = tok // "xyz"
        
        # Lenient mode (default): returns unchanged
        assert result == tok
        assert result == "user"
    
    def test_empty_result_lenient(self):
        """Test returns Tok.none() when floor division results in empty tok in lenient mode (default)"""
        tok = Tok("user")
        result = tok // "user"
        
        # Lenient mode (default): returns Tok.none()
        assert result.is_none()
        assert result == ""
    
    def test_floor_division_with_tok(self):
        """Test floor dividing by another Tok"""
        tok1 = Tok("admin123")
        tok2 = Tok("admin")
        result = tok1 // tok2
        
        assert isinstance(result, Tok)
        assert result == "123"
    
    def test_prepend_floor_division_inverse(self):
        """Test that floor division is inverse of prepend multiplication"""
        tok1 = Tok("user")
        tok2 = Tok("admin")
        
        # Prepend then floor divide should return original
        prepended = tok2 * tok1  # "adminuser"
        divided = prepended // tok2
        
        assert divided == tok1
        assert isinstance(divided, Tok)
    
    def test_chaining_floor_division(self):
        """Test chaining multiple floor divisions"""
        tok = Tok("abc123def456")
        result = tok // "abc" // "123"  # Remove from left to right
        
        assert isinstance(result, Tok)
        assert result == "def456"
    
    def test_numeric_floor_division(self):
        """Test floor dividing numeric toks"""
        tok = Tok("123456")
        result = tok // "123"
        
        assert isinstance(result, Tok)
        assert result == "456"
    
    def test_division_vs_floor_division(self):
        """Test difference between / and // with multiple occurrences"""
        tok = Tok("abcdefabc")
        
        # / removes LAST occurrence
        result_div = tok / "abc"
        assert result_div == "abcdef"
        
        # // removes FIRST occurrence
        result_floordiv = tok // "abc"
        assert result_floordiv == "defabc"


class TestTokNone:
    """Test Tok.none() and is_none() functionality"""
    
    def test_none_class_method(self):
        """Test Tok.none() returns empty string Tok"""
        none_tok = Tok.none()
        
        assert isinstance(none_tok, Tok)
        assert none_tok == ""
        assert len(none_tok) == 0
    
    def test_is_none_on_none_tok(self):
        """Test is_none() returns True for Tok.none()"""
        none_tok = Tok.none()
        assert none_tok.is_none()
    
    def test_is_none_on_regular_tok(self):
        """Test is_none() returns False for regular Tok"""
        tok = Tok("user")
        assert not tok.is_none()
    
    def test_is_none_on_empty_string_tok(self):
        """Test is_none() returns True for Tok created from empty string"""
        tok = Tok("")
        assert tok.is_none()
    
    def test_none_tok_equality(self):
        """Test Tok.none() equals empty string"""
        assert Tok.none() == ""
        assert Tok.none() == Tok("")
    
    def test_none_tok_in_operations(self):
        """Test Tok.none() behavior in operations"""
        none_tok = Tok.none()
        regular_tok = Tok("user")
        
        # Multiplying with none
        result = none_tok * regular_tok
        assert result == "user"
        
        result2 = regular_tok * none_tok
        assert result2 == "user"


class TestTokGlassPattern:
    """Test glass pattern (idempotent creation)"""
    
    def test_glass_pattern(self):
        """Test that Tok(tok) returns the same tok"""
        tok1 = Tok("user")
        tok2 = Tok(tok1)
        
        assert tok1 is tok2
        assert tok1 == tok2
    
    def test_glass_pattern_with_string(self):
        """Test that Tok(str) creates new instance"""
        tok1 = Tok("user")
        tok2 = Tok("user")
        
        # These are equal but not the same object
        assert tok1 == tok2
        # String interning might make them the same, but not guaranteed


class TestTokStringMethods:
    """Test that Tok inherits str methods"""
    
    def test_upper(self):
        """Test upper() method (note: creates invalid tok string)"""
        tok = Tok("user")
        upper = tok.upper()
        assert upper == "USER"
        # Note: upper() returns str, not Tok
        assert isinstance(upper, str)
    
    def test_startswith(self):
        """Test startswith() method"""
        tok = Tok("user123")
        assert tok.startswith("user")
        assert not tok.startswith("admin")
    
    def test_endswith(self):
        """Test endswith() method"""
        tok = Tok("user123")
        assert tok.endswith("123")
        assert not tok.endswith("456")
    
    def test_slice(self):
        """Test string slicing"""
        tok = Tok("user123")
        assert tok[:4] == "user"
        assert tok[4:] == "123"
        assert tok[1:5] == "ser1"
    
    def test_len(self):
        """Test len() function"""
        tok = Tok("user")
        assert len(tok) == 4
        
        tok2 = Tok("a")
        assert len(tok2) == 1
    
    def test_in_operator(self):
        """Test 'in' operator"""
        tok = Tok("user123")
        assert "user" in tok
        assert "123" in tok
        assert "xyz" not in tok
    
    def test_iteration(self):
        """Test iteration over characters"""
        tok = Tok("abc")
        chars = list(tok)
        assert chars == ["a", "b", "c"]


class TestTokEquality:
    """Test Tok equality and comparison"""
    
    def test_equality_with_tok(self):
        """Test equality between Toks"""
        tok1 = Tok("user")
        tok2 = Tok("user")
        assert tok1 == tok2
    
    def test_equality_with_string(self):
        """Test equality with string"""
        tok = Tok("user")
        assert tok == "user"
        assert "user" == tok
    
    def test_inequality(self):
        """Test inequality"""
        tok1 = Tok("user")
        tok2 = Tok("admin")
        assert tok1 != tok2
    
    def test_hashable(self):
        """Test that Tok is hashable (can be dict key)"""
        tok1 = Tok("user")
        tok2 = Tok("admin")
        
        d = {tok1: "value1", tok2: "value2"}
        assert d[tok1] == "value1"
        assert d[tok2] == "value2"
        
        # Can also lookup with string
        assert d["user"] == "value1"
    
    def test_in_set(self):
        """Test Tok in set"""
        tok1 = Tok("user")
        tok2 = Tok("admin")
        tok3 = Tok("user")
        
        tok_set = {tok1, tok2}
        assert tok1 in tok_set
        assert tok2 in tok_set
        assert tok3 in tok_set  # Equal to tok1

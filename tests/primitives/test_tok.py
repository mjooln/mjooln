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
    
    def test_empty_tok(self):
        """Test that empty string is rejected"""
        with pytest.raises(ValueError, match="cannot be empty"):
            Tok("")
    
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

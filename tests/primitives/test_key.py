import pytest

from mjooln.exception import InvalidKey
from mjooln.primitives.key import Key
from mjooln.primitives.word import Word
from mjooln.primitives.tok import Tok


class TestKeyCreation:
    """Test Key creation and validation"""
    
    def test_valid_key(self):
        """Test creating valid keys"""
        key = Key("some_key")
        assert key == "some_key"
        assert str(key) == "some_key"
        assert repr(key) == "Key('some_key')"
    
    def test_valid_multi_word_key(self):
        """Test creating keys with multiple words"""
        key = Key("word_one__word_two__word_three")
        assert key == "word_one__word_two__word_three"
    
    def test_invalid_uppercase(self):
        """Test that uppercase is rejected"""
        with pytest.raises(InvalidKey):
            Key("Invalidkey")
    
    def test_invalid_spaces(self):
        """Test that spaces are rejected"""
        with pytest.raises(InvalidKey):
            Key("invalid key")
    
    def test_invalid_starting_digit(self):
        """Test that keys starting with digit are rejected"""
        with pytest.raises(InvalidKey):
            Key("3invalidkey")
    
    def test_invalid_leading_underscore(self):
        """Test that leading underscore is rejected"""
        with pytest.raises(InvalidKey):
            Key("_invalidkey")
    
    def test_invalid_triple_underscore(self):
        """Test that triple underscore is rejected (reserved for Atom separator)"""
        with pytest.raises(InvalidKey):
            Key("invalid___separator")


class TestKeyValidation:
    """Test Key.is_seed validation method"""
    
    def test_valid_single_word(self):
        """Test valid single-word key"""
        assert Key.is_seed("valid_key")
    
    def test_valid_multi_word(self):
        """Test valid multi-word keys"""
        assert Key.is_seed("valid__key__for_real")
        assert Key.is_seed("valid__key__no2")
        assert Key.is_seed("a__at_all")
        assert Key.is_seed("abc__at_all")
        assert Key.is_seed("a_b__at_all")
    
    def test_invalid_leading_underscore(self):
        """Test that leading underscore is invalid"""
        assert not Key.is_seed("_invalid_key__at_all")
        assert not Key.is_seed("__invalid_key__at_all")
        assert not Key.is_seed("__at_allinvalid_key__")
        assert not Key.is_seed("_ab__at_all")
        assert not Key.is_seed("__a__at_all")
    
    def test_invalid_trailing_underscore(self):
        """Test that trailing underscore is invalid"""
        assert not Key.is_seed("at_all__invalid_key_")
        assert not Key.is_seed("at_all__ab_")
        assert not Key.is_seed("at_all__a__")
    
    def test_invalid_starting_digit(self):
        """Test that starting with digit is invalid"""
        assert not Key.is_seed("2invalid_key__at_all")
    
    def test_invalid_spaces(self):
        """Test that spaces are invalid"""
        assert not Key.is_seed("invalid key__at_all")


class TestKeyFromWords:
    """Test Key.from_words() factory method"""
    
    def test_from_word_strings(self):
        """Test creating Key from word strings"""
        key = Key.from_words("one_word", "two_word", "three_word")
        assert key == "one_word__two_word__three_word"
        assert isinstance(key, Key)
    
    def test_from_word_objects(self):
        """Test creating Key from Word objects"""
        words = [Word("one_word"), Word("two_word"), Word("three_word")]
        key = Key.from_words(words)
        assert key == "one_word__two_word__three_word"
        assert isinstance(key, Key)
    
    def test_from_word_list_strings(self):
        """Test creating Key from list of word strings"""
        wstrs = ["one_word", "two_word", "three_word"]
        key = Key.from_words(wstrs)
        assert key == "one_word__two_word__three_word"
        assert isinstance(key, Key)
    
    def test_from_key_string(self):
        """Test creating Key from key string"""
        keystr = "one_word__two_word__three_word"
        key = Key.from_words(keystr)
        assert key == keystr
        assert isinstance(key, Key)
    
    def test_from_words_equivalence(self):
        """Test that different methods produce equivalent keys"""
        key1 = Key.from_words("one_word", "two_word", "three_word")
        key2 = Key.from_words(["one_word", "two_word", "three_word"])
        key3 = Key.from_words([Word("one_word"), Word("two_word"), Word("three_word")])
        key4 = Key.from_words("one_word__two_word__three_word")
        
        assert key1 == key2 == key3 == key4


class TestKeyWords:
    """Test Key.words() method and word-related operations"""
    
    def test_words_method_returns_tuple(self):
        """Test that words() returns tuple of Word objects"""
        key = Key("aaa__bbb__ccc")
        words = key.words()
        
        assert isinstance(words, tuple)
        assert len(words) == 3
        assert all(isinstance(w, Word) for w in words)
        assert words[0] == "aaa"
        assert words[1] == "bbb"
        assert words[2] == "ccc"
    
    def test_words_with_underscores(self):
        """Test words() with multi-tok words"""
        key = Key("a_b__c_d__e_f")
        words = key.words()
        
        assert len(words) == 3
        assert words[0] == "a_b"
        assert words[1] == "c_d"
        assert words[2] == "e_f"
    
    def test_first_word(self):
        """Test first_word property"""
        key = Key("one_word__two_word__three_word")
        assert key.first_word == "one_word"
        assert isinstance(key.first_word, Word)
    
    def test_last_word(self):
        """Test last_word property"""
        key = Key("one_word__two_word__three_word")
        assert key.last_word == "three_word"
        assert isinstance(key.last_word, Word)
    
    def test_word_count(self):
        """Test word_count property"""
        assert Key("one_word__two_word__three_word").word_count == 3
        assert Key("single").word_count == 1
        assert Key("aa__bb").word_count == 2
    
    def test_filter_words(self):
        """Test filtering words"""
        key = Key("aa__bb__ccc")
        result = key.filter_words(lambda w: len(w) > 2)
        
        assert result == Key("ccc")
        assert isinstance(result, Key)
    
    def test_map_words(self):
        """Test mapping function over words"""
        key = Key("user__profile__data")
        result = key.map_words(lambda w: w[:3])
        
        assert result == Key("use__pro__dat")
        assert isinstance(result, Key)


class TestKeyFirstLast:
    """Test Key.first() and last() methods (deprecated, use properties)"""
    
    def test_first_method(self):
        """Test first property returns first word"""
        key = Key("one_word__two_word__three_word")
        assert key.first == Word("one_word")
        assert key.first == "one_word"
    
    def test_last_method(self):
        """Test last property returns last word"""
        key = Key("one_word__two_word__three_word")
        assert key.last == "three_word"
        assert isinstance(key.last, Word)


class TestKeyParts:
    """Test Key.parts() method"""
    
    def test_parts_three_words(self):
        """Test parts with three words"""
        key = Key("one_word__two_word__three_word")
        parts = key.parts()
        
        assert parts == ["one_word", "two_word", "three_word"]
        assert all(isinstance(p, str) for p in parts)
    
    def test_parts_two_words(self):
        """Test parts with two words"""
        key = Key("one_word__three_word")
        parts = key.parts()
        
        assert parts == ["one_word", "three_word"]


class TestKeyBranch:
    """Test Key.branch() and from_branch() methods"""
    
    def test_branch_conversion(self):
        """Test converting key to branch path"""
        key = Key("one_word__two_word__three_word")
        assert key.branch() == "one_word/two_word/three_word"
    
    def test_branch_two_words(self):
        """Test branch with two words"""
        key = Key("one_word__three_word")
        assert key.branch() == "one_word/three_word"
    
    def test_from_branch_three_words(self):
        """Test creating Key from branch path"""
        key = Key.from_branch("one_word/two_word/three_word")
        assert key == Key("one_word__two_word__three_word")
    
    def test_from_branch_two_words(self):
        """Test creating Key from two-word branch"""
        key = Key.from_branch("one_word/three_word")
        assert key == Key("one_word__three_word")
    
    def test_branch_roundtrip(self):
        """Test that branch conversion is reversible"""
        original = Key("one_word__two_word__three_word")
        branch = original.branch()
        reconstructed = Key.from_branch(branch)
        assert original == reconstructed


class TestKeyAddition:
    """Test Key addition operations"""
    
    def test_key_plus_key(self):
        """Test Key + Key concatenation"""
        result = Key("aa") + Key("bb")
        assert result == Key("aa__bb")
        assert isinstance(result, Key)
    
    def test_key_plus_word(self):
        """Test Key + Word concatenation"""
        result = Key("aa") + Word("bb")
        assert result == Key("aa__bb")
        assert isinstance(result, Key)
    
    def test_key_plus_string(self):
        """Test Key + string concatenation"""
        result = Key("aa") + "bb"
        assert result == Key("aa__bb")
        assert isinstance(result, Key)
    
    def test_word_plus_key(self):
        """Test Word + Key concatenation (creates Word with single underscore)"""
        result = Word("bb") + Key("aa")
        # Word.__add__ with string-like creates Word with single underscore
        assert result == Word("bb_aa")
        assert isinstance(result, Word)
    
    def test_string_plus_key(self):
        """Test string + Key concatenation"""
        result = "bb" + Key("aa")
        assert result == Key("bb__aa")
        assert isinstance(result, Key)
    
    def test_chaining_keys(self):
        """Test chaining Key additions"""
        result = Key("aa") + Key("bb") + Key("cc")
        assert result == Key("aa__bb__cc")
        assert isinstance(result, Key)


class TestKeyWithSeparator:
    """Test Key.with_separator() method"""
    
    def test_slash_separator(self):
        """Test converting to slash-separated path"""
        key = Key("one__two__three")
        result = key.with_separator("/")
        assert result == "one/two/three"
    
    def test_dot_separator(self):
        """Test converting to dot-separated"""
        key = Key("one__two__three")
        result = key.with_separator(".")
        assert result == "one.two.three"
    
    def test_hyphen_separator(self):
        """Test converting to hyphen-separated"""
        key = Key("one__two__three")
        result = key.with_separator("-")
        assert result == "one-two-three"


class TestKeyEquality:
    """Test Key equality and comparison"""
    
    def test_equality_with_string(self):
        """Test equality with string"""
        assert Key("test_key") == "test_key"
        assert "test_key" == Key("test_key")
    
    def test_equality_with_key(self):
        """Test equality between Keys"""
        assert Key("test_key") == Key("test_key")
    
    def test_inequality(self):
        """Test inequality"""
        assert Key("test_key") != Key("other_key")
        assert Key("test_key") != "other_key"


class TestKeySubtraction:
    """Test Key subtraction (remove first occurrence of word)"""
    
    def test_subtract_word_from_key(self):
        """Test removing a word from a key"""
        key = Key("user__profile__data")
        result = key - "profile"
        assert result == Key("user__data")
        assert isinstance(result, Key)
    
    def test_subtract_first_word(self):
        """Test removing the first word"""
        key = Key("admin__user__profile")
        result = key - "admin"
        assert result == Key("user__profile")
    
    def test_subtract_last_word(self):
        """Test removing the last word"""
        key = Key("user__profile__data")
        result = key - "data"
        assert result == Key("user__profile")
    
    def test_subtract_returns_word_when_one_left(self):
        """Test that subtracting returns Word when only one word remains"""
        key = Key("user__profile")
        result = key - "profile"
        assert result == Word("user")
        assert isinstance(result, Word)
    
    def test_subtract_with_word_object(self):
        """Test subtracting with Word object"""
        key = Key("user__profile__data")
        result = key - Word("profile")
        assert result == Key("user__data")
    
    def test_subtract_first_occurrence(self):
        """Test that subtraction removes FIRST occurrence"""
        key = Key("admin__user__admin")
        result = key - "admin"
        assert result == Key("user__admin")
    
    def test_subtract_not_found_lenient(self):
        """Test lenient mode returns unchanged when word not found"""
        key = Key("user__profile")
        result = key - "notfound"
        assert result == key
        assert result is key


class TestKeyDivision:
    """Test Key division (remove last occurrence of word)"""
    
    def test_divide_word_from_key(self):
        """Test dividing (removing last occurrence of) a word from a key"""
        key = Key("admin__user__admin")
        result = key / "admin"
        assert result == Key("admin__user")
        assert isinstance(result, Key)
    
    def test_divide_removes_last_occurrence(self):
        """Test that division removes LAST occurrence"""
        key = Key("data__user__profile__data")
        result = key / "data"
        assert result == Key("data__user__profile")
    
    def test_divide_single_occurrence(self):
        """Test dividing when word appears once"""
        key = Key("user__profile__data")
        result = key / "profile"
        assert result == Key("user__data")
    
    def test_divide_first_word(self):
        """Test dividing the first word"""
        key = Key("admin__user__profile")
        result = key / "admin"
        assert result == Key("user__profile")
    
    def test_divide_last_word(self):
        """Test dividing the last word"""
        key = Key("user__profile__data")
        result = key / "data"
        assert result == Key("user__profile")
    
    def test_divide_returns_word_when_one_left(self):
        """Test that dividing returns Word when only one word remains"""
        key = Key("user__profile")
        result = key / "profile"
        assert result == Word("user")
        assert isinstance(result, Word)
    
    def test_divide_with_word_object(self):
        """Test dividing with Word object"""
        key = Key("admin__user__admin")
        result = key / Word("admin")
        assert result == Key("admin__user")
    
    def test_divide_not_found_lenient(self):
        """Test lenient mode returns unchanged when word not found"""
        key = Key("user__profile")
        result = key / "notfound"
        assert result == key
        assert result is key


class TestKeyFloorDivision:
    """Test Key floor division (remove first occurrence of word)"""
    
    def test_floor_divide_word_from_key(self):
        """Test floor dividing (removing first occurrence of) a word from a key"""
        key = Key("admin__user__admin")
        result = key // "admin"
        assert result == Key("user__admin")
        assert isinstance(result, Key)
    
    def test_floor_divide_removes_first_occurrence(self):
        """Test that floor division removes FIRST occurrence"""
        key = Key("data__user__profile__data")
        result = key // "data"
        assert result == Key("user__profile__data")
    
    def test_floor_divide_single_occurrence(self):
        """Test floor dividing when word appears once"""
        key = Key("user__profile__data")
        result = key // "profile"
        assert result == Key("user__data")
    
    def test_floor_divide_first_word(self):
        """Test floor dividing the first word"""
        key = Key("admin__user__profile")
        result = key // "admin"
        assert result == Key("user__profile")
    
    def test_floor_divide_last_word(self):
        """Test floor dividing the last word"""
        key = Key("user__profile__data")
        result = key // "data"
        assert result == Key("user__profile")
    
    def test_floor_divide_returns_word_when_one_left(self):
        """Test that floor dividing returns Word when only one word remains"""
        key = Key("user__profile")
        result = key // "user"
        assert result == Word("profile")
        assert isinstance(result, Word)
    
    def test_floor_divide_with_word_object(self):
        """Test floor dividing with Word object"""
        key = Key("admin__user__admin")
        result = key // Word("admin")
        assert result == Key("user__admin")
    
    def test_floor_divide_not_found_lenient(self):
        """Test lenient mode returns unchanged when word not found"""
        key = Key("user__profile")
        result = key // "notfound"
        assert result == key
        assert result is key



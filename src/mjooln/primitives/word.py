# Copyright (c) 2020 Vemund Halmø Aarstrand
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import re

from mjooln.environment import PRIMITIVES__STRICT_OPERATORS


class Word(str):
    """Immutable string containing only lowercase letters and digits
    
    Word is the atomic unit - it only allows:
    - Lowercase letters (a-z)
    - Digits (0-9)
    
    No underscores, no uppercase, no special characters.
    
    Examples:
        # >>> word = Word("user123")
        # >>> word
        # Word('user123')
        #
        # >>> Word("valid_token")  # Raises ValueError - no underscores
        # >>> Word("Invalid")       # Raises ValueError - no uppercase
        # >>> Word("has-dash")      # Raises ValueError - no special chars
    """
    
    # Pattern: only lowercase letters and digits
    _PATTERN = re.compile(r'^[a-z0-9]+$')

    @classmethod
    def is_seed(cls, value):
        if isinstance(value, int):
            value = str(value)
        elif not isinstance(value, str):
            return False

        return cls._PATTERN.match(value)

    def __new__(cls, value):
        """Create a new Word instance
        
        Args:
            value: String to create Word from (must be lowercase alphanumeric)
        
        Raises:
            ValueError: If value contains invalid characters
        """
        # Glass pattern - if already a Word, return it
        if isinstance(value, cls):
            return value
        
        # Convert to string
        value = str(value)
        
        # Allow empty string for Word.none()
        if not value:
            return super().__new__(cls, "")
        
        # Validate format
        if not cls.is_seed(value):
            raise ValueError(
                f"Invalid word: '{value}'. "
                f"Word must contain only lowercase letters (a-z) and digits (0-9)"
            )
        
        return super().__new__(cls, value)
    
    def __repr__(self):
        return f"Word('{self}')"
    
    def __add__(self, other):
        """Add Word to another Word or string to create a Sentence
        
        Args:
            other: Word or string to add
            
        Returns:
            Sentence with words joined by underscore
            
        Examples:
            >>> word1 = Word("user")
            >>> word2 = Word("profile")
            >>> word1 + word2
            Sentence('user_profile')
            >>> word1 + "data"
            Sentence('user_data')
        """
        from mjooln.primitives.sentence import Sentence
        
        if isinstance(other, (Word, str)):
            return Sentence(f"{self}_{other}")
        return NotImplemented
    
    def __radd__(self, other):
        """Support string + Word to create a Sentence
        
        Args:
            other: String or Word to add
            
        Returns:
            Sentence with words joined by underscore
        """
        from mjooln.primitives.sentence import Sentence
        
        if isinstance(other, (Word, str)):
            return Sentence(f"{other}_{self}")
        return NotImplemented
    
    def __sub__(self, other):
        """Subtraction behavior depends on PRIMITIVES__STRICT_OPERATORS
        
        In strict mode (default True): Always raises TypeError
        In lenient mode (False): Returns the word unchanged
        
        Word is an atomic unit and cannot be subdivided.
        
        Args:
            other: Any value
            
        Returns:
            In lenient mode: Returns self unchanged
            
        Raises:
            TypeError: In strict mode, always raised
            
        Examples:
            >>> # Strict mode
            >>> word = Word("user")
            >>> word - "u"  # Raises TypeError
            
            >>> # Lenient mode
            >>> word = Word("user")
            >>> word - "u"  # Returns Word("user")
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        if PRIMITIVES__STRICT_OPERATORS:
            raise TypeError(
                f"Cannot subtract from Word '{self}'. "
                f"Word is an atomic unit and cannot be subdivided. "
                f"Consider using Sentence if you need to work with composite values."
            )
        else:
            # Lenient mode: return unchanged
            return self
    
    def __mul__(self, other):
        """Multiply (concatenate) Word with another Word or string to create new Word
        
        Joins two words directly without separator to create a new atomic Word.
        
        Args:
            other: Word or string to concatenate
            
        Returns:
            New Word with concatenated value
            
        Raises:
            ValueError: If result is not a valid Word
            
        Examples:
            >>> word1 = Word("user")
            >>> word2 = Word("123")
            >>> word1 * word2
            Word('user123')
            >>> word1 * "data"
            Word('userdata')
        """
        if isinstance(other, (Word, str)):
            return Word(str(self) + str(other))
        else:

        return Word(concatenated)  # Will validate
    
    def __rmul__(self, other):
        """Support string * Word multiplication
        
        Args:
            other: String or Word to concatenate
            
        Returns:
            New Word with concatenated value
        """
        concatenated = str(other) + str(self)
        return Word(concatenated)  # Will validate
    
    def __truediv__(self, other):
        """Divide (remove substring) from Word to create new Word
        
        Removes the LAST occurrence of the substring from the word.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises ValueError if substring not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Word.none() if empty
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Word with last occurrence of substring removed
            
        Raises:
            ValueError: In strict mode, if substring not found or result would be empty
            
        Examples:
            >>> word = Word("user123")
            >>> word / "123"
            Word('user')
            >>> word = Word("abcdefabc")
            >>> word / "abc"  # Removes LAST occurrence
            Word('abcdef')
            >>> word = Word("user123data")
            >>> word / "123"
            Word('userdata')
            
            >>> # Lenient mode
            >>> word = Word("user")
            >>> word / "notfound"  # Returns unchanged
            Word('user')
            >>> word / "user"  # Returns Word.none()
            Word('')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        word_str = str(self)
        substr = str(other)
        
        # Check if substring exists
        if substr not in word_str:
            if PRIMITIVES__STRICT_OPERATORS:
                raise ValueError(
                    f"Cannot divide Word '{self}' by '{substr}'. "
                    f"Substring '{substr}' not found in word."
                )
            else:
                # Lenient mode: return unchanged
                return self
        
        # Remove LAST occurrence using rsplit
        parts = word_str.rsplit(substr, 1)
        result = ''.join(parts)
        
        # Check if result would be empty
        if not result:
            if PRIMITIVES__STRICT_OPERATORS:
                raise ValueError(
                    f"Cannot divide Word '{self}' by '{substr}'. "
                    f"Division would result in empty word."
                )
            else:
                # Lenient mode: return Word.none()
                return Word.none()
        
        return Word(result)  # Will validate
    
    def __floordiv__(self, other):
        """Floor divide (remove first occurrence of substring) from Word
        
        Removes the FIRST occurrence of the substring from the word.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises ValueError if substring not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Word.none() if empty
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Word with first occurrence of substring removed
            
        Raises:
            ValueError: In strict mode, if substring not found or result would be empty
            
        Examples:
            >>> word = Word("adminuser")
            >>> word // "admin"
            Word('user')
            >>> word = Word("abcdefabc")
            >>> word // "abc"  # Removes FIRST occurrence
            Word('defabc')
            >>> word = Word("user123data")
            >>> word // "123"
            Word('userdata')
            
            >>> # Lenient mode
            >>> word = Word("user")
            >>> word // "notfound"  # Returns unchanged
            Word('user')
            >>> word // "user"  # Returns Word.none()
            Word('')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        word_str = str(self)
        substr = str(other)
        
        # Check if substring exists
        if substr not in word_str:
            if PRIMITIVES__STRICT_OPERATORS:
                raise ValueError(
                    f"Cannot floor divide Word '{self}' by '{substr}'. "
                    f"Substring '{substr}' not found in word."
                )
            else:
                # Lenient mode: return unchanged
                return self
        
        # Remove FIRST occurrence
        result = word_str.replace(substr, '', 1)
        
        # Check if result would be empty
        if not result:
            if PRIMITIVES__STRICT_OPERATORS:
                raise ValueError(
                    f"Cannot floor divide Word '{self}' by '{substr}'. "
                    f"Division would result in empty word."
                )
            else:
                # Lenient mode: return Word.none()
                return Word.none()
        
        return Word(result)  # Will validate
    
    @classmethod
    def none(cls):
        """Return Word representation of None (empty string)
        
        Returns:
            Word(''): Empty string Word
            
        Examples:
            >>> Word.none()
            Word('')
            >>> Word.none().is_none()
            True
        """
        return cls("")
    
    def is_none(self) -> bool:
        """Check if this Word is the none value (empty string)
        
        Returns:
            bool: True if word is empty string
            
        Examples:
            >>> Word("user").is_none()
            False
            >>> Word.none().is_none()
            True
            >>> Word("").is_none()
            True
        """
        return len(self) == 0
    
    @classmethod
    def is_valid(cls, value: str) -> bool:
        """Check if a string is a valid word format
        
        Args:
            value: String to validate
            
        Returns:
            True if valid word format, False otherwise
        """
        if not value:
            return False
        return bool(cls._PATTERN.match(value))
    
    @property
    def is_numeric(self) -> bool:
        """Check if word contains only digits"""
        return self.isdigit()
    
    @property
    def is_alpha(self) -> bool:
        """Check if word contains only letters"""
        return self.isalpha()
    
    @property
    def length(self) -> int:
        """Get word length"""
        return len(self)


if __name__ == '__main__':
    w1 = Word("user123")
    print(w1)
    w2 = Word("validtoken")
    print(w2)

    print(3)

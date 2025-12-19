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


class Tok(str):
    """Immutable string containing only lowercase letters and digits
    
    Tok is a stricter variant of Word - it only allows:
    - Lowercase letters (a-z)
    - Digits (0-9)
    
    No underscores, no uppercase, no special characters.
    
    Examples:
        # >>> tok = Tok("user123")
        # >>> tok
        # Tok('user123')
        #
        # >>> Tok("valid_token")  # Raises ValueError - no underscores
        # >>> Tok("Invalid")       # Raises ValueError - no uppercase
        # >>> Tok("has-dash")      # Raises ValueError - no special chars
    """
    
    # Pattern: only lowercase letters and digits
    _PATTERN = re.compile(r'^[a-z0-9]+$')
    
    def __new__(cls, value):
        """Create a new Tok instance
        
        Args:
            value: String to create Tok from (must be lowercase alphanumeric)
        
        Raises:
            ValueError: If value contains invalid characters
        """
        # Glass pattern - if already a Tok, return it
        if isinstance(value, cls):
            return value
        
        # Convert to string
        value = str(value)
        
        # Validate format
        if not value:
            raise ValueError("Tok cannot be empty")
        
        if not cls._PATTERN.match(value):
            raise ValueError(
                f"Invalid tok: '{value}'. "
                f"Tok must contain only lowercase letters (a-z) and digits (0-9)"
            )
        
        return super().__new__(cls, value)
    
    def __repr__(self):
        return f"Tok('{self}')"
    
    def __add__(self, other):
        """Add Tok to another Tok or string to create a Word
        
        Args:
            other: Tok or string to add
            
        Returns:
            Word with toks joined by underscore
            
        Examples:
            >>> tok1 = Tok("user")
            >>> tok2 = Tok("profile")
            >>> tok1 + tok2
            Word('user_profile')
            >>> tok1 + "data"
            Word('user_data')
        """
        from mjooln.primitives.word import Word
        
        if isinstance(other, (Tok, str)):
            return Word(f"{self}_{other}")
        return NotImplemented
    
    def __radd__(self, other):
        """Support string + Tok to create a Word
        
        Args:
            other: String or Tok to add
            
        Returns:
            Word with toks joined by underscore
        """
        from mjooln.primitives.word import Word
        
        if isinstance(other, (Tok, str)):
            return Word(f"{other}_{self}")
        return NotImplemented
    
    def __sub__(self, other):
        """Subtraction is not supported for Tok
        
        Tok is an atomic unit and cannot be subdivided.
        
        Args:
            other: Any value
            
        Raises:
            TypeError: Always raised as Tok cannot be subdivided
            
        Examples:
            >>> tok = Tok("user")
            >>> tok - "u"  # Raises TypeError
        """
        raise TypeError(
            f"Cannot subtract from Tok '{self}'. "
            f"Tok is an atomic unit and cannot be subdivided. "
            f"Consider using Word if you need to work with composite values."
        )
    
    def __mul__(self, other):
        """Multiply (concatenate) Tok with another Tok or string to create new Tok
        
        Joins two toks directly without separator to create a new atomic Tok.
        
        Args:
            other: Tok or string to concatenate
            
        Returns:
            New Tok with concatenated value
            
        Raises:
            ValueError: If result is not a valid Tok
            
        Examples:
            >>> tok1 = Tok("user")
            >>> tok2 = Tok("123")
            >>> tok1 * tok2
            Tok('user123')
            >>> tok1 * "data"
            Tok('userdata')
        """
        concatenated = str(self) + str(other)
        return Tok(concatenated)  # Will validate
    
    def __rmul__(self, other):
        """Support string * Tok multiplication
        
        Args:
            other: String or Tok to concatenate
            
        Returns:
            New Tok with concatenated value
        """
        concatenated = str(other) + str(self)
        return Tok(concatenated)  # Will validate
    
    def __truediv__(self, other):
        """Divide (remove substring) from Tok to create new Tok
        
        Removes the first occurrence of the substring from the tok.
        
        Args:
            other: Tok or string to remove
            
        Returns:
            New Tok with substring removed
            
        Raises:
            ValueError: If substring not found or result would be empty or invalid
            
        Examples:
            >>> tok = Tok("user123")
            >>> tok / "123"
            Tok('user')
            >>> tok = Tok("adminuser")
            >>> tok / "admin"
            Tok('user')
            >>> tok = Tok("user123data")
            >>> tok / "123"
            Tok('userdata')
        """
        tok_str = str(self)
        substr = str(other)
        
        # Check if substring exists
        if substr not in tok_str:
            raise ValueError(
                f"Cannot divide Tok '{self}' by '{substr}'. "
                f"Substring '{substr}' not found in tok."
            )
        
        # Remove first occurrence
        result = tok_str.replace(substr, '', 1)
        
        # Check if result would be empty
        if not result:
            raise ValueError(
                f"Cannot divide Tok '{self}' by '{substr}'. "
                f"Division would result in empty tok."
            )
        
        return Tok(result)  # Will validate
    
    @classmethod
    def is_valid(cls, value: str) -> bool:
        """Check if a string is a valid tok format
        
        Args:
            value: String to validate
            
        Returns:
            True if valid tok format, False otherwise
        """
        if not value:
            return False
        return bool(cls._PATTERN.match(value))
    
    @property
    def is_numeric(self) -> bool:
        """Check if tok contains only digits"""
        return self.isdigit()
    
    @property
    def is_alpha(self) -> bool:
        """Check if tok contains only letters"""
        return self.isalpha()
    
    @property
    def length(self) -> int:
        """Get tok length"""
        return len(self)


if __name__ == '__main__':
    t1 = Tok("user123")
    print(t1)
    t2 = Tok("validtoken")
    print(t2)

    print(3)
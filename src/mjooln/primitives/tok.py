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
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

import logging
import re
import string
from typing import Self, Callable

from mjooln.exception import (
    BadWord,
)
from mjooln.environment import (
    WORD__MINIMUM_LENGTH,
    WORD__TOKEN_SEPARATOR,
    KEY__WORD_SEPARATOR,
)
from mjooln.primitives.tok import Tok


class Word(str):
    """
    Defines a short string with limitations

    - Minimum length is set in Environment with default 1
    - Empty word is ``n_o_n_e``
    - Allowed characters are

        - Lower case ascii ``a-z``
        - Digits ``0-9``
        - Underscore ``_``

    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - Can not contain double underscore since it acts as separator for words
      in :class:`.Key`

    Sample words::

        "simple"

        "with_longer_name"
        "digit1"
        "longer_digit2"

    """

    logger = logging.getLogger(__name__)

    REGEX = rf"(?!.*{KEY__WORD_SEPARATOR}.*)[a-z0-9][a-z_0-9]*[a-z0-9]"
    _REGEX = re.compile(REGEX)

    NONE = "n_o_n_e"

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def none(cls):
        """
        Return Word repesentation of ``None``

        :return: ``n_o_n_e``
        :rtype: Word
        """
        return cls(cls.NONE)


    def __new__(cls, word: str) -> Self:
        if not cls.is_seed(word):
            raise BadWord(f"Invalid word: '{word}'; "
                          f"A word can only have lowercase ascii letters, digits and underscores. "
                          f"It can not start or end with underscores.")
        return super().__new__(cls, word)

    def __repr__(self):
        return f"Word('{self}')"

    def __add__(self, other):
        """Add Word to another Word, Tok, or string
        
        Args:
            other: Word, Tok, or string to add
            
        Returns:
            Key when adding Word + Word
            Word when adding Word + Tok or Word + string
            
        Examples:
            >>> word1 = Word("user")
            >>> word2 = Word("profile")
            >>> word1 + word2
            Key('user__profile')
            >>> word1 + "data"
            Word('user_data')
        """
        if isinstance(other, Word):
            from mjooln.primitives.key import Key
            return Key([self, other])
        elif isinstance(other, str):
            return Word(f"{self}_{other}")
        return NotImplemented

    def __radd__(self, other):
        """Support string/Tok + Word
        
        Args:
            other: String, Tok, or Word to add
            
        Returns:
            Key when adding Word + Word
            Word when adding string/Tok + Word
        """
        if isinstance(other, Word):
            from mjooln.primitives.key import Key
            return Key([other, self])
        elif isinstance(other, str):
            return Word(f"{other}_{self}")
        return NotImplemented

    def __sub__(self, other):
        """Subtract (remove) tok from Word
        
        Removes the first occurrence of the tok from the word.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises BadWord if tok not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Word.none() if empty
        
        Args:
            other: Tok or string to remove
            
        Returns:
            New Word with tok removed
            
        Raises:
            BadWord: In strict mode, if tok not found or result would be empty
            
        Examples:
            >>> word = Word("user_profile_data")
            >>> word - "profile"
            Word('user_data')
            >>> word = Word("admin_user_admin")
            >>> word - "admin"  # Removes first occurrence
            Word('user_admin')
            
            >>> # Lenient mode
            >>> word = Word("user_profile")
            >>> word - "notfound"  # Returns unchanged
            Word('user_profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        tok_str = str(other)
        
        # Get list of toks
        toks_list = list(self.toks())
        
        # Find and remove first occurrence
        found = False
        for i, tok in enumerate(toks_list):
            if str(tok) == tok_str:
                toks_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Tok '{tok_str}' not found in word '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not toks_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Cannot remove '{tok_str}' from '{self}' - would result in empty word")
            else:
                # Lenient mode: return Word.none()
                return Word.none()
        
        return Word(WORD__TOKEN_SEPARATOR.join(str(t) for t in toks_list))
    
    def __truediv__(self, other):
        """Divide (remove last occurrence of tok) from Word
        
        Removes the LAST occurrence of the tok from the word.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises BadWord if tok not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Word.none() if empty
        
        Args:
            other: Tok or string to remove
            
        Returns:
            New Word with last occurrence of tok removed
            
        Raises:
            BadWord: In strict mode, if tok not found or result would be empty
            
        Examples:
            >>> word = Word("admin_user_admin")
            >>> word / "admin"  # Removes LAST occurrence
            Word('admin_user')
            >>> word = Word("user_profile_data")
            >>> word / "data"
            Word('user_profile')
            
            >>> # Lenient mode
            >>> word = Word("user_profile")
            >>> word / "notfound"  # Returns unchanged
            Word('user_profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        tok_str = str(other)
        
        # Get list of toks
        toks_list = list(self.toks())
        
        # Find and remove last occurrence
        found = False
        for i in range(len(toks_list) - 1, -1, -1):
            if str(toks_list[i]) == tok_str:
                toks_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Tok '{tok_str}' not found in word '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not toks_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Cannot remove '{tok_str}' from '{self}' - would result in empty word")
            else:
                # Lenient mode: return Word.none()
                return Word.none()
        
        return Word(WORD__TOKEN_SEPARATOR.join(str(t) for t in toks_list))
    
    def __floordiv__(self, other):
        """Floor divide (remove first occurrence of tok) from Word
        
        Removes the FIRST occurrence of the tok from the word.
        This is the same as __sub__ but using // operator for symmetry with Tok.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises BadWord if tok not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Word.none() if empty
        
        Args:
            other: Tok or string to remove
            
        Returns:
            New Word with first occurrence of tok removed
            
        Raises:
            BadWord: In strict mode, if tok not found or result would be empty
            
        Examples:
            >>> word = Word("admin_user_admin")
            >>> word // "admin"  # Removes FIRST occurrence
            Word('user_admin')
            >>> word = Word("user_profile_data")
            >>> word // "user"
            Word('profile_data')
            
            >>> # Lenient mode
            >>> word = Word("user_profile")
            >>> word // "notfound"  # Returns unchanged
            Word('user_profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        tok_str = str(other)
        
        # Get list of toks
        toks_list = list(self.toks())
        
        # Find and remove first occurrence
        found = False
        for i, tok in enumerate(toks_list):
            if str(tok) == tok_str:
                toks_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Tok '{tok_str}' not found in word '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not toks_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Cannot remove '{tok_str}' from '{self}' - would result in empty word")
            else:
                # Lenient mode: return Word.none()
                return Word.none()
        
        return Word(WORD__TOKEN_SEPARATOR.join(str(t) for t in toks_list))

    def is_none(self):
        """
        Check if word is ``n_o_n_e``, i.e. word representation of ``None``

        :rtype: bool
        """
        return self == self.NONE

    # Tok-level operations
    
    def toks(self) -> tuple[Tok, ...]:
        """Split word into tuple of Toks (underscore-separated)
        
        Returns:
            Tuple of Tok objects
            
        Examples:
            >>> word = Word("user_profile")
            >>> word.toks()
            (Tok('user'), Tok('profile'))
        """
        return tuple(Tok(part) for part in self.split(WORD__TOKEN_SEPARATOR))
    
    def filter_toks(self, predicate: Callable[[Tok], bool]) -> 'Word':
        """Filter toks by predicate and return new Word
        
        Args:
            predicate: Function that takes a Tok and returns bool
            
        Returns:
            New Word with filtered toks
            
        Examples:
            >>> word = Word("a1_b2_c3")
            >>> word.filter_toks(lambda t: t.is_alpha)
            Word('a1_c3')
        """
        filtered = tuple(t for t in self.toks() if predicate(t))
        if not filtered:
            raise BadWord("Filter resulted in empty word")
        return Word(WORD__TOKEN_SEPARATOR.join(filtered))
    
    def map_toks(self, func: Callable[[Tok], Tok | str]) -> 'Word':
        """Apply function to each tok and return new Word
        
        Args:
            func: Function that takes a Tok and returns a Tok or str
            
        Returns:
            New Word with mapped toks
            
        Examples:
            >>> word = Word("user_profile")
            >>> word.map_toks(lambda t: t[:3])  # First 3 chars
            Word('use_pro')
        """
        mapped = tuple(func(t) for t in self.toks())
        return Word(WORD__TOKEN_SEPARATOR.join(str(t) for t in mapped))
    
    @property
    def first_tok(self) -> Tok:
        """Get the first tok in the word"""
        return self.toks()[0]
    
    @property
    def last_tok(self) -> Tok:
        """Get the last tok in the word"""
        return self.toks()[-1]
    
    @property
    def tok_count(self) -> int:
        """Get the number of toks in the word"""
        return len(self.toks())


if __name__ == '__main__':
    word = Word("user_profile")
    print(word)

    print(3)
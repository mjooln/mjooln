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
from mjooln.primitives.word import Word


class Sentence(str):
    """
    Defines a short string with limitations

    - Minimum length is set in Environment with default 1
    - Empty sentence is ``n_o_n_e``
    - Allowed characters are

        - Lower case ascii ``a-z``
        - Digits ``0-9``
        - Underscore ``_``

    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - Can not contain double underscore since it acts as separator for sentences
      in :class:`.Strand`

    Sample sentences::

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
        Return Sentence repesentation of ``None``

        :return: ``n_o_n_e``
        :rtype: Sentence
        """
        return cls(cls.NONE)


    def __new__(cls, sentence: str) -> Self:
        if not cls.is_seed(sentence):
            raise BadWord(f"Invalid sentence: '{sentence}'; "
                          f"A sentence can only have lowercase ascii letters, digits and underscores. "
                          f"It can not start or end with underscores.")
        return super().__new__(cls, sentence)

    def __repr__(self):
        return f"Sentence('{self}')"

    def __add__(self, other):
        """Add Sentence to another Sentence, Word, or string
        
        Args:
            other: Sentence, Word, or string to add
            
        Returns:
            Strand when adding Sentence + Sentence
            Sentence when adding Sentence + Word or Sentence + string
            
        Examples:
            >>> sent1 = Sentence("user")
            >>> sent2 = Sentence("profile")
            >>> sent1 + sent2
            Strand('user__profile')
            >>> sent1 + "data"
            Sentence('user_data')
        """
        if isinstance(other, Sentence):
            from mjooln.primitives.strand import Strand
            return Strand([self, other])
        elif isinstance(other, str):
            return Sentence(f"{self}_{other}")
        return NotImplemented

    def __radd__(self, other):
        """Support string/Word + Sentence
        
        Args:
            other: String, Word, or Sentence to add
            
        Returns:
            Strand when adding Sentence + Sentence
            Sentence when adding string/Word + Sentence
        """
        if isinstance(other, Sentence):
            from mjooln.primitives.strand import Strand
            return Strand([other, self])
        elif isinstance(other, str):
            return Sentence(f"{other}_{self}")
        return NotImplemented

    def __sub__(self, other):
        """Subtract (remove) word from Sentence
        
        Removes the first occurrence of the word from the sentence.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises BadWord if word not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Sentence.none() if empty
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Sentence with word removed
            
        Raises:
            BadWord: In strict mode, if word not found or result would be empty
            
        Examples:
            >>> sentence = Sentence("user_profile_data")
            >>> sentence - "profile"
            Sentence('user_data')
            >>> sentence = Sentence("admin_user_admin")
            >>> sentence - "admin"  # Removes first occurrence
            Sentence('user_admin')
            
            >>> # Lenient mode
            >>> sentence = Sentence("user_profile")
            >>> sentence - "notfound"  # Returns unchanged
            Sentence('user_profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        word_str = str(other)
        
        # Get list of words
        words_list = list(self.words())
        
        # Find and remove first occurrence
        found = False
        for i, word in enumerate(words_list):
            if str(word) == word_str:
                words_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Word '{word_str}' not found in sentence '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not words_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Cannot remove '{word_str}' from '{self}' - would result in empty sentence")
            else:
                # Lenient mode: return Sentence.none()
                return Sentence.none()
        
        return Sentence(WORD__TOKEN_SEPARATOR.join(str(w) for w in words_list))
    
    def __truediv__(self, other):
        """Divide (remove last occurrence of word) from Sentence
        
        Removes the LAST occurrence of the word from the sentence.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises BadWord if word not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Sentence.none() if empty
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Sentence with last occurrence of word removed
            
        Raises:
            BadWord: In strict mode, if word not found or result would be empty
            
        Examples:
            >>> sentence = Sentence("admin_user_admin")
            >>> sentence / "admin"  # Removes LAST occurrence
            Sentence('admin_user')
            >>> sentence = Sentence("user_profile_data")
            >>> sentence / "data"
            Sentence('user_profile')
            
            >>> # Lenient mode
            >>> sentence = Sentence("user_profile")
            >>> sentence / "notfound"  # Returns unchanged
            Sentence('user_profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        word_str = str(other)
        
        # Get list of words
        words_list = list(self.words())
        
        # Find and remove last occurrence
        found = False
        for i in range(len(words_list) - 1, -1, -1):
            if str(words_list[i]) == word_str:
                words_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Word '{word_str}' not found in sentence '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not words_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Cannot remove '{word_str}' from '{self}' - would result in empty sentence")
            else:
                # Lenient mode: return Sentence.none()
                return Sentence.none()
        
        return Sentence(WORD__TOKEN_SEPARATOR.join(str(w) for w in words_list))
    
    def __floordiv__(self, other):
        """Floor divide (remove first occurrence of word) from Sentence
        
        Removes the FIRST occurrence of the word from the sentence.
        This is the same as __sub__ but using // operator for symmetry with Word.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises BadWord if word not found or result empty
        - Lenient mode (False): Returns unchanged if not found, Sentence.none() if empty
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Sentence with first occurrence of word removed
            
        Raises:
            BadWord: In strict mode, if word not found or result would be empty
            
        Examples:
            >>> sentence = Sentence("admin_user_admin")
            >>> sentence // "admin"  # Removes FIRST occurrence
            Sentence('user_admin')
            >>> sentence = Sentence("user_profile_data")
            >>> sentence // "user"
            Sentence('profile_data')
            
            >>> # Lenient mode
            >>> sentence = Sentence("user_profile")
            >>> sentence // "notfound"  # Returns unchanged
            Sentence('user_profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        word_str = str(other)
        
        # Get list of words
        words_list = list(self.words())
        
        # Find and remove first occurrence
        found = False
        for i, word in enumerate(words_list):
            if str(word) == word_str:
                words_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Word '{word_str}' not found in sentence '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not words_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise BadWord(f"Cannot remove '{word_str}' from '{self}' - would result in empty sentence")
            else:
                # Lenient mode: return Sentence.none()
                return Sentence.none()
        
        return Sentence(WORD__TOKEN_SEPARATOR.join(str(w) for w in words_list))

    def is_none(self):
        """
        Check if sentence is ``n_o_n_e``, i.e. sentence representation of ``None``

        :rtype: bool
        """
        return self == self.NONE

    # Word-level operations
    
    def words(self) -> tuple[Word, ...]:
        """Split sentence into tuple of Words (underscore-separated)
        
        Returns:
            Tuple of Word objects
            
        Examples:
            >>> sentence = Sentence("user_profile")
            >>> sentence.words()
            (Word('user'), Word('profile'))
        """
        return tuple(Word(part) for part in self.split(WORD__TOKEN_SEPARATOR))
    
    def filter_words(self, predicate: Callable[[Word], bool]) -> 'Sentence':
        """Filter words by predicate and return new Sentence
        
        Args:
            predicate: Function that takes a Word and returns bool
            
        Returns:
            New Sentence with filtered words
            
        Examples:
            >>> sentence = Sentence("a1_b2_c3")
            >>> sentence.filter_words(lambda w: w.is_alpha)
            Sentence('a1_c3')
        """
        filtered = tuple(w for w in self.words() if predicate(w))
        if not filtered:
            raise BadWord("Filter resulted in empty sentence")
        return Sentence(WORD__TOKEN_SEPARATOR.join(filtered))
    
    def map_words(self, func: Callable[[Word], Word | str]) -> 'Sentence':
        """Apply function to each word and return new Sentence
        
        Args:
            func: Function that takes a Word and returns a Word or str
            
        Returns:
            New Sentence with mapped words
            
        Examples:
            >>> sentence = Sentence("user_profile")
            >>> sentence.map_words(lambda w: w[:3])  # First 3 chars
            Sentence('use_pro')
        """
        mapped = tuple(func(w) for w in self.words())
        return Sentence(WORD__TOKEN_SEPARATOR.join(str(w) for w in mapped))
    
    @property
    def first_word(self) -> Word:
        """Get the first word in the sentence"""
        return self.words()[0]
    
    @property
    def last_word(self) -> Word:
        """Get the last word in the sentence"""
        return self.words()[-1]
    
    @property
    def word_count(self) -> int:
        """Get the number of words in the sentence"""
        return len(self.words())


if __name__ == '__main__':
    sentence = Sentence("user_profile")
    print(sentence)

    print(3)

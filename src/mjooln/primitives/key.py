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

import string
import re
from typing import Self, Callable

from mjooln.environment import (
    WORD__MINIMUM_LENGTH,
    KEY__WORD_SEPARATOR,
    ATOM__CLASS_SEPARATOR,
)
from mjooln.exception import InvalidKey, AngryElf, BadWord, PixieInPipeline
from mjooln.core import Seed, Glass
from mjooln.primitives.word import Word


class Key(str):
    """
    Defines key string with limitations:

    - Minimum length is 2
    - Allowed characters are:

        - Lower case ascii (a-z)
        - Digits (0-9)
        - Underscore (``_``)
        - Double underscore (``__``)

    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - The double underscore act as separator for :class:`.Word`
      in the key
    - Triple underscore is reserved for separating keys from other keys or
      seeds, such as in class :class:`.Atom`

    Sample keys::

        "simple"

        "with_longer_name"
        "digit1"
        "longer_digit2"
        "word_one__word_two__word_three"
        "word1__word2__word3"
        "word_1__word_2__word_3"

    """

    REGEX = rf"(?!.*{ATOM__CLASS_SEPARATOR}.*)[a-z][a-z_0-9]*[a-z0-9]"
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def from_seed(cls, seed: str):
        """Create Key from seed string"""
        return cls(seed)

    @classmethod
    def from_words(cls, *args):
        """Create Key from words: Key.from_words('word1', 'word2') or Key.from_words(['word1', 'word2'])"""
        if len(args) == 1:
            arg = args[0]
            if isinstance(arg, (tuple, list)):
                words = tuple(Word(w) if not isinstance(w, Word) else w for w in arg)
                return cls(KEY__WORD_SEPARATOR.join(str(w) for w in words))
            return cls(arg)
        words = tuple(Word(w) if not isinstance(w, Word) else w for w in args)
        return cls(KEY__WORD_SEPARATOR.join(str(w) for w in words))

    def __new__(cls, key: str | list | tuple, *args) -> Self:
        if args:
            key = [key] + list(args)
        # Handle different input types
        if isinstance(key, (list, tuple)):
            # Convert each element to Word and join
            words = tuple(Word(w) if not isinstance(w, Word) else w for w in key)
            key_str = KEY__WORD_SEPARATOR.join(str(w) for w in words)
        else:
            key_str = key

        # Validate the complete key
        if not cls.is_seed(key_str):
            raise InvalidKey(f"Invalid key: '{key_str}'")

        return super().__new__(cls, key_str)

    def __repr__(self):
        return f"Key('{self}')"

    # Word-level operations
    
    def words(self) -> tuple[Word, ...]:
        """Split key into tuple of Words (double-underscore separated)
        
        Returns:
            Tuple of Word objects
            
        Examples:
            >>> key = Key("user__profile__data")
            >>> key.words()
            (Word('user'), Word('profile'), Word('data'))
        """
        return tuple(Word(w) for w in self.split(KEY__WORD_SEPARATOR))
    
    def filter_words(self, predicate: Callable[[Word], bool]) -> 'Key':
        """Filter words by predicate and return new Key
        
        Args:
            predicate: Function that takes a Word and returns bool
            
        Returns:
            New Key with filtered words
            
        Examples:
            >>> key = Key("a__bb__ccc")
            >>> key.filter_words(lambda w: len(w) > 1)
            Key('bb__ccc')
        """
        filtered = tuple(w for w in self.words() if predicate(w))
        if not filtered:
            raise InvalidKey("Filter resulted in empty key")
        return Key(KEY__WORD_SEPARATOR.join(filtered))
    
    def map_words(self, func: Callable[[Word], Word | str]) -> 'Key':
        """Apply function to each word and return new Key
        
        Args:
            func: Function that takes a Word and returns a Word or str
            
        Returns:
            New Key with mapped words
            
        Examples:
            >>> key = Key("user__profile")
            >>> key.map_words(lambda w: w[:3])  # First 3 chars
            Key('use__pro')
        """
        mapped = tuple(func(w) for w in self.words())
        return Key(KEY__WORD_SEPARATOR.join(str(w) for w in mapped))

    @property
    def first_word(self):
        """Return first word"""
        return self.words()[0]

    @property
    def last_word(self):
        """Return last word"""
        return self.words()[-1]
    
    @property
    def word_count(self) -> int:
        """Return number of words in key"""
        return len(self.words())

    @property
    def first(self):
        """Return first word (alias for first_word)"""
        return self.first_word

    @property
    def last(self):
        """Return last word (alias for last_word)"""
        return self.last_word

    def __add__(self, other):
        """Add words or keys together"""
        if isinstance(other, Key):
            return Key(self.words() + other.words())
        elif isinstance(other, Word):
            return Key(self.words() + (other,))
        elif isinstance(other, str):
            return Key(self.words() + (Word(other),))
        return NotImplemented

    def __radd__(self, other):
        """Support Word + Key"""
        if isinstance(other, Word):
            return Key((other,) + self.words())
        elif isinstance(other, str):
            return Key((Word(other),) + self.words())
        return NotImplemented
    
    def __sub__(self, other):
        """Subtract (remove) word from Key
        
        Removes the first occurrence of the word from the key.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises InvalidKey if word not found or result empty
        - Lenient mode (False): Returns unchanged if not found, returns single word if one remains
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Key with word removed (or Word if only one word remains)
            
        Raises:
            InvalidKey: In strict mode, if word not found or result would be empty
            
        Examples:
            >>> key = Key("user__profile__data")
            >>> key - "profile"
            Key('user__data')
            >>> key = Key("admin__user__admin")
            >>> key - "admin"  # Removes first occurrence
            Key('user__admin')
            
            >>> # Lenient mode
            >>> key = Key("user__profile")
            >>> key - "notfound"  # Returns unchanged
            Key('user__profile')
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
                raise InvalidKey(f"Word '{word_str}' not found in key '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not words_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Cannot remove '{word_str}' from '{self}' - would result in empty key")
            else:
                # Lenient mode: return single word (can't have empty key)
                # This shouldn't happen normally but return unchanged for safety
                return self
        
        # If only one word left, return as Word
        if len(words_list) == 1:
            return words_list[0]
        
        return Key(KEY__WORD_SEPARATOR.join(str(w) for w in words_list))
    
    def __truediv__(self, other):
        """Divide (remove last occurrence of word) from Key
        
        Removes the LAST occurrence of the word from the key.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises InvalidKey if word not found or result empty
        - Lenient mode (False): Returns unchanged if not found, returns single word if one remains
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Key with last occurrence of word removed (or Word if only one word remains)
            
        Raises:
            InvalidKey: In strict mode, if word not found or result would be empty
            
        Examples:
            >>> key = Key("admin__user__admin")
            >>> key / "admin"  # Removes LAST occurrence
            Key('admin__user')
            >>> key = Key("user__profile__data")
            >>> key / "data"
            Key('user__profile')
            
            >>> # Lenient mode
            >>> key = Key("user__profile")
            >>> key / "notfound"  # Returns unchanged
            Key('user__profile')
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
                raise InvalidKey(f"Word '{word_str}' not found in key '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not words_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Cannot remove '{word_str}' from '{self}' - would result in empty key")
            else:
                # Lenient mode: return unchanged
                return self
        
        # If only one word left, return as Word
        if len(words_list) == 1:
            return words_list[0]
        
        return Key(KEY__WORD_SEPARATOR.join(str(w) for w in words_list))
    
    def __floordiv__(self, other):
        """Floor divide (remove first occurrence of word) from Key
        
        Removes the FIRST occurrence of the word from the key.
        This is the same as __sub__ but using // operator for symmetry.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises InvalidKey if word not found or result empty
        - Lenient mode (False): Returns unchanged if not found, returns single word if one remains
        
        Args:
            other: Word or string to remove
            
        Returns:
            New Key with first occurrence of word removed (or Word if only one word remains)
            
        Raises:
            InvalidKey: In strict mode, if word not found or result would be empty
            
        Examples:
            >>> key = Key("admin__user__admin")
            >>> key // "admin"  # Removes FIRST occurrence
            Key('user__admin')
            >>> key = Key("user__profile__data")
            >>> key // "user"
            Key('profile__data')
            
            >>> # Lenient mode
            >>> key = Key("user__profile")
            >>> key // "notfound"  # Returns unchanged
            Key('user__profile')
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
                raise InvalidKey(f"Word '{word_str}' not found in key '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not words_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Cannot remove '{word_str}' from '{self}' - would result in empty key")
            else:
                # Lenient mode: return unchanged
                return self
        
        # If only one word left, return as Word
        if len(words_list) == 1:
            return words_list[0]
        
        return Key(KEY__WORD_SEPARATOR.join(str(w) for w in words_list))

    @classmethod
    def from_branch(cls, branch: str):
        """Create Key from path-like string: 'some/key/path'"""
        words = tuple(Word(x) for x in branch.split("/"))
        return cls(KEY__WORD_SEPARATOR.join(words))

    def parts(self, parts: int|slice|None=None, join:bool=False):
        """Get parts of the key (words)
        
        Args:
            parts: Index, slice, or None for all words
            join: If True, join with KEY__WORD_SEPARATOR
            
        Returns:
            List of strings or joined string
        """
        words = self.words()
        if parts is None:
            selected = words
        else:
            selected = words[parts] if isinstance(parts, slice) else (words[parts],)
        
        if join:
            return KEY__WORD_SEPARATOR.join(str(w) for w in selected)
        else:
            return [str(w) for w in (selected if isinstance(selected, tuple) else (selected,))]


    def branch(self):
        """Return key as path: 'word1__word2' -> 'word1/word2'"""
        return self.with_separator("/")

    def with_separator(self, separator: str):
        """Replace __ separator with custom separator"""
        return separator.join(str(w) for w in self.words())


if __name__ == '__main__':
    key = Key("asdf__asd_asd__asdf")
    print(key.parts())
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
from typing import Self

from mjooln.environment import (
    WORD__MINIMUM_LENGTH,
    KEY__WORD_SEPARATOR,
    ATOM__CLASS_SEPARATOR,
)
from mjooln.exception import InvalidKey, AngryElf, BadWord, PixieInPipeline
from mjooln.core import Seed, Glass
from mjooln.primitives.word import Word
from mjooln.primitives.words import Words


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
            if isinstance(arg, (tuple, list, Words)):
                return cls(arg)
            return cls(arg)
        return cls(list(args))

    def __new__(cls, key: str|Words| list | tuple, *args) -> Self:
        if args:
            key = [key] + list(args)
        # Handle different input types
        if isinstance(key, Words):
            key_str = KEY__WORD_SEPARATOR.join(str(w) for w in key)
        elif isinstance(key, (list, tuple)):
            # Convert to Words first to validate each word
            words = Words(key)
            key_str = KEY__WORD_SEPARATOR.join(str(w) for w in words)
        else:
            key_str = key

        # Validate the complete key
        if not cls.is_seed(key_str):
            raise InvalidKey(f"Invalid key: '{key_str}'")

        return super().__new__(cls, key_str)

    def __repr__(self):
        return f"Key('{self}')"

    @property
    def words(self):
        """Return Words collection - creates new instance each time"""
        return Words([Word(w) for w in self.split(KEY__WORD_SEPARATOR)])

    @property
    def first(self):
        """Return first word"""
        return self.words.first

    @property
    def last(self):
        """Return last word"""
        return self.words.last

    def __add__(self, other):
        """Add words or keys together"""
        if isinstance(other, Key):
            return Key(self.words._words + other.words._words)
        elif isinstance(other, Word):
            words = self.words
            words.append(other)
            return Key(words)
        elif isinstance(other, str):
            words = self.words
            words.append(Word(other))
            return Key(words)
        return NotImplemented

    def __radd__(self, other):
        """Support Word + Key"""
        if isinstance(other, Word):
            words = Words([other])
            words._words += self.words._words
            return Key(words)
        elif isinstance(other, str):
            words = Words([Word(other)])
            words._words += self.words._words
            return Key(words)
        return NotImplemented

    @classmethod
    def from_branch(cls, branch: str):
        """Create Key from path-like string: 'some/key/path'"""
        words = Words([Word(x) for x in branch.split("/")])
        return cls(words)

    def parts(self, parts: int|slice|None=None, join:bool=False):
        if parts is None:
            parts = self.words
        else:
            parts = self.words[parts]
        if join:
            return str(KEY__WORD_SEPARATOR.join(parts))
        else:
            return [str(x) for x in parts]


    def branch(self):
        """Return key as path: 'word1__word2' -> 'word1/word2'"""
        return self.with_separator("/")

    def with_separator(self, separator: str):
        """Replace __ separator with custom separator"""
        return separator.join(str(w) for w in self.words)


if __name__ == '__main__':
    key = Key("asdf__asd_asd__asdf")
    print(key.parts())
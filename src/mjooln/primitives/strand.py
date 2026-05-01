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
from typing import Self, Callable

from mjooln.exception import BadWord
from mjooln.environment import (
    WORD__TOKEN_SEPARATOR,
    KEY__WORD_SEPARATOR,
)
from mjooln.primitives.word import Word


class Strand(str):

    REGEX = rf"(?!.*{KEY__WORD_SEPARATOR}.*)[a-z0-9][a-z_0-9]*[a-z0-9]"
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    def __new__(cls, strand: str) -> Self:
        if not strand:
            return super().__new__(cls, "")
        if not cls.is_seed(strand):
            raise BadWord(
                f"Invalid strand: '{strand}'; "
                f"A strand can only have lowercase ascii letters, digits and underscores. "
                f"It can not start or end with underscores."
            )
        return super().__new__(cls, strand)

    def __repr__(self):
        return f"Strand('{self}')"

    def __add__(self, other):
        """strand + strand -> Way; strand + word/str -> Strand (append to end)"""
        if isinstance(other, Strand):
            from mjooln.primitives.way import Way
            return Way([self, other])
        elif isinstance(other, str):
            return Strand(f"{self}_{other}")
        return NotImplemented

    def __radd__(self, other):
        """strand + strand -> Way; str/word + strand -> Strand (prepend)"""
        if isinstance(other, Strand):
            from mjooln.primitives.way import Way
            return Way([other, self])
        elif isinstance(other, str):
            return Strand(f"{other}_{self}")
        return NotImplemented

    def __sub__(self, other):
        """Remove last word if it matches; no effect otherwise"""
        words_list = list(self.words())
        if words_list and str(words_list[-1]) == str(other):
            words_list.pop()
            if not words_list:
                return Strand.none()
            return Strand(WORD__TOKEN_SEPARATOR.join(str(w) for w in words_list))
        return self

    def __invert__(self):
        """~strand -> reverse word order"""
        words_list = list(self.words())
        words_list.reverse()
        return Strand(WORD__TOKEN_SEPARATOR.join(str(w) for w in words_list))

    @classmethod
    def none(cls):
        return cls("")

    def is_none(self) -> bool:
        return len(self) == 0

    def words(self) -> tuple[Word, ...]:
        return tuple(Word(part) for part in self.split(WORD__TOKEN_SEPARATOR))

    def unique(self) -> 'Strand':
        seen = set()
        unique = [w for w in self.words() if not (str(w) in seen or seen.add(str(w)))]
        if not unique:
            return Strand.none()
        return Strand(WORD__TOKEN_SEPARATOR.join(str(w) for w in unique))

    def filter(self, predicate: Callable[[Word], bool]) -> 'Strand':
        filtered = tuple(w for w in self.words() if predicate(w))
        if not filtered:
            raise BadWord("Filter resulted in empty strand")
        return Strand(WORD__TOKEN_SEPARATOR.join(filtered))

    def map(self, func: Callable[[Word], Word | str]) -> 'Strand':
        mapped = tuple(func(w) for w in self.words())
        return Strand(WORD__TOKEN_SEPARATOR.join(str(w) for w in mapped))

    @property
    def first(self) -> Word:
        return self.words()[0]

    @property
    def last(self) -> Word:
        return self.words()[-1]

    @property
    def word_count(self) -> int:
        return len(self.words())

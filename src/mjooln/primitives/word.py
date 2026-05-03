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


class Word(str):
    """Immutable string containing only lowercase letters and digits (a-z, 0-9).

    Word is the atomic unit of the primitive hierarchy. It has no separators.

    Operators follow a consistent scheme across the hierarchy:
      +/-  sequence-level: add/remove at boundary, promotes to next level up
      */   content-level:  concatenate/strip within the object itself
      ~    invert:         reverse

    Specifically:
      word + word  ->  Sentence  (join with _)
      word - same  ->  Word("")  (cancel out)
      word - other ->  self      (no effect, nothing to remove at boundary)
      word * word  ->  Word      (direct string concat, no separator)
      word / word  ->  Word      (remove last occurrence of substring)
      ~word        ->  Word      (reverse the string)
    """

    REGEX = r'^[a-z0-9]+$'
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, value):
        if isinstance(value, int):
            value = str(value)
        elif not isinstance(value, str):
            return False
        return bool(cls._REGEX.match(value))

    @classmethod
    def from_seed(cls, seed: str) -> "Word":
        """Create Word from seed string."""
        return cls(seed)

    def __new__(cls, value):
        if isinstance(value, cls):
            return value
        value = str(value)
        if not value:
            return super().__new__(cls, "")
        if not cls.is_seed(value):
            raise ValueError(
                f"Invalid word: '{value}'. "
                f"Word must contain only lowercase letters (a-z) and digits (0-9)"
            )
        return super().__new__(cls, value)

    def __repr__(self):
        return f"Word('{self}')"

    def __add__(self, other):
        """word + word/str -> Strand (joined with _)"""
        from mjooln.primitives.strand import Strand
        if isinstance(other, (Word, str)):
            return Strand(f"{self}_{other}")
        return NotImplemented

    def __radd__(self, other):
        """str/word + word -> Strand (joined with _)"""
        from mjooln.primitives.strand import Strand
        if isinstance(other, (Word, str)):
            return Strand(f"{other}_{self}")
        return NotImplemented

    def __sub__(self, other):
        """word - same -> Word("") (empty); word - other -> self (no effect)"""
        if str(other) == str(self):
            return Word.empty()
        return self

    @classmethod
    def empty(cls):
        """Return empty Word (falsy)."""
        return cls("")

    def is_empty(self) -> bool:
        """True if this Word is empty."""
        return len(self) == 0

    @classmethod
    def none(cls):
        """Deprecated: use empty() instead."""
        return cls.empty()

    def is_none(self) -> bool:
        """Deprecated: use is_empty() instead."""
        return self.is_empty()

    @classmethod
    def is_valid(cls, value: str) -> bool:
        if not value:
            return False
        return bool(cls._REGEX.match(value))

    @property
    def is_numeric(self) -> bool:
        return self.isdigit()

    @property
    def is_alpha(self) -> bool:
        return self.isalpha()

    @property
    def length(self) -> int:
        return len(self)

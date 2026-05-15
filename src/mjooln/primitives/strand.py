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
from typing import Callable

from mjooln.core import PRIMITIVES__STRAND_SEPARATOR, PRIMITIVES__WORD_SEPARATOR
from mjooln.exception import BadStrand
from mjooln.primitives.word import Word


class Strand(str):
    """Immutable sequence of Words joined by '_'.

    A Strand is one or more Words separated by underscores.
    It must not contain '__' (that is the Strands separator).

    Operators:
      strand + strand  ->  Strands  (promotes, joined with __)
      strand + word    ->  Strand   (appends word)
      strand - word    ->  Strand | None  (removes trailing word, None if result empty)
      ~strand          ->  Strand   (reverses words)
    """

    SEPARATOR = PRIMITIVES__WORD_SEPARATOR
    REGEX = rf"(?!.*{PRIMITIVES__STRAND_SEPARATOR}.*)[a-z0-9](?:[a-z_0-9]*[a-z0-9])?"
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, value: str) -> bool:
        return isinstance(value, str) and bool(cls._REGEX.fullmatch(value))

    @classmethod
    def from_seed(cls, seed: str) -> "Strand":
        return cls(seed)

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return bool(cls._REGEX.search(text))

    @classmethod
    def find_seeds(cls, text: str) -> list["Strand"]:
        return [cls(m) for m in cls._REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> "Strand":
        matches = cls._REGEX.findall(text)
        if len(matches) == 1:
            return cls(matches[0])
        if not matches:
            raise ValueError(f"No Strand found in: {text!r}")
        raise ValueError(
            f"Found {len(matches)} instances of Strand in: {text!r}; "
            f"use find_seeds() instead"
        )

    def __new__(cls, value, *more) -> "Strand":
        if more:
            value = (value, *more)
        if isinstance(value, cls):
            return value
        if isinstance(value, (list, tuple)):
            text = cls.SEPARATOR.join(str(Word(v)) for v in value)
        else:
            text = str(value)
        if not cls.is_seed(text):
            raise BadStrand(f"Invalid Strand: '{text}'")
        return str.__new__(cls, text)

    def __repr__(self) -> str:
        return f"Strand('{self}')"

    def parts(self, selector: int | slice | None = None, join: bool = False):
        elements = tuple(Word(p) for p in self.split(self.SEPARATOR))
        if selector is None:
            selected = elements
        elif isinstance(selector, slice):
            selected = elements[selector]
        else:
            selected = (elements[selector],)
        if join:
            return self.SEPARATOR.join(str(s) for s in selected)
        return selected

    @property
    def first(self) -> Word:
        return self.parts()[0]

    @property
    def last(self) -> Word:
        return self.parts()[-1]

    @property
    def count(self) -> int:
        return len(self.parts())

    def filter(self, predicate: Callable) -> "Strand | None":
        kept = tuple(p for p in self.parts() if predicate(p))
        if not kept:
            return None
        return Strand(kept)

    def map(self, func: Callable) -> "Strand | None":
        mapped = tuple(Word(func(p)) for p in self.parts())
        if not mapped:
            return None
        return Strand(mapped)

    def unique(self) -> "Strand | None":
        seen: set[str] = set()
        kept = []
        for p in self.parts():
            if str(p) not in seen:
                seen.add(str(p))
                kept.append(p)
        if not kept:
            return None
        return Strand(tuple(kept))

    def __invert__(self) -> "Strand":
        return Strand(tuple(reversed(self.parts())))

    def __add__(self, other):
        from mjooln.primitives.strands import Strands
        if isinstance(other, Strand):
            return Strands([self, other])
        if isinstance(other, (Word, str)):
            return Strand(self.parts() + (Word(other),))
        return NotImplemented

    def __radd__(self, other):
        if isinstance(other, Strand):
            return other.__add__(self)
        if isinstance(other, (Word, str)):
            return Strand((Word(other),) + self.parts())
        return NotImplemented

    def __sub__(self, other) -> "Strand | None":
        elements = list(self.parts())
        if elements and str(elements[-1]) == str(other):
            elements.pop()
            if not elements:
                return None
            return Strand(tuple(elements))
        return self

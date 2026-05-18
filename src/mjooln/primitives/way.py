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

from mjooln.core import (
    PRIMITIVES__CLASS_SEPARATOR,
    PRIMITIVES__STRAND_SEPARATOR,
)
from mjooln.exception import BadWay
from mjooln.primitives.strand import Strand


class Way(str):
    """Immutable sequence of Strands joined by '__'.

    A Strands is one or more Strands separated by double underscores.
    It must not contain '___' (that is the Atom class separator).

    Operators:
      strands + strands  ->  Strands  (concatenates)
      strands + strand   ->  Strands  (appends strand)
      strands - strand   ->  Strands | None  (removes trailing strand, None if result empty)
      ~strands           ->  Strands  (reverses strands)
    """

    SEPARATOR = PRIMITIVES__STRAND_SEPARATOR
    REGEX = (
        rf"(?!.*{PRIMITIVES__CLASS_SEPARATOR}.*)[a-z](?:[a-z_0-9]*[a-z0-9])?"
    )
    _REGEX = re.compile(REGEX)

    @classmethod
    def matches(cls, value: str) -> bool:
        return isinstance(value, str) and bool(cls._REGEX.fullmatch(value))

    def with_separator(self, separator: str) -> str:
        return separator.join(self.strands)

    def __new__(cls, value, *more) -> "Way":
        if more:
            value = (value, *more)
        if isinstance(value, cls):
            return value
        if isinstance(value, (list, tuple)):
            text = cls.SEPARATOR.join(str(Strand(v)) for v in value)
        else:
            text = str(value)
        if not cls.matches(text):
            raise BadWay(f"Invalid Strands: '{text}'")
        return str.__new__(cls, text)

    def __repr__(self) -> str:
        return f"Way('{self}')"

    @property
    def strands(self) -> tuple["Strand", ...]:
        return tuple(Strand(p) for p in self.split(self.SEPARATOR))

    def __getitem__(self, key):
        if isinstance(key, slice):
            selected = self.strands[key]
            if not selected:
                return None
            return Way(selected)
        if isinstance(key, int):
            return self.strands[key]
        return NotImplemented

    @property
    def first(self) -> Strand:
        return self.strands[0]

    @property
    def second(self) -> Strand:
        return self.strands[1] if len(self.strands) > 1 else None

    @property
    def third(self) -> Strand:
        return self.strands[2] if len(self.strands) > 2 else None

    @property
    def last(self) -> Strand:
        return self.strands[-1]

    @property
    def count(self) -> int:
        return len(self.strands)

    def filter(self, predicate: Callable) -> "Way | None":
        kept = tuple(p for p in self.strands if predicate(p))
        if not kept:
            return None
        return Way(kept)

    def map(self, func: Callable) -> "Way | None":
        mapped = tuple(Strand(func(p)) for p in self.strands)
        if not mapped:
            return None
        return Way(mapped)

    def unique(self) -> "Way | None":
        seen: set[str] = set()
        kept = []
        for p in self.strands:
            if str(p) not in seen:
                seen.add(str(p))
                kept.append(p)
        if not kept:
            return None
        return Way(tuple(kept))

    def __invert__(self) -> "Way":
        return Way(tuple(reversed(self.strands)))

    def __add__(self, other):
        if isinstance(other, Way):
            return Way(self.strands + other.strands)
        if isinstance(other, (Strand, str)):
            return Way(self.strands + (Strand(other),))
        return NotImplemented

    def __radd__(self, other):
        if isinstance(other, Way):
            return other.__add__(self)
        if isinstance(other, (Strand, str)):
            return Way((Strand(other),) + self.strands)
        return NotImplemented

    def __sub__(self, other) -> "Way | None":
        elements = list(self.strands)
        if elements and str(elements[-1]) == str(other):
            elements.pop()
            if not elements:
                return None
            return Way(tuple(elements))
        return self

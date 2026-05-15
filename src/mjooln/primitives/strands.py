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

from mjooln.core import PRIMITIVES__CLASS_SEPARATOR, PRIMITIVES__STRAND_SEPARATOR
from mjooln.exception import BadStrands
from mjooln.primitives.strand import Strand


class Strands(str):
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
    REGEX = rf"(?!.*{PRIMITIVES__CLASS_SEPARATOR}.*)[a-z](?:[a-z_0-9]*[a-z0-9])?"
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, value: str) -> bool:
        return isinstance(value, str) and bool(cls._REGEX.fullmatch(value))

    @classmethod
    def from_seed(cls, seed: str) -> "Strands":
        return cls(seed)

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return bool(cls._REGEX.search(text))

    @classmethod
    def find_seeds(cls, text: str) -> list["Strands"]:
        return [cls(m) for m in cls._REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> "Strands":
        matches = cls._REGEX.findall(text)
        if len(matches) == 1:
            return cls(matches[0])
        if not matches:
            raise ValueError(f"No Strands found in: {text!r}")
        raise ValueError(
            f"Found {len(matches)} instances of Strands in: {text!r}; "
            f"use find_seeds() instead"
        )

    def __new__(cls, value, *more) -> "Strands":
        if more:
            value = (value, *more)
        if isinstance(value, cls):
            return value
        if isinstance(value, (list, tuple)):
            text = cls.SEPARATOR.join(str(Strand(v)) for v in value)
        else:
            text = str(value)
        if not cls.is_seed(text):
            raise BadStrands(f"Invalid Strands: '{text}'")
        return str.__new__(cls, text)

    def __repr__(self) -> str:
        return f"Strands('{self}')"

    def parts(self, selector: int | slice | None = None, join: bool = False):
        elements = tuple(Strand(p) for p in self.split(self.SEPARATOR))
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
    def first(self) -> Strand:
        return self.parts()[0]

    @property
    def last(self) -> Strand:
        return self.parts()[-1]

    @property
    def count(self) -> int:
        return len(self.parts())

    def filter(self, predicate: Callable) -> "Strands | None":
        kept = tuple(p for p in self.parts() if predicate(p))
        if not kept:
            return None
        return Strands(kept)

    def map(self, func: Callable) -> "Strands | None":
        mapped = tuple(Strand(func(p)) for p in self.parts())
        if not mapped:
            return None
        return Strands(mapped)

    def unique(self) -> "Strands | None":
        seen: set[str] = set()
        kept = []
        for p in self.parts():
            if str(p) not in seen:
                seen.add(str(p))
                kept.append(p)
        if not kept:
            return None
        return Strands(tuple(kept))

    def __invert__(self) -> "Strands":
        return Strands(tuple(reversed(self.parts())))

    def __add__(self, other):
        if isinstance(other, Strands):
            return Strands(self.parts() + other.parts())
        if isinstance(other, (Strand, str)):
            return Strands(self.parts() + (Strand(other),))
        return NotImplemented

    def __radd__(self, other):
        if isinstance(other, Strands):
            return other.__add__(self)
        if isinstance(other, (Strand, str)):
            return Strands((Strand(other),) + self.parts())
        return NotImplemented

    def __sub__(self, other) -> "Strands | None":
        elements = list(self.parts())
        if elements and str(elements[-1]) == str(other):
            elements.pop()
            if not elements:
                return None
            return Strands(tuple(elements))
        return self

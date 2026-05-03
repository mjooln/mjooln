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
from typing import Callable, ClassVar, Self


class _Composite(str):
    """Base for str-backed sequences of immutable parts joined by SEPARATOR.

    Subclasses must define:
      SEPARATOR    str         joining string between parts
      PART_TYPE    type[str]   atomic element type (e.g. Word, Strand)
      REGEX        str         full-string regex pattern for the joined form
      _ERROR       type[Exception]   exception raised on invalid value

    Subclasses may set:
      PROMOTES_TO  type[_Composite] | None
        When set, ``self + other`` (where ``other`` is the same type as ``self``)
        returns ``PROMOTES_TO([self, other])``. Otherwise self+self concatenates
        into another instance of the same type.
    """

    SEPARATOR: ClassVar[str]
    PART_TYPE: ClassVar[type]
    REGEX: ClassVar[str]
    _ERROR: ClassVar[type[Exception]] = ValueError
    PROMOTES_TO: ClassVar[type | None] = None

    _REGEX: ClassVar[re.Pattern]

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        regex = cls.__dict__.get("REGEX")
        if regex is not None:
            cls._REGEX = re.compile(regex)

    @classmethod
    def is_seed(cls, value: str) -> bool:
        return isinstance(value, str) and cls._REGEX.fullmatch(value) is not None

    @classmethod
    def from_seed(cls, seed: str) -> Self:
        return cls(seed)

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return cls._REGEX.search(text) is not None

    @classmethod
    def find_seeds(cls, text: str) -> list[Self]:
        return [cls(m) for m in cls._REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> Self:
        matches = cls._REGEX.findall(text)
        if len(matches) == 1:
            return cls(matches[0])
        if not matches:
            raise ValueError(f"No {cls.__name__} found in: {text!r}")
        raise ValueError(
            f"Found {len(matches)} instances of {cls.__name__} in: {text!r}; "
            f"use find_seeds() instead"
        )

    @classmethod
    def empty(cls) -> Self:
        """Return empty instance."""
        return str.__new__(cls, "")

    def is_empty(self) -> bool:
        """True if this instance is empty."""
        return len(self) == 0

    @classmethod
    def none(cls) -> Self:
        """Deprecated: use empty() instead."""
        return cls.empty()

    def is_none(self) -> bool:
        """Deprecated: use is_empty() instead."""
        return self.is_empty()

    def __new__(cls, value="", *more) -> Self:
        if more:
            value = (value, *more)
        if isinstance(value, cls):
            return value
        if isinstance(value, (list, tuple)):
            text = cls.SEPARATOR.join(str(cls.PART_TYPE(v)) for v in value)
        else:
            text = str(value)
        if not text:
            return str.__new__(cls, "")
        if not cls.is_seed(text):
            raise cls._ERROR(f"Invalid {cls.__name__}: '{text}'")
        return str.__new__(cls, text)

    def __repr__(self) -> str:
        return f"{type(self).__name__}('{self}')"

    def parts(self, selector: int | slice | None = None, join: bool = False):
        if not self:
            elements: tuple = ()
        else:
            elements = tuple(self.PART_TYPE(p) for p in self.split(self.SEPARATOR))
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
    def first(self):
        return self.parts()[0]

    @property
    def last(self):
        return self.parts()[-1]

    @property
    def count(self) -> int:
        return len(self.parts())

    def filter(self, predicate: Callable) -> Self:
        kept = tuple(p for p in self.parts() if predicate(p))
        if not kept:
            return type(self).empty()
        return type(self)(kept)

    def map(self, func: Callable) -> Self:
        mapped = tuple(self.PART_TYPE(func(p)) for p in self.parts())
        if not mapped:
            return type(self).none()
        return type(self)(mapped)

    def unique(self) -> Self:
        seen: set[str] = set()
        kept = []
        for p in self.parts():
            if str(p) not in seen:
                seen.add(str(p))
                kept.append(p)
        if not kept:
            return type(self).none()
        return type(self)(tuple(kept))

    def __invert__(self) -> Self:
        return type(self)(tuple(reversed(self.parts())))

    def __add__(self, other):
        cls = type(self)
        if isinstance(other, cls):
            promoted = cls.PROMOTES_TO
            if promoted is not None:
                return promoted([self, other])
            return cls(self.parts() + other.parts())
        if isinstance(other, cls.PART_TYPE):
            return cls(self.parts() + (other,))
        if isinstance(other, str):
            return cls(self.parts() + (cls.PART_TYPE(other),))
        return NotImplemented

    def __radd__(self, other):
        cls = type(self)
        if isinstance(other, cls):
            return other.__add__(self)
        if isinstance(other, cls.PART_TYPE):
            return cls((other,) + self.parts())
        if isinstance(other, str):
            return cls((cls.PART_TYPE(other),) + self.parts())
        return NotImplemented

    def __sub__(self, other):
        elements = list(self.parts())
        if elements and str(elements[-1]) == str(other):
            elements.pop()
            if not elements:
                return type(self).none()
            return type(self)(tuple(elements))
        return self

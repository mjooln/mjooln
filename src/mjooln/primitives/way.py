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

from mjooln.environment import (
    KEY__WORD_SEPARATOR,
    ATOM__CLASS_SEPARATOR,
)
from mjooln.exception import InvalidKey
from mjooln.primitives.strand import Strand


class Way(str):

    REGEX = rf"(?!.*{ATOM__CLASS_SEPARATOR}.*)[a-z][a-z_0-9]*[a-z0-9]"
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def from_seed(cls, seed: str):
        return cls(seed)

    @classmethod
    def from_strands(cls, *args):
        if len(args) == 1:
            arg = args[0]
            if isinstance(arg, (tuple, list)):
                strands = tuple(Strand(s) if not isinstance(s, Strand) else s for s in arg)
                return cls(KEY__WORD_SEPARATOR.join(str(s) for s in strands))
            return cls(arg)
        strands = tuple(Strand(s) if not isinstance(s, Strand) else s for s in args)
        return cls(KEY__WORD_SEPARATOR.join(str(s) for s in strands))

    def __new__(cls, way: str | list | tuple, *args) -> Self:
        if args:
            way = [way] + list(args)
        if isinstance(way, (list, tuple)):
            strands = tuple(Strand(s) if not isinstance(s, Strand) else s for s in way)
            way_str = KEY__WORD_SEPARATOR.join(str(s) for s in strands)
        else:
            way_str = way

        if not way_str:
            return super().__new__(cls, way_str)

        if not cls.is_seed(way_str):
            raise InvalidKey(f"Invalid way: '{way_str}'")

        return super().__new__(cls, way_str)

    def __repr__(self):
        return f"Way('{self}')"

    @classmethod
    def none(cls):
        return cls("")

    def is_none(self) -> bool:
        return len(self) == 0

    def strands(self) -> tuple[Strand, ...]:
        return tuple(Strand(s) for s in self.split(KEY__WORD_SEPARATOR))

    def filter(self, predicate: Callable[[Strand], bool]) -> 'Way':
        filtered = tuple(s for s in self.strands() if predicate(s))
        if not filtered:
            raise InvalidKey("Filter resulted in empty way")
        return Way(KEY__WORD_SEPARATOR.join(filtered))

    def map(self, func: Callable[[Strand], Strand | str]) -> 'Way':
        mapped = tuple(func(s) for s in self.strands())
        return Way(KEY__WORD_SEPARATOR.join(str(s) for s in mapped))

    @property
    def first(self) -> Strand:
        return self.strands()[0]

    @property
    def last(self) -> Strand:
        return self.strands()[-1]

    @property
    def strand_count(self) -> int:
        return len(self.strands())

    def __add__(self, other):
        """way + strand/str -> Way (append to end)"""
        if isinstance(other, Way):
            return NotImplemented
        elif isinstance(other, Strand):
            return Way(self.strands() + (other,))
        elif isinstance(other, str):
            return Way(self.strands() + (Strand(other),))
        return NotImplemented

    def __radd__(self, other):
        """strand/str + way -> Way (prepend)"""
        if isinstance(other, Way):
            return NotImplemented
        elif isinstance(other, Strand):
            return Way((other,) + self.strands())
        elif isinstance(other, str):
            return Way((Strand(other),) + self.strands())
        return NotImplemented

    def __sub__(self, other):
        """Remove last strand if it matches; no effect otherwise"""
        strands_list = list(self.strands())
        if strands_list and str(strands_list[-1]) == str(other):
            strands_list.pop()
            if not strands_list:
                return Way.none()
            return Way(strands_list)
        return self

    def __invert__(self):
        """~way -> reverse strand order"""
        strands_list = list(self.strands())
        strands_list.reverse()
        return Way(strands_list)

    @classmethod
    def from_branch(cls, branch: str):
        strands = tuple(Strand(x) for x in branch.split("/"))
        return cls(KEY__WORD_SEPARATOR.join(strands))

    def parts(self, parts: int | slice | None = None, join: bool = False):
        strands = self.strands()
        if parts is None:
            selected = strands
        else:
            selected = strands[parts] if isinstance(parts, slice) else (strands[parts],)

        if join:
            return KEY__WORD_SEPARATOR.join(str(s) for s in selected)
        else:
            return [str(s) for s in (selected if isinstance(selected, tuple) else (selected,))]

    def branch(self):
        return self.with_separator("/")

    def with_separator(self, separator: str):
        return separator.join(str(s) for s in self.strands())

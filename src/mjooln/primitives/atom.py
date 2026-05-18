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

from mjooln.core import PRIMITIVES__CLASS_SEPARATOR
from mjooln.exception import AtomError

from mjooln.primitives.way import Way
from mjooln.primitives.identity import Identity
from mjooln.primitives.zulu import Zulu


class Atom:
    """Composite identifier with strands (Strands), timestamp (Zulu), and UUID (Identity).

    Supports Seed protocol (is_seed, from_seed, find_seed/find_seeds) and
    dict serialization (to_dict, from_dict).
    """

    # Atom-specific segment keys
    WAY = "way"
    STRANDS = "strands"
    IDENTITY = "identity"

    # Zulu time segment keys (aliased here for convenience)
    YEAR = Zulu.YEAR
    MONTH = Zulu.MONTH
    DAY = Zulu.DAY
    HOUR = Zulu.HOUR
    MINUTE = Zulu.MINUTE
    SECOND = Zulu.SECOND
    MICROSECOND = Zulu.MICROSECOND
    DATE = Zulu.DATE
    TIME = Zulu.TIME

    # All valid segment keys: atom-specific first, then all Zulu time segments
    SEGMENTS = (WAY, STRANDS, IDENTITY) + Zulu.SEGMENTS

    _VALID_SEGMENTS = set(SEGMENTS)

    # identity1..identity5 → the 5 UUID parts; identity[n:m] → string slice
    _IDENTITY_PART_RE = re.compile(r"^identity([1-5])$")
    _IDENTITY_SLICE_RE = re.compile(r"^identity\[(\d*):(\d*)\]$")

    REGEX = (
        r"\d{8}T\d{6}u\d{6}Z\_\_\_[a-z][a-z_0-9]*[a-z0-9]\_\_\_"
        r"[0-9A-F]{8}\_[0-9A-F]{4}\_[0-9A-F]{4}\_[0-9A-F]{4}\_[0-9A-F]{12}"
    )
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, value: str) -> bool:
        return (
            isinstance(value, str) and cls._REGEX.fullmatch(value) is not None
        )

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return cls._REGEX.search(text) is not None

    @classmethod
    def find_seeds(cls, text: str) -> list["Atom"]:
        return [cls.from_seed(m) for m in cls._REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> "Atom":
        matches = cls._REGEX.findall(text)
        if len(matches) == 1:
            return cls.from_seed(matches[0])
        if not matches:
            raise AtomError(f"No Atom found in: {text!r}")
        raise AtomError(
            f"Found {len(matches)} Atoms in: {text!r}; use find_seeds() instead"
        )

    @classmethod
    def from_seed(cls, seed: str):
        if not cls.is_seed(seed):
            raise AtomError(f"Invalid atom seed: {seed}")
        zulu, way, identity = seed.split(PRIMITIVES__CLASS_SEPARATOR)
        return cls(
            way=Way(way),
            zulu=Zulu.from_seed(zulu),
            identity=Identity(identity),
        )

    @classmethod
    def from_dict(cls, di: dict):
        return cls(
            way=Way(di["way"]),
            zulu=Zulu(di["zulu"]),
            identity=Identity(di["identity"]),
        )

    def __new__(cls, way, zulu=None, identity=None):
        if isinstance(way, cls):
            return way
        return object.__new__(cls)

    def __init__(
        self,
        way: Way | str,
        zulu: Zulu | None = None,
        identity: Identity | None = None,
    ):
        if isinstance(way, Atom):
            return
        self._way = Way(way)
        self._zulu = Zulu(zulu)
        self._identity = (
            identity if identity is not None else Identity.generate()
        )

    def __eq__(self, other):
        if isinstance(other, self.__class__):
            return self.__dict__ == other.__dict__
        return False

    def __ne__(self, other):
        return not self.__eq__(other)

    def __str__(self):
        return PRIMITIVES__CLASS_SEPARATOR.join(
            [str(self._zulu), str(self._way), str(self._identity)]
        )

    def __repr__(self):
        return (
            f"Atom('{self.way}', "
            f"zulu={self.zulu.__repr__()}, "
            f"identity={self.identity.__repr__()})"
        )

    def __hash__(self):
        return hash((self.zulu, self.way, self.identity))

    def __lt__(self, other):
        if not isinstance(other, Atom):
            return NotImplemented
        return (self.zulu, self.way, self.identity) < (
            other.zulu,
            other.way,
            other.identity,
        )

    def __gt__(self, other):
        if not isinstance(other, Atom):
            return NotImplemented
        return (self.zulu, self.way, self.identity) > (
            other.zulu,
            other.way,
            other.identity,
        )

    @property
    def way(self):
        return self._way

    @property
    def zulu(self):
        return self._zulu

    @property
    def identity(self):
        return self._identity

    def to_dict(self):
        return {
            "zulu": self.zulu.iso(),
            "way": str(self.way),
            "identity": str(self.identity),
        }

    _STRAND_KEY_RE = re.compile(r"^strand(\d+)$")

    def _is_valid_key(self, k: str) -> bool:
        return (
            k in self._VALID_SEGMENTS
            or self._STRAND_KEY_RE.match(k)
            or self._IDENTITY_PART_RE.match(k)
            or self._IDENTITY_SLICE_RE.match(k)
        )

    def segments(self, keys: list | tuple | None = None) -> list[str]:
        """Return formatted segments for the given keys.

        Keys can be any of Atom.SEGMENTS, plus positional/slice identity keys:
        - ``"way"`` → the full way string (e.g. ``"hello__world"``)
        - ``"strands"`` → all strand strings expanded inline
        - ``"strand1"``, ``"strand2"``, ... → the 1-based nth strand string
        - ``"identity"`` → the full identity string
        - ``"identity1"``…``"identity5"`` → the 5 UUID parts (8_4_4_4_12)
        - ``"identity[n:m]"`` → Python slice on the identity string
          (e.g. ``"identity[:2]"`` for a 2-char hex sharding prefix)
        - All Zulu time keys (year, month, day, hour, minute, second,
          microsecond, date, time) → formatted string values

        If keys is None, returns [year, month, day, hour, minute, second].
        Raises AtomError on unknown keys or out-of-range indices.
        """
        if keys is None:
            keys = ["year", "month", "day", "hour", "minute", "second"]
        invalid = [k for k in keys if not self._is_valid_key(k)]
        if invalid:
            raise AtomError(
                f"Invalid segment key(s): {invalid}. "
                f"Valid: {sorted(self._VALID_SEGMENTS)} or "
                f"strand<N>, identity<1-5>, identity[n:m]"
            )
        zulu_keys = [k for k in Zulu.SEGMENTS if k in set(keys)]
        zulu_values = (
            dict(zip(zulu_keys, self.zulu.segments(zulu_keys)))
            if zulu_keys
            else {}
        )
        strands = self.way.strands
        identity_str = str(self.identity)
        identity_parts = identity_str.split(
            "_"
        )  # 5 parts: 8,4,4,4,12 hex chars
        result = []
        for k in keys:
            if k == self.WAY:
                result.append(str(self.way))
            elif k == self.IDENTITY:
                result.append(identity_str)
            elif k == self.STRANDS:
                result.extend(str(s) for s in strands)
            elif m := self._STRAND_KEY_RE.match(k):
                idx = int(m.group(1)) - 1
                if idx < 0 or idx >= len(strands):
                    raise AtomError(
                        f"Strand index {idx + 1} out of range: "
                        f"way '{self.way}' has {len(strands)} strand(s)"
                    )
                result.append(str(strands[idx]))
            elif m := self._IDENTITY_PART_RE.match(k):
                idx = int(m.group(1)) - 1  # 1-based → 0-based
                result.append(identity_parts[idx])
            elif m := self._IDENTITY_SLICE_RE.match(k):
                start = int(m.group(1)) if m.group(1) else None
                stop = int(m.group(2)) if m.group(2) else None
                result.append(identity_str[start:stop])
            else:
                result.append(zulu_values[k])
        return result

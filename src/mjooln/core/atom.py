# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Atom: a strict, immutable, sortable identifier combining a UTC instant,
a way and a UUIDv4 space. The format is specified in ``spec/atom.md``."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Final
import logging
import re
import uuid

from mjooln.core.exception import AtomError

_logger = logging.getLogger(__name__)

_TIME_PATTERN: Final = r"[0-9]{8}T[0-9]{6}u[0-9]{6}Z"
_WAY_PATTERN: Final = r"[a-z](?:[a-z0-9]|_[a-z0-9]|__[a-z0-9])*"
_SPACE_PATTERN: Final = (
    r"[0-9A-F]{8}_[0-9A-F]{4}_4[0-9A-F]{3}_[89AB][0-9A-F]{3}_[0-9A-F]{12}"
)
_ATOM_PATTERN: Final = (
    rf"(?P<time>{_TIME_PATTERN})___(?P<way>{_WAY_PATTERN})___"
    rf"(?P<space>{_SPACE_PATTERN})"
)
# Characters that may not touch an atom found in text (ASCII only).
_TOKEN_CHARS: Final = "A-Za-z0-9_"

_WAY_RE: Final = re.compile(_WAY_PATTERN)
_SPACE_RE: Final = re.compile(_SPACE_PATTERN)
_ATOM_RE: Final = re.compile(_ATOM_PATTERN)
_SEARCH_RE: Final = re.compile(
    rf"(?<![{_TOKEN_CHARS}]){_ATOM_PATTERN}(?![{_TOKEN_CHARS}])"
)


class Atom:
    """Strict, immutable identifier: ``<time>___<way>___<space>``.

    Example: ``20261221T143052u123456Z___weather__air_temperature___``
    ``39A238F6_83FE_40DB_BDA5_FABDE915016A``.

    * **time** -- a UTC instant, always written with the same width:
      ``YYYYMMDDTHHMMSSuffffffZ`` (microseconds, literal ``u`` and ``Z``).
    * **way** -- lowercase ASCII words of letters and digits, starting with
      a letter. ``_`` joins words, ``__`` joins strands; ``___`` is
      reserved as the separator between the three components.
    * **space** -- a UUIDv4 in uppercase hex, the five groups joined by
      ``_``.

    Two ways to get an atom:

    * ``Atom(way, time=..., space=...)`` creates one. A missing *time* is
      now, a missing *space* is a new random UUIDv4. Giving all three
      rebuilds an existing atom. *time* must be a timezone-aware
      ``datetime`` (converted to UTC); *space* is a canonical space string
      or a ``uuid.UUID`` of version 4.
    * ``Atom.parse(text)`` reads a complete atom string and raises
      ``AtomError`` otherwise. It never fills in a missing part.

    Identity is the canonical string: atoms are equal, hash and sort by
    it. Because the time has a fixed width and comes first, string order
    is time order for different instants; atoms with the same instant
    sort by way, then space.
    """

    __slots__ = ("_way", "_time", "_space", "_str")

    # Part of the persistence format, not configuration.
    WORD_SEPARATOR: Final = "_"
    STRAND_SEPARATOR: Final = "__"
    WAY_SEPARATOR: Final = "___"

    _way: str
    _time: datetime
    _space: str
    _str: str

    def __init__(
        self,
        way: str,
        *,
        time: datetime | None = None,
        space: str | uuid.UUID | None = None,
    ) -> None:
        if not isinstance(way, str):
            raise TypeError(f"way must be a str, not {type(way).__name__}")
        if not _WAY_RE.fullmatch(way):
            raise AtomError(f"Invalid way: {way!r}")

        if time is None:
            time = datetime.now(timezone.utc)
        elif not isinstance(time, datetime):
            raise TypeError(
                f"time must be a datetime, not {type(time).__name__}"
            )
        elif time.tzinfo is None or time.utcoffset() is None:
            raise AtomError("time must be timezone-aware")
        else:
            time = time.astimezone(timezone.utc)

        if space is None:
            space = _space_from_uuid(uuid.uuid4())
        elif isinstance(space, uuid.UUID):
            if space.version != 4 or space.variant != uuid.RFC_4122:
                raise AtomError(f"space must be a UUIDv4: {space}")
            space = _space_from_uuid(space)
        elif isinstance(space, str):
            if not _SPACE_RE.fullmatch(space):
                raise AtomError(
                    f"Invalid space: {space!r}. Expected an uppercase UUIDv4 "
                    f"with '_' between groups, or a uuid.UUID."
                )
        else:
            raise TypeError(
                f"space must be a str or uuid.UUID, not {type(space).__name__}"
            )

        object.__setattr__(self, "_way", way)
        object.__setattr__(self, "_time", time)
        object.__setattr__(self, "_space", space)
        object.__setattr__(
            self, "_str", f"{_str_from_time(time)}___{way}___{space}"
        )

    @classmethod
    def parse(cls, text: str) -> Atom:
        """Return the atom *text* is, exactly. Raises ``AtomError`` if
        *text* is not a complete canonical atom string (including an
        impossible date), ``TypeError`` if it is not a str."""
        if not isinstance(text, str):
            raise TypeError(f"text must be a str, not {type(text).__name__}")
        m = _ATOM_RE.fullmatch(text)
        if m is None:
            raise AtomError(f"Not an atom: {text!r}")
        return cls(m["way"], time=_time_from_str(m["time"]), space=m["space"])

    # ------------------------------------------------------------------
    # Scanning text

    @classmethod
    def matches(cls, text: str) -> bool:
        """True if *text* is exactly one valid atom string. Never raises
        or logs."""
        try:
            cls.parse(text)
        except (AtomError, TypeError):
            return False
        return True

    @classmethod
    def find(cls, text: str) -> list[Atom]:
        """All atoms in *text*, in order. An atom counts only where the
        characters right before and after it are not ASCII letters,
        digits or ``_``. A candidate with an impossible date is skipped
        and logged as a warning."""
        found = []
        for m in _SEARCH_RE.finditer(text):
            try:
                time = _time_from_str(m["time"])
            except AtomError:
                _logger.warning(
                    "Skipped atom-like text with an invalid time: %s",
                    m.group(),
                )
                continue
            found.append(cls(m["way"], time=time, space=m["space"]))
        return found

    @classmethod
    def find_one(cls, text: str) -> Atom:
        """The single atom in *text* (see ``find``). Raises ``AtomError``
        if there are none or several."""
        found = cls.find(text)
        if len(found) == 1:
            return found[0]
        if not found:
            raise AtomError(f"No atom found in: {text!r}")
        raise AtomError(
            f"Found {len(found)} atoms in: {text!r}; use find() instead"
        )

    def replace(
        self,
        *,
        way: str | None = None,
        time: datetime | None = None,
        space: str | uuid.UUID | None = None,
    ) -> Atom:
        """A new atom with the given parts replaced and the others kept,
        checked like any new atom. For example a reply that keeps the
        space: ``atom.replace(way="b__a", time=datetime.now(timezone.utc))``.
        ``None`` keeps a part; to get the current time, pass it."""
        return type(self)(
            self._way if way is None else way,
            time=self._time if time is None else time,
            space=self._space if space is None else space,
        )

    @classmethod
    def is_way(cls, value: str) -> bool:
        """True if *value* is a valid way."""
        return isinstance(value, str) and _WAY_RE.fullmatch(value) is not None

    # ------------------------------------------------------------------
    # Properties

    @property
    def way(self) -> str:
        """The way."""
        return self._way

    @property
    def time(self) -> datetime:
        """The instant as a timezone-aware UTC datetime."""
        return self._time

    @property
    def timestr(self) -> str:
        """The instant as written in the atom: ``YYYYMMDDTHHMMSSuffffffZ``."""
        return self._str[:23]

    @property
    def space(self) -> str:
        """The space: a UUIDv4 in uppercase, ``_`` between groups."""
        return self._space

    @property
    def strands(self) -> list[str]:
        """The way split into strands."""
        return self._way.split(self.STRAND_SEPARATOR)

    @property
    def words(self) -> list[list[str]]:
        """The way split into strands, each split into words."""
        return [strand.split(self.WORD_SEPARATOR) for strand in self.strands]

    # ------------------------------------------------------------------
    # Immutability and dunders

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __reduce__(self) -> tuple[object, tuple[str]]:
        return (type(self).parse, (self._str,))

    def __str__(self) -> str:
        return self._str

    def __repr__(self) -> str:
        return f"{type(self).__name__}.parse({self._str!r})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._str == other._str
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._str)

    def __lt__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._str < other._str
        return NotImplemented

    def __le__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._str <= other._str
        return NotImplemented

    def __gt__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._str > other._str
        return NotImplemented

    def __ge__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._str >= other._str
        return NotImplemented


def _space_from_uuid(value: uuid.UUID) -> str:
    return str(value).upper().replace("-", "_")


def _str_from_time(time: datetime) -> str:
    # Built by hand: strftime("%Y") does not zero-pad years below 1000
    # on every platform.
    return (
        f"{time.year:04d}{time.month:02d}{time.day:02d}T"
        f"{time.hour:02d}{time.minute:02d}{time.second:02d}"
        f"u{time.microsecond:06d}Z"
    )


def _time_from_str(text: str) -> datetime:
    """Parse a time already matched by ``_TIME_PATTERN``; raises AtomError
    for an impossible date or time."""
    try:
        return datetime(
            int(text[0:4]),
            int(text[4:6]),
            int(text[6:8]),
            int(text[9:11]),
            int(text[11:13]),
            int(text[13:15]),
            int(text[16:22]),
            tzinfo=timezone.utc,
        )
    except ValueError as e:
        raise AtomError(f"Invalid time: {text!r} ({e})") from None

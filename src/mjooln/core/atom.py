# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Atom: a slim, immutable, sortable identifier combining a way, a time
instant and a space. See the Atom class docstring for details."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Final, cast
import re
import uuid


class Atom:
    """Slim, immutable identifier built from a time instant, a way and a space.

    An atom serializes to ``<time>___<way>___<space>``, for example
    ``20200512T000000u000000Z___sensor__temperature___AB12_CD34``.

    This is the lightweight base type, intended to be fast and small. Richer
    atoms inherit from it and add behaviour on top.

    The constructor accepts any combination of the following positional
    arguments, identified by type or by regular expression -- order does not
    matter:

    * **way** -- a string matching ``WAY_REGEX`` (lowercase, allows
      double underscores as separators, forbids triple+).
    * **space** -- a string matching ``SPACE_REGEX`` (uppercase/digits, allows
      single underscores, forbids double+).
    * **time** -- the instant, provided as one of:

      * a serialized time string matching ``TIME_REGEX`` (date only,
        date and time, or with microseconds),
      * a timezone-aware ``datetime.datetime``,
      * an epoch (``int`` or ``float`` seconds since 1970).

      A time passed as a separate argument is *set* by the caller. See
      "Auto and set time" below.

    * a fully serialized atom string matching ``REGEX``, which supplies
      way, time and space at once.

    Only ``way`` is required. A missing ``time`` defaults to the current time,
    with microsecond precision; a missing ``space`` defaults to a random
    UUID4 (uppercased, underscores in place of hyphens), so that a
    way-only atom is guaranteed to be unique. A caller-supplied ``space``
    (e.g. ``Atom("sensor", "OSLO")``) is allowed and can be much shorter,
    but it is then the caller's responsibility to keep it unique -- either
    truly unique, or unique enough for its purpose (e.g. "latest for this
    way"). Supplying the same element twice (for example two ways, or both
    a datetime and a time string) raises ``ValueError``.

    Example::

        Atom("sensor")                        # generated time + space
        Atom("sensor", "AB12")                # generated time
        Atom("sensor", datetime.now(tz=utc))  # generated space
        Atom("sensor", 1589241600.0, "AB12")  # epoch time
        Atom("20200512TZ___sensor___AB12")    # serialized (clean date)

    The time portion is serialized in its shortest lossless form: a clean
    date as ``20200512TZ``, a whole second as ``20200512T120906Z``, and
    otherwise with microseconds as ``20200512T120906u123456Z``. Because the
    serialized form is variable width, ordering and equality compare the
    underlying ``(time, way, space, auto)`` tuple rather than the string.

    Auto and set time: a time generated when no time argument is given is
    *auto*, and ends in plain ``Z``. Any time passed as a separate argument
    (datetime, epoch or time string, even if it equals now) is *set*, and
    ends in ``ZS``, for example ``20200512T120906ZS``. ``Z`` still means
    UTC in both. ``auto`` is part of the identity, so
    ``Atom("20200512TZ___sensor___AB12")`` (auto) is not equal to
    ``Atom("sensor", "20200512TZ", "AB12")`` (set). A full serialized atom
    string keeps the marker it carries. A subclass that overrides
    ``TIME_REGEX`` must keep the optional marker, or its set atoms will not
    match its own regex.

    Subclassing: override ``WAY_REGEX``, ``TIME_REGEX``, ``SPACE_REGEX`` at
    class level; all compiled regular expressions (``_WAY_RE``, ``_TIME_RE``,
    ``_SPACE_RE``, ``_ATOM_RE``, ``_SEARCH_RE``, ``REGEX``) are recompiled
    automatically via ``__init_subclass__``. Four overridable hooks let
    subclasses customize construction: ``_default_space`` generates the
    space when none is supplied, ``_coerce_way``, ``_coerce_time`` and
    ``_coerce_space`` post-process the way/time/space values after parsing.
    The scanner classmethods (``matches``, ``found_in``, ``find``,
    ``find_one``) automatically use the class's compiled regex, so they
    specialize correctly when called on a subclass.
    """

    __slots__ = ("_way", "_time", "_space", "_auto", "_str")

    _way: str
    _time: datetime
    _space: str
    _auto: bool
    _str: str

    #: Canonical serialization format for the time instant.
    TIME_FORMAT = "%Y%m%dT%H%M%Su%fZ"
    #: Accepted input formats for a time string, in parse-preference order.
    TIME_FORMATS = ("%Y%m%dT%H%M%Su%fZ", "%Y%m%dT%H%M%SZ", "%Y%m%dTZ")

    #: Separators of the naming grammar. Part of the persistence format
    #: (baked into filenames and serialized atoms), not user configuration
    #: or a subclass extension point -- unlike WAY_REGEX/TIME_REGEX/
    #: SPACE_REGEX below, these must not vary.
    WORD_SEPARATOR: Final = "_"
    STRAND_SEPARATOR: Final = "__"
    WAY_SEPARATOR: Final = "___"
    #: Follows the final ``Z`` of a time that was set by the caller. Plain
    #: ``Z`` always means auto. Persistence format, like the separators.
    SET_MARKER: Final = "S"

    #: Lowercase letters, digits, and single/double underscores.
    #: Triple or more consecutive underscores are forbidden (reserved as
    #: WAY_SEPARATOR).  No leading or trailing underscore.
    WAY_REGEX = r"[a-z](?:[a-z0-9]|_[a-z0-9]|__[a-z0-9])*"
    #: Date only, date and time, or date and time with microseconds,
    #: and an optional marker after the final ``Z``.
    TIME_REGEX = rf"\d{{8}}T(?:\d{{6}}(?:u\d{{6}})?)?Z(?:{SET_MARKER})?"
    #: Uppercase letters and digits with single underscores; no double+.
    #: No leading or trailing underscore.
    SPACE_REGEX = r"[A-Z0-9](?:[A-Z0-9]|_[A-Z0-9])*"
    #: Full serialized atom (unanchored; use _ATOM_RE for full-match).
    REGEX = (
        rf"{TIME_REGEX}{WAY_SEPARATOR}{WAY_REGEX}{WAY_SEPARATOR}{SPACE_REGEX}"
    )

    #: Exception type raised by scanner methods on this class.
    #: Override in subclasses to raise a domain-specific error.
    _ERROR: type[Exception] = ValueError

    _WAY_RE = re.compile(rf"^{WAY_REGEX}$")
    _TIME_RE = re.compile(rf"^{TIME_REGEX}$")
    _SPACE_RE = re.compile(rf"^{SPACE_REGEX}$")
    # Anchored — used for exact match in __init__ and matches().
    _ATOM_RE = re.compile(
        rf"^(?P<time>{TIME_REGEX}){WAY_SEPARATOR}"
        rf"(?P<way>{WAY_REGEX}){WAY_SEPARATOR}"
        rf"(?P<space>{SPACE_REGEX})$"
    )
    # Unanchored — used for search / finditer in scanner classmethods.
    _SEARCH_RE = re.compile(
        rf"(?P<time>{TIME_REGEX}){WAY_SEPARATOR}"
        rf"(?P<way>{WAY_REGEX}){WAY_SEPARATOR}"
        rf"(?P<space>{SPACE_REGEX})"
    )

    # ------------------------------------------------------------------
    # Subclass support

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Recompile all regex constants whenever a subclass overrides them."""
        super().__init_subclass__(**kwargs)
        cs = cls.WAY_SEPARATOR
        cls._WAY_RE = re.compile(rf"^{cls.WAY_REGEX}$")
        cls._TIME_RE = re.compile(rf"^{cls.TIME_REGEX}$")
        cls._SPACE_RE = re.compile(rf"^{cls.SPACE_REGEX}$")
        cls.REGEX = rf"{cls.TIME_REGEX}{cs}{cls.WAY_REGEX}{cs}{cls.SPACE_REGEX}"
        cls._ATOM_RE = re.compile(
            rf"^(?P<time>{cls.TIME_REGEX}){cs}"
            rf"(?P<way>{cls.WAY_REGEX}){cs}"
            rf"(?P<space>{cls.SPACE_REGEX})$"
        )
        cls._SEARCH_RE = re.compile(
            rf"(?P<time>{cls.TIME_REGEX}){cs}"
            rf"(?P<way>{cls.WAY_REGEX}){cs}"
            rf"(?P<space>{cls.SPACE_REGEX})"
        )

    # ------------------------------------------------------------------
    # Construction

    def __new__(cls, *args: object) -> "Atom":
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]  # type: ignore[return-value]
        return super().__new__(cls)

    def __init__(self, *args: object) -> None:
        # Glass pattern: __new__ returned an existing instance.
        if len(args) == 1 and args[0] is self:
            return

        way: str | None = None
        time: datetime | None = None
        space: str | None = None
        auto = True

        for arg in args:
            match arg:
                case bool():
                    raise TypeError(f"unsupported atom argument: {arg!r}")
                case datetime():
                    time = cast(
                        datetime,
                        self._assign(
                            "time",
                            time,
                            self._coerce_time(self._time_from_datetime(arg)),
                        ),
                    )
                    auto = False
                case int() | float():
                    time = cast(
                        datetime,
                        self._assign(
                            "time",
                            time,
                            self._coerce_time(self._time_from_epoch(arg)),
                        ),
                    )
                    auto = False
                case str() if m := self._ATOM_RE.fullmatch(arg):
                    way = cast(
                        str,
                        self._assign("way", way, self._coerce_way(m["way"])),
                    )
                    core, auto = self._split_marker(m["time"])
                    time = cast(
                        datetime,
                        self._assign(
                            "time",
                            time,
                            self._coerce_time(self._time_from_str(core)),
                        ),
                    )
                    space = cast(
                        str,
                        self._assign(
                            "space", space, self._coerce_space(m["space"])
                        ),
                    )
                case str() if self._TIME_RE.fullmatch(arg):
                    core, _ = self._split_marker(arg)
                    time = cast(
                        datetime,
                        self._assign(
                            "time",
                            time,
                            self._coerce_time(self._time_from_str(core)),
                        ),
                    )
                    auto = False
                case str() if self._WAY_RE.fullmatch(arg):
                    way = cast(
                        str, self._assign("way", way, self._coerce_way(arg))
                    )
                case str() if self._SPACE_RE.fullmatch(arg):
                    space = cast(
                        str,
                        self._assign("space", space, self._coerce_space(arg)),
                    )
                case str():
                    raise ValueError(f"unrecognized atom argument: {arg!r}")
                case _:
                    raise TypeError(f"unsupported atom argument: {arg!r}")

        if way is None:
            raise ValueError("atom requires a way")
        if time is None:
            time = datetime.now(timezone.utc)
        if space is None:
            space = self._default_space()

        object.__setattr__(self, "_way", way)
        object.__setattr__(self, "_time", time)
        object.__setattr__(self, "_space", space)
        object.__setattr__(self, "_auto", auto)
        object.__setattr__(
            self,
            "_str",
            self.WAY_SEPARATOR.join(
                [self._str_from_time(time, auto), str(way), str(space)]
            ),
        )

    # ------------------------------------------------------------------
    # Immutability

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    # ------------------------------------------------------------------
    # Overridable hooks

    @classmethod
    def _default_space(cls) -> str:
        """Generate the default space for new atoms. Override in subclasses."""
        return cls._generate_id()

    @classmethod
    def _coerce_way(cls, way: str) -> str:
        """Post-process a way string after regex match. Override to wrap in
        a richer type (e.g. ``Way``) or apply additional validation."""
        return way

    @classmethod
    def _coerce_time(cls, time: datetime) -> datetime:
        """Post-process a parsed time value. Override to apply additional
        validation. Must still return a timezone-aware ``datetime``, since
        serialization and ordering rely on it. Not called for the default
        (current time) used when no time argument is supplied."""
        return time

    @classmethod
    def _coerce_space(cls, space_str: str) -> str:
        """Post-process a space string after regex match. Override to wrap in
        a richer type (e.g. ``Space``) or apply additional validation."""
        return space_str

    # ------------------------------------------------------------------
    # Parsing helpers

    @staticmethod
    def _assign(name: str, current: object, value: object) -> object:
        """Return *value*, raising ValueError if *current* is already set."""
        if current is not None:
            raise ValueError(f"{name} specified more than once")
        return value  # type: ignore[return-value]

    @classmethod
    def _time_from_str(cls, timestr: str) -> datetime:
        """Parse a serialized time string using the first matching format."""
        for fmt in cls.TIME_FORMATS:
            try:
                parsed = datetime.strptime(timestr, fmt)
            except ValueError:
                continue
            return parsed.replace(tzinfo=timezone.utc)
        raise cls._ERROR(f"invalid time string: {timestr!r}")

    @staticmethod
    def _time_from_datetime(value: datetime) -> datetime:
        """Convert a timezone-aware datetime to UTC."""
        if value.tzinfo is None:
            raise ValueError("datetime must be timezone-aware")
        return value.astimezone(timezone.utc)

    @staticmethod
    def _time_from_epoch(value: int | float) -> datetime:
        """Convert epoch seconds to a UTC datetime."""
        return datetime.fromtimestamp(value, tz=timezone.utc)

    @classmethod
    def _split_marker(cls, timestr: str) -> tuple[str, bool]:
        """Split a serialized time into the time without marker and the
        ``auto`` flag."""
        if timestr.endswith(cls.SET_MARKER):
            return timestr[: -len(cls.SET_MARKER)], False
        return timestr, True

    @classmethod
    def _str_from_time(cls, time: datetime, auto: bool) -> str:
        """Serialize *time* in its shortest lossless form, followed by the
        set marker unless *auto*."""
        if time.microsecond:
            text = time.strftime("%Y%m%dT%H%M%Su%fZ")
        elif time.hour or time.minute or time.second:
            text = time.strftime("%Y%m%dT%H%M%SZ")
        else:
            text = time.strftime("%Y%m%dTZ")
        return text if auto else text + cls.SET_MARKER

    @staticmethod
    def _generate_id() -> str:
        return str(uuid.uuid4()).upper().replace("-", "_")

    # ------------------------------------------------------------------
    # Scanner classmethods

    @classmethod
    def is_way(cls, value: str) -> bool:
        """Return True if *value* is a valid way for this class."""
        return (
            isinstance(value, str) and cls._WAY_RE.fullmatch(value) is not None
        )

    @classmethod
    def matches(cls, value: str) -> bool:
        """Return True if *value* is exactly a serialized atom of this
        class: it has the atom form and parses (so ``20269920T...``, with
        month 99, does not match)."""
        if not (isinstance(value, str) and cls._ATOM_RE.fullmatch(value)):
            return False
        try:
            cls(value)
        except (ValueError, TypeError, cls._ERROR):
            return False
        return True

    @classmethod
    def found_in(cls, text: str) -> bool:
        """Return True if *text* contains at least one serialized atom."""
        return cls._SEARCH_RE.search(text) is not None

    @classmethod
    def find(cls, text: str) -> list["Atom"]:
        """Return all atoms of this class found in *text*."""
        return [cls(m.group()) for m in cls._SEARCH_RE.finditer(text)]

    @classmethod
    def find_one(cls, text: str) -> "Atom":
        """Return the single atom found in *text*, or raise ``_ERROR``
        (``ValueError`` by default) if there are zero or more than one."""
        found = list(cls._SEARCH_RE.finditer(text))
        if len(found) == 1:
            return cls(found[0].group())
        if not found:
            raise cls._ERROR(f"No {cls.__name__} found in: {text!r}")
        raise cls._ERROR(
            f"Found {len(found)} {cls.__name__}s in: {text!r}; use find() instead"
        )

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
    def auto(self) -> bool:
        """True if the time was generated, False if it was set by the
        caller."""
        return self._auto

    @property
    def timestr(self) -> str:
        """The instant serialized in its shortest lossless form, with the
        set marker if the time was set."""
        return self._str_from_time(self._time, self._auto)

    @property
    def space(self) -> str:
        """The space."""
        return self._space

    @property
    def strands(self) -> list[str]:
        """The way split into strands (components separated by strand separator)."""
        return self._way.split(self.STRAND_SEPARATOR)

    @property
    def words(self) -> list[list[str]]:
        """The way split into words: each strand is further split by word separator."""
        return [strand.split(self.WORD_SEPARATOR) for strand in self.strands]

    # ------------------------------------------------------------------
    # Dunders

    def __str__(self) -> str:
        return self._str

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._str!r})"

    def _cmp(self) -> tuple[datetime, str, str, bool]:
        return (self._time, self._way, self._space, self._auto)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._cmp() == other._cmp()
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._cmp())

    def __lt__(self, other: object) -> bool:
        if isinstance(other, Atom):
            return self._cmp() < other._cmp()
        return NotImplemented

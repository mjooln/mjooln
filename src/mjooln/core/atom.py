from __future__ import annotations

from datetime import datetime, timezone
import re
import uuid


class Atom:
    """Slim, immutable identifier built from a UTC instant, a key and an id.

    An atom serializes to ``<utc>___<key>___<id>``, for example
    ``20200512T000000u000000Z___sensor__temperature___AB12_CD34``.

    This is the lightweight base type, intended to be fast and small. Richer
    atoms inherit from it and add behaviour on top.

    The constructor accepts any combination of the following positional
    arguments, identified by type or by regular expression -- order does not
    matter:

    * **key** -- a string matching :data:`KEY_REGEX` (lowercase).
    * **id** -- a string matching :data:`ID_REGEX` (uppercase/digits).
    * **utc** -- the instant, provided as one of:

      * a serialized utc string matching :data:`UTC_REGEX` (date only,
        date and time, or with microseconds),
      * a timezone-aware :class:`datetime.datetime`,
      * an epoch (``int`` or ``float`` seconds since 1970).

    * a fully serialized atom string matching :data:`REGEX`, which supplies
      key, utc and id at once.

    Only ``key`` is required. A missing ``utc`` defaults to the current time;
    a missing ``id`` is generated. Supplying the same element twice (for
    example two keys, or both a datetime and a utc string) raises
    :class:`ValueError`.

    Examples::

        Atom("sensor")                        # generated utc + id
        Atom("sensor", "AB12")                # generated utc
        Atom("sensor", datetime.now(tz=utc))  # generated id
        Atom("sensor", 1589241600.0, "AB12")  # epoch utc
        Atom("20200512TZ___sensor___AB12")    # serialized (clean date)

    The utc portion is serialized in its shortest lossless form: a clean
    date as ``20200512TZ``, a whole second as ``20200512T120906Z``, and
    otherwise with microseconds as ``20200512T120906u123456Z``. Because the
    serialized form is variable width, ordering and equality compare the
    underlying ``(utc, key, id)`` tuple rather than the string.
    """

    __slots__ = ("_key", "_utc", "_id", "_str")

    CLASS_SEPARATOR = "___"

    #: Canonical serialization format for the utc instant.
    UTC_FORMAT = "%Y%m%dT%H%M%Su%fZ"
    #: Accepted input formats for a utc string, in parse-preference order.
    UTC_FORMATS = ("%Y%m%dT%H%M%Su%fZ", "%Y%m%dT%H%M%SZ", "%Y%m%dTZ")

    KEY_REGEX = r"[a-z][a-z_0-9]*[a-z0-9]"
    #: Date only, date and time, or date and time with microseconds.
    UTC_REGEX = r"\d{8}T(?:\d{6}(?:u\d{6})?)?Z"
    ID_REGEX = r"(?!.*__)[A-Z0-9](?:[A-Z0-9_]*[A-Z0-9])?"
    #: Full serialized atom.
    REGEX = (
        rf"{UTC_REGEX}{CLASS_SEPARATOR}{KEY_REGEX}{CLASS_SEPARATOR}{ID_REGEX}"
    )

    _KEY_RE = re.compile(rf"^{KEY_REGEX}$")
    _UTC_RE = re.compile(rf"^{UTC_REGEX}$")
    _ID_RE = re.compile(rf"^{ID_REGEX}$")
    _ATOM_RE = re.compile(
        rf"^(?P<utc>{UTC_REGEX}){CLASS_SEPARATOR}"
        rf"(?P<key>{KEY_REGEX}){CLASS_SEPARATOR}"
        rf"(?P<id>{ID_REGEX})$"
    )

    def __new__(cls, *args: object) -> "Atom":
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]  # type: ignore[return-value]
        return super().__new__(cls)

    def __init__(self, *args: object) -> None:
        # Glass pattern: __new__ returned an existing instance.
        if len(args) == 1 and args[0] is self:
            return

        key: str | None = None
        utc: datetime | None = None
        identity: str | None = None

        for arg in args:
            match arg:
                case bool():
                    raise TypeError(f"unsupported atom argument: {arg!r}")
                case datetime():
                    utc = self._assign(
                        "utc", utc, self._utc_from_datetime(arg)
                    )
                case int() | float():
                    utc = self._assign("utc", utc, self._utc_from_epoch(arg))
                case str() if (m := self._ATOM_RE.fullmatch(arg)):
                    key = self._assign("key", key, m["key"])
                    utc = self._assign(
                        "utc", utc, self._utc_from_str(m["utc"])
                    )
                    identity = self._assign("id", identity, m["id"])
                case str() if self._UTC_RE.fullmatch(arg):
                    utc = self._assign("utc", utc, self._utc_from_str(arg))
                case str() if self._KEY_RE.fullmatch(arg):
                    key = self._assign("key", key, arg)
                case str() if self._ID_RE.fullmatch(arg):
                    identity = self._assign("id", identity, arg)
                case str():
                    raise ValueError(f"unrecognized atom argument: {arg!r}")
                case _:
                    raise TypeError(f"unsupported atom argument: {arg!r}")

        if key is None:
            raise ValueError("atom requires a key")
        if utc is None:
            utc = datetime.now(timezone.utc)
        if identity is None:
            identity = self._generate_id()

        object.__setattr__(self, "_key", key)
        object.__setattr__(self, "_utc", utc)
        object.__setattr__(self, "_id", identity)
        object.__setattr__(
            self,
            "_str",
            self.CLASS_SEPARATOR.join([self._str_from_utc(utc), key, identity]),
        )

    # ------------------------------------------------------------------
    # Immutability

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    # ------------------------------------------------------------------
    # Parsing helpers

    @staticmethod
    def _assign(name: str, current: object, value: object) -> object:
        """Return *value*, raising if *current* is already set."""
        if current is not None:
            raise ValueError(f"{name} specified more than once")
        return value

    @classmethod
    def _utc_from_str(cls, utcstr: str) -> datetime:
        for fmt in cls.UTC_FORMATS:
            try:
                parsed = datetime.strptime(utcstr, fmt)
            except ValueError:
                continue
            return parsed.replace(tzinfo=timezone.utc)
        raise ValueError(f"invalid utc string: {utcstr!r}")

    @staticmethod
    def _utc_from_datetime(value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("datetime must be timezone-aware")
        return value.astimezone(timezone.utc)

    @staticmethod
    def _utc_from_epoch(value: int | float) -> datetime:
        return datetime.fromtimestamp(value, tz=timezone.utc)

    @classmethod
    def _str_from_utc(cls, utc: datetime) -> str:
        """Serialize *utc* in its shortest lossless form."""
        if utc.microsecond:
            return utc.strftime("%Y%m%dT%H%M%Su%fZ")
        if utc.hour or utc.minute or utc.second:
            return utc.strftime("%Y%m%dT%H%M%SZ")
        return utc.strftime("%Y%m%dTZ")

    @staticmethod
    def _generate_id() -> str:
        return str(uuid.uuid4()).upper().replace("-", "_")

    # ------------------------------------------------------------------
    # Properties

    @property
    def key(self) -> str:
        """The lowercase key."""
        return self._key

    @property
    def utc(self) -> datetime:
        """The instant as a timezone-aware UTC :class:`datetime.datetime`."""
        return self._utc

    @property
    def utcstr(self) -> str:
        """The instant serialized in its shortest lossless form."""
        return self._str_from_utc(self._utc)

    @property
    def id(self) -> str:
        """The uppercase id."""
        return self._id

    # ------------------------------------------------------------------
    # Dunders

    def __str__(self) -> str:
        return self._str

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._str!r})"

    def _cmp(self) -> tuple[datetime, str, str]:
        return (self._utc, self._key, self._id)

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

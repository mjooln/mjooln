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

    * **key** -- a string matching :data:`KEY_REGEX` (lowercase, allows
      double underscores as separators, forbids triple+).
    * **id** -- a string matching :data:`ID_REGEX` (uppercase/digits, allows
      single underscores, forbids double+).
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

    **Subclassing**

    Subclasses can override :data:`KEY_REGEX`, :data:`UTC_REGEX`,
    :data:`ID_REGEX` or :data:`CLASS_SEPARATOR` at class level; all compiled
    regular expressions (``_KEY_RE``, ``_UTC_RE``, ``_ID_RE``, ``_ATOM_RE``,
    ``_SEARCH_RE``, ``REGEX``) are recompiled automatically via
    :meth:`__init_subclass__`.

    Three overridable hooks let subclasses customise construction:

    * :meth:`_default_id` -- generates the id when none is supplied.
    * :meth:`_coerce_key` -- post-processes the key string after regex match.
    * :meth:`_coerce_id` -- post-processes the id string after regex match.

    Scanner classmethods (:meth:`matches`, :meth:`found_in`, :meth:`find`,
    :meth:`find_one`) automatically use the class's compiled regex so they
    specialise correctly when called on a subclass.
    """

    __slots__ = ("_key", "_utc", "_id", "_str")

    CLASS_SEPARATOR = "___"

    #: Canonical serialization format for the utc instant.
    UTC_FORMAT = "%Y%m%dT%H%M%Su%fZ"
    #: Accepted input formats for a utc string, in parse-preference order.
    UTC_FORMATS = ("%Y%m%dT%H%M%Su%fZ", "%Y%m%dT%H%M%SZ", "%Y%m%dTZ")

    #: Lowercase letters, digits, and single/double underscores.
    #: Triple or more consecutive underscores are forbidden (reserved as
    #: CLASS_SEPARATOR).  No leading or trailing underscore.
    KEY_REGEX = r"[a-z](?:[a-z0-9]|_[a-z0-9]|__[a-z0-9])*"
    #: Date only, date and time, or date and time with microseconds.
    UTC_REGEX = r"\d{8}T(?:\d{6}(?:u\d{6})?)?Z"
    #: Uppercase letters and digits with single underscores; no double+.
    #: No leading or trailing underscore.
    ID_REGEX = r"[A-Z0-9](?:[A-Z0-9]|_[A-Z0-9])*"
    #: Full serialized atom (unanchored; use _ATOM_RE for full-match).
    REGEX = rf"{UTC_REGEX}{CLASS_SEPARATOR}{KEY_REGEX}{CLASS_SEPARATOR}{ID_REGEX}"

    #: Exception type raised by scanner methods on this class.
    #: Override in subclasses to raise a domain-specific error.
    _ERROR: type[Exception] = ValueError

    _KEY_RE = re.compile(rf"^{KEY_REGEX}$")
    _UTC_RE = re.compile(rf"^{UTC_REGEX}$")
    _ID_RE = re.compile(rf"^{ID_REGEX}$")
    # Anchored — used for exact match in __init__ and matches().
    _ATOM_RE = re.compile(
        rf"^(?P<utc>{UTC_REGEX}){CLASS_SEPARATOR}"
        rf"(?P<key>{KEY_REGEX}){CLASS_SEPARATOR}"
        rf"(?P<id>{ID_REGEX})$"
    )
    # Unanchored — used for search / finditer in scanner classmethods.
    _SEARCH_RE = re.compile(
        rf"(?P<utc>{UTC_REGEX}){CLASS_SEPARATOR}"
        rf"(?P<key>{KEY_REGEX}){CLASS_SEPARATOR}"
        rf"(?P<id>{ID_REGEX})"
    )

    # ------------------------------------------------------------------
    # Subclass support

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Recompile all regex constants whenever a subclass overrides them."""
        super().__init_subclass__(**kwargs)
        cs = cls.CLASS_SEPARATOR
        cls._KEY_RE = re.compile(rf"^{cls.KEY_REGEX}$")
        cls._UTC_RE = re.compile(rf"^{cls.UTC_REGEX}$")
        cls._ID_RE = re.compile(rf"^{cls.ID_REGEX}$")
        cls.REGEX = rf"{cls.UTC_REGEX}{cs}{cls.KEY_REGEX}{cs}{cls.ID_REGEX}"
        cls._ATOM_RE = re.compile(
            rf"^(?P<utc>{cls.UTC_REGEX}){cs}"
            rf"(?P<key>{cls.KEY_REGEX}){cs}"
            rf"(?P<id>{cls.ID_REGEX})$"
        )
        cls._SEARCH_RE = re.compile(
            rf"(?P<utc>{cls.UTC_REGEX}){cs}"
            rf"(?P<key>{cls.KEY_REGEX}){cs}"
            rf"(?P<id>{cls.ID_REGEX})"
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
                    key = self._assign(
                        "key", key, self._coerce_key(m["key"])
                    )
                    utc = self._assign(
                        "utc", utc, self._utc_from_str(m["utc"])
                    )
                    identity = self._assign(
                        "id", identity, self._coerce_id(m["id"])
                    )
                case str() if self._UTC_RE.fullmatch(arg):
                    utc = self._assign("utc", utc, self._utc_from_str(arg))
                case str() if self._KEY_RE.fullmatch(arg):
                    key = self._assign("key", key, self._coerce_key(arg))
                case str() if self._ID_RE.fullmatch(arg):
                    identity = self._assign(
                        "id", identity, self._coerce_id(arg)
                    )
                case str():
                    raise ValueError(f"unrecognized atom argument: {arg!r}")
                case _:
                    raise TypeError(f"unsupported atom argument: {arg!r}")

        if key is None:
            raise ValueError("atom requires a key")
        if utc is None:
            utc = datetime.now(timezone.utc)
        if identity is None:
            identity = self._default_id()

        object.__setattr__(self, "_key", key)
        object.__setattr__(self, "_utc", utc)
        object.__setattr__(self, "_id", identity)
        object.__setattr__(
            self,
            "_str",
            self.CLASS_SEPARATOR.join([self._str_from_utc(utc), str(key), str(identity)]),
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
    def _default_id(cls) -> str:
        """Generate the default id for new atoms. Override in subclasses."""
        return cls._generate_id()

    @classmethod
    def _coerce_key(cls, key: str) -> str:
        """Post-process a key string after regex match. Override to wrap in
        a richer type (e.g. ``Way``) or apply additional validation."""
        return key

    @classmethod
    def _coerce_id(cls, id_str: str) -> str:
        """Post-process an id string after regex match. Override to wrap in
        a richer type (e.g. ``Space``) or apply additional validation."""
        return id_str

    # ------------------------------------------------------------------
    # Parsing helpers

    @staticmethod
    def _assign(name: str, current: object, value: object) -> object:
        """Return *value*, raising ValueError if *current* is already set."""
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
    # Scanner classmethods

    @classmethod
    def matches(cls, value: str) -> bool:
        """Return True if *value* is exactly a serialized atom of this class."""
        return isinstance(value, str) and cls._ATOM_RE.fullmatch(value) is not None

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
        """Return the single atom found in *text*, or raise :data:`_ERROR`."""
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
    def key(self) -> str:
        """The key."""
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
        """The id."""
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

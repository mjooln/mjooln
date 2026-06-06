# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import datetime
import re

from mjooln.core import TimeError


class Time(datetime.datetime):
    """
    Timezone aware datetime objects in UTC

    Create using constructor::

        Time() or Time.now()
            Time(2020, 5, 21, 20, 5, 31, 930343)

        Time(2020, 5, 12)
            Time(2020, 5, 12)

        Time(2020, 5, 21, 20, 5, 31)
            Time(2020, 5, 21, 20, 5, 31)

    :meth:`seed` returns a string on the format
    ``<date>T<time>u<microseconds>Z``, and is \'designed\' to be file name and
    double click friendly, as well as easily recognizable within some string
    when using regular expressions. Printing a Time object returns seed, and
    Time can be created using :meth:`from_seed`::

        t = Time(2020, 5, 12)
        print(t)
            20200512T000000u000000Z

        t.seed
            '20200512T000000u000000Z'

        str(t)
            '20200512T000000u000000Z'

        Time.from_seed('20200512T000000u000000Z')
            Time(2020, 5, 12)

    For an `ISO 8601 <https://en.wikipedia.org/wiki/ISO_8601>`_
    formatted string, use custom function::

        t = Time('20200521T202041u590718Z')
        t.iso()
            '2020-05-21T20:20:41.590718+00:00'

    Similarly, Time can be created from ISO string::

        Time.from_iso('2020-05-21T20:20:41.590718+00:00')
            Time(2020, 5, 21, 20, 20, 41, 590718)


    Inputs or constructors may vary, but Time objects are *always* UTC.

    Constructor also takes regular datetime objects, provided they have
    timezone info::

        dt = datetime.datetime(2020, 5, 23, tzinfo=datetime.timezone.utc)
        Time(dt)
            Time(2020, 5, 23, 0, 0, tzinfo=datetime.timezone.utc)

    Time has element access like datetime, in addition to string convenience
    attributes::

        t = Time()
        print(t)
            20200522T190137u055918Z
        t.month
            5
        t.str.month
            '05'
        t.str.date
            '20200522'
        t.str.time
            '190137'

    Time has a method :meth:`add` for adding timedeltas directly to generate a
    new Time::

        t = Time(2020, 1, 1)
        t.add(days=2)
            Time(2020, 1, 3)

    """

    FORMAT = "%Y%m%dT%H%M%Su%fZ"
    SEED_REGEX = r"\d{8}T\d{6}u\d{6}Z"

    YEAR = "year"
    MONTH = "month"
    DAY = "day"
    HOUR = "hour"
    MINUTE = "minute"
    SECOND = "second"
    MICROSECOND = "microsecond"
    DATE = "date"
    TIME = "time"
    SEGMENTS = (YEAR, MONTH, DAY, HOUR, MINUTE, SECOND, MICROSECOND, DATE, TIME)

    ISO_REGEX = (
        r"(-?(?:[1-9][0-9]*)?[0-9]{4})-(1[0-2]|0[1-9])-"
        r"(3[01]|0[1-9]|[12][0-9])T(2[0-3]|[01][0-9]):"
        r"([0-5][0-9]):([0-5][0-9])(\.[0-9]+)?(Z|[+-]"
        r"(?:2[0-3]|[01][0-9]):[0-5][0-9])?"
    )

    _SEED_REGEX = re.compile(SEED_REGEX)
    _ISO_REGEX = re.compile(ISO_REGEX)

    ############################################################################
    # String methods
    ############################################################################

    @classmethod
    def is_seed(cls, str_: str) -> bool:
        """
        Checks if input string is an exact match for seed

        :param str_: Input string
        :return: True if input string is seed, False if not
        """
        return cls._SEED_REGEX.fullmatch(str_) is not None

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return cls._SEED_REGEX.search(text) is not None

    @classmethod
    def find_seeds(cls, text: str) -> list["Time"]:
        return [cls.from_seed(m) for m in cls._SEED_REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> "Time":
        matches = cls._SEED_REGEX.findall(text)
        if len(matches) == 1:
            return cls.from_seed(matches[0])
        if not matches:
            raise TimeError(f"No Time found in: {text!r}")
        raise TimeError(
            f"Found {len(matches)} Times in: {text!r}; use find_seeds() instead"
        )

    @classmethod
    def is_iso(cls, str_: str) -> bool:
        """
        Check if input string is
        `ISO 8601 <https://en.wikipedia.org/wiki/ISO_8601>`_

        Check is done using regex :data:`Time.ISO_REGEX`

        :param st: Maybe an ISO formatted string
        :return: True if input string is iso, False if not
        :rtype: bool
        """

        return cls._ISO_REGEX.fullmatch(str_) is not None

    ############################################################################
    # Create methods
    ############################################################################

    @classmethod
    def now(cls, tz=None):
        """
        Overrides ``datetime.datetime.now()``. Equivalent to ``Time()``

        :raise TimeError: If parameter ``tz`` has a value. Even if value is UTC
        :param tz: Do not use. Time is always UTC
        :return: Time
        """
        if tz:
            raise TimeError(
                "Time.now() does not allow input time zone info. "
                "Time is always UTC"
            )
        return cls()

    @classmethod
    def from_iso(cls, str_: str):
        """
        Create Time object from ISO 8601 string

        :param str_: ISO 8601 string
        :return: Time
        :rtype: Time
        """
        return cls(datetime.datetime.fromisoformat(str_))

    @classmethod
    def from_seed(cls, seed: str):
        """
        Create Time object from seed string

        :param seed: Seed string
        :rtype: Time
        """
        if not cls.is_seed(seed):
            raise TimeError(f"String is not Time seed: {seed}")
        ts = datetime.datetime.strptime(seed, cls.FORMAT)
        ts = ts.replace(tzinfo=datetime.UTC)
        return cls(ts)

    @classmethod
    def from_epoch(cls, epoch):
        """
        Create Time object from UNIX Epoch

        :param epoch: Unix epoch
        :type epoch: float
        :return: Time instance
        :rtype: Time
        """
        return cls(datetime.datetime.fromtimestamp(epoch, datetime.UTC))

    def __new__(cls, *args, **kwargs):
        if len(args) == 0 and len(kwargs) == 0:
            ts = datetime.datetime.now(datetime.UTC)
        elif len(args) == 1 and len(kwargs) == 0:
            arg = args[0]
            if arg is None:
                ts = datetime.datetime.now(datetime.UTC)
            elif isinstance(arg, str):
                if cls.is_seed(arg):
                    return cls.from_seed(arg)
                elif cls.is_iso(arg):
                    return cls.from_iso(arg)
                else:
                    raise TimeError(
                        "Cannot instantiate Time. String is not recognized as isostring or seed: "
                        f"{arg}"
                    )
            elif isinstance(arg, float):
                return cls.from_epoch(arg)
            elif isinstance(arg, Time):
                return arg
            elif isinstance(arg, datetime.datetime):
                if arg.tzinfo is None:
                    raise TimeError(
                        "Cannot create Time from datetime without timezone info"
                    )
                ts = arg.astimezone(datetime.UTC)
            else:
                raise TimeError(
                    f"Unable to interpret input argument: {arg} [{type(arg).__name__}]"
                )
        else:
            # Handle multiple args as (year, month, day, ...) constructor
            ts = datetime.datetime(*args, **kwargs)
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=datetime.UTC)
            else:
                ts = ts.astimezone(datetime.UTC)

        # Create the actual datetime object
        return super().__new__(
            cls,
            ts.year,
            ts.month,
            ts.day,
            ts.hour,
            ts.minute,
            ts.second,
            ts.microsecond,
            datetime.UTC,
        )

    class _StrHelper:
        """Helper for accessing string-formatted datetime components"""

        def __init__(self, time):
            self._time = time

        @property
        def year(self):
            return f"{self._time.year:04d}"

        @property
        def month(self):
            return f"{self._time.month:02d}"

        @property
        def day(self):
            return f"{self._time.day:02d}"

        @property
        def hour(self):
            return f"{self._time.hour:02d}"

        @property
        def minute(self):
            return f"{self._time.minute:02d}"

        @property
        def second(self):
            return f"{self._time.second:02d}"

        @property
        def microsecond(self):
            return f"{self._time.microsecond:06d}"

        @property
        def date(self):
            return f"{self.year}{self.month}{self.day}"

        @property
        def time(self):
            return f"{self.hour}{self.minute}{self.second}"

    @property
    def str(self):
        """Access string-formatted datetime components"""
        return self._StrHelper(self)

    def __str__(self):
        return self.seed

    def __repr__(self):
        times = [self.hour, self.minute, self.second]
        has_micro = self.microsecond > 0
        has_time = sum(times) > 0
        nums = [self.year, self.month, self.day]
        if has_time or has_micro:
            nums += times
        if has_micro:
            nums += [self.microsecond]
        numstr = ", ".join([str(x) for x in nums])
        return f"Time({numstr})"

    @property
    def seed(self):
        """Return seed format string"""
        return self.strftime(self.FORMAT)

    def epoch(self):
        """
        Get UNIX epoch (seconds since January 1st 1970)

        Wrapper for :meth:`datetime.datetime.timestamp`

        :return: Seconds since January 1st 1970
        :rtype: float
        """
        return self.timestamp()

    def iso(self, full=False):
        """Create `ISO 8601 <https://en.wikipedia.org/wiki/ISO_8601>`_ string

        Example::

            t = Time(2020, 5, 21)
            t.iso()
                '2020-05-21T00:00:00+00:00'

            t.iso(full=True)
                '2020-05-21T00:00:00.000000+00:00'

        :param full: If True, pad isostring to full length when microsecond is
            zero, so that all strings returned will have same length (has
            proved an issue with a certain document database tool, which
            was not able to parse varying iso string length without help)
        :type full: bool
        :return: str
        """
        iso = self.isoformat()
        if full:
            if len(iso) == 25:
                iso = iso.replace("+", ".000000+")
        return iso

    def add(
        self, days=0, hours=0, minutes=0, seconds=0, microseconds=0, weeks=0
    ):
        """
        Adds the input to current Time object and returns a new one

        :param days: Number of days
        :param hours: Number of hours
        :param minutes: Number of minutes
        :param seconds: Number of seconds
        :param microseconds: Number of microseconds
        :param weeks: Number of weeks

        :return: Current object plus added delta
        :rtype: Time
        """
        delta = datetime.timedelta(
            days=days,
            hours=hours,
            minutes=minutes,
            seconds=seconds,
            microseconds=microseconds,
            weeks=weeks,
        )
        return self + delta

    _VALID_SEGMENTS = set(SEGMENTS)

    def segments(self, keys: list | tuple | None = None) -> list[str]:
        """Return string-formatted datetime components for the given keys.

        Valid keys: year, month, day, hour, minute, second, microsecond, date, time.
        If keys is None, returns [year, month, day, hour, minute, second].
        """
        _map = {
            "year": self.str.year,
            "month": self.str.month,
            "day": self.str.day,
            "hour": self.str.hour,
            "minute": self.str.minute,
            "second": self.str.second,
            "microsecond": self.str.microsecond,
            "date": self.str.date,
            "time": self.str.time,
        }
        if keys is None:
            keys = ["year", "month", "day", "hour", "minute", "second"]
        invalid = set(keys) - self._VALID_SEGMENTS
        if invalid:
            raise TimeError(
                f"Invalid segment key(s): {invalid}. Valid: {self._VALID_SEGMENTS}"
            )
        return [_map[k] for k in keys]

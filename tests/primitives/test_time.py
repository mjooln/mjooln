import datetime

import pytest

from mjooln.core import TimeError
from mjooln import Time


class TestTimeConstructor:
    def test_now(self):
        t = Time()
        assert isinstance(t, Time)
        assert t.tzinfo is not None

    def test_none_gives_now(self):
        t = Time(None)
        assert isinstance(t, Time)

    def test_year_month_day(self):
        t = Time(2020, 1, 1)
        assert t.year == 2020
        assert t.month == 1
        assert t.day == 1
        assert str(t) == "20200101T000000u000000Z"

    def test_full_datetime(self):
        t = Time(2020, 1, 1, 20, 20, 20)
        assert str(t) == "20200101T202020u000000Z"

    def test_with_microsecond(self):
        t = Time(2020, 1, 1, 20, 20, 20, 123456)
        assert str(t) == "20200101T202020u123456Z"

    def test_from_aware_datetime(self):
        dt = datetime.datetime(2020, 5, 23, tzinfo=datetime.timezone.utc)
        t = Time(dt)
        assert t.year == 2020
        assert t.month == 5
        assert t.day == 23

    def test_from_unaware_datetime_raises(self):
        dt = datetime.datetime(2020, 5, 23)
        with pytest.raises(TimeError):
            Time(dt)

    def test_glass_pattern(self):
        t = Time(2020, 1, 1)
        assert Time(t) is t

    def test_from_epoch(self):
        t = Time(2020, 6, 15, 12, 0, 0)
        epoch = t.timestamp()
        t2 = Time(epoch)
        assert t2 == t

    def test_string_raises(self):
        with pytest.raises(TimeError):
            Time("some_string")


class TestTimeSeed:
    def test_str_is_seed(self):
        t = Time(2020, 1, 1)
        assert str(t) == "20200101T000000u000000Z"

    def test_seed_property(self):
        t = Time(2020, 1, 1)
        assert t.seed == "20200101T000000u000000Z"

    def test_is_seed(self):
        assert Time.is_seed("20200101T000000u000000Z")
        assert not Time.is_seed("not a seed")
        assert not Time.is_seed("2020-01-01T00:00:00+00:00")

    def test_from_seed(self):
        t = Time.from_seed("20200106T073022u399776Z")
        assert t == Time(2020, 1, 6, 7, 30, 22, 399776)

    def test_seed_in(self):
        t = Time(2020, 1, 1)
        assert Time.seed_in(f"text {t} here")
        assert not Time.seed_in("no time here")

    def test_find_seed(self):
        t = Time(2020, 1, 1)
        found = Time.find_seed(f"text {t} here")
        assert found == t

    def test_find_seed_none_raises(self):
        with pytest.raises((TimeError, ValueError)):
            Time.find_seed("nothing here")

    def test_find_seed_multiple_raises(self):
        t1 = Time(2020, 1, 1)
        t2 = Time(2020, 2, 2)
        with pytest.raises((TimeError, ValueError)):
            Time.find_seed(f"{t1} and {t2}")

    def test_find_seeds(self):
        t1 = Time(2020, 1, 1)
        t2 = Time(2020, 6, 15)
        t3 = Time(1989, 3, 14, 5, 5, 5)
        text = f"dates: {t1} and {t2} and {t3}"
        found = Time.find_seeds(text)
        assert len(found) == 3
        assert found == [t1, t2, t3]


class TestTimeIso:
    def test_is_iso(self):
        assert Time.is_iso("2020-01-01T00:00:00+00:00")
        assert Time.is_iso("2020-01-01T00:00:00.000000+00:00")
        assert not Time.is_iso("20200101T000000u000000Z")

    def test_from_iso(self):
        t = Time.from_iso("2020-01-06T07:30:22.399776+00:00")
        assert t == Time(2020, 1, 6, 7, 30, 22, 399776)

    def test_iso_method(self):
        t = Time(2020, 1, 1)
        assert t.iso() == "2020-01-01T00:00:00+00:00"

    def test_iso_full(self):
        t = Time(2020, 1, 1)
        assert t.iso(full=True) == "2020-01-01T00:00:00.000000+00:00"

    def test_roundtrip(self):
        t = Time(2020, 10, 6, 11, 7, 37, 512216)
        assert Time.from_iso(t.iso(full=True)) == t


class TestTimeEpoch:
    def test_epoch(self):
        t = Time(2020, 1, 1)
        epoch = t.epoch()
        assert isinstance(epoch, float)

    def test_from_epoch(self):
        t = Time(2020, 6, 15, 12, 0, 0)
        epoch = t.epoch()
        t2 = Time.from_epoch(epoch)
        assert t2 == t

    def test_roundtrip(self):
        t = Time.now()
        assert Time.from_epoch(t.epoch()) == t


class TestTimeRepr:
    def test_repr_date_only(self):
        t = Time(2020, 1, 1)
        assert repr(t) == "Time(2020, 1, 1)"

    def test_repr_with_time(self):
        t = Time(2020, 1, 1, 12, 12, 12)
        assert repr(t) == "Time(2020, 1, 1, 12, 12, 12)"

    def test_repr_with_microsecond(self):
        t = Time(2020, 1, 1, 12, 12, 12, 30000)
        assert repr(t) == "Time(2020, 1, 1, 12, 12, 12, 30000)"


class TestTimeStrHelper:
    def test_str_year(self):
        t = Time(2019, 5, 5)
        assert t.str.year == "2019"

    def test_str_month(self):
        t = Time(2019, 5, 5)
        assert t.str.month == "05"

    def test_str_day(self):
        t = Time(2019, 5, 5)
        assert t.str.day == "05"

    def test_str_time_components(self):
        t = Time(2019, 5, 5, 6, 7, 8)
        assert t.str.hour == "06"
        assert t.str.minute == "07"
        assert t.str.second == "08"

    def test_str_microsecond(self):
        t = Time(2019, 5, 5, 1, 1, 1, 23342)
        assert t.str.microsecond == "023342"

    def test_str_date(self):
        t = Time(2019, 5, 5)
        assert t.str.date == "20190505"

    def test_str_time(self):
        t = Time(2019, 5, 5)
        assert t.str.time == "000000"


class TestTimeSegments:
    def test_segments_default(self):
        t = Time(2023, 10, 15, 8, 30, 45)
        assert t.segments() == ["2023", "10", "15", "08", "30", "45"]

    def test_segments_date(self):
        t = Time(2023, 10, 15)
        assert t.segments(["date"]) == ["20231015"]

    def test_segments_time(self):
        t = Time(2023, 10, 15, 8, 30, 45)
        assert t.segments(["time"]) == ["083045"]

    def test_segments_year_month_day(self):
        t = Time(2023, 10, 15)
        assert t.segments(["year", "month", "day"]) == ["2023", "10", "15"]

    def test_segments_microsecond(self):
        t = Time(2023, 10, 15, 8, 30, 45, 123456)
        assert t.segments(["microsecond"]) == ["123456"]

    def test_segments_invalid_key_raises(self):
        t = Time(2023, 10, 15)
        with pytest.raises(TimeError):
            t.segments(["decade"])


class TestTimeAdd:
    def test_add_days(self):
        t = Time(2020, 1, 1)
        t2 = t.add(days=2)
        assert t2 == Time(2020, 1, 3)

    def test_add_hours(self):
        t = Time(2020, 1, 1)
        t2 = t.add(hours=25)
        assert t2 == Time(2020, 1, 2, 1)

import datetime

import pytest
import pytz

from mjooln.exception import ZuluError
from mjooln import Zulu


class TestZuluConstructor:

    def test_now(self):
        z = Zulu()
        assert isinstance(z, Zulu)
        assert z.tzinfo is not None

    def test_none_gives_now(self):
        z = Zulu(None)
        assert isinstance(z, Zulu)

    def test_year_month_day(self):
        z = Zulu(2020, 1, 1)
        assert z.year == 2020
        assert z.month == 1
        assert z.day == 1
        assert str(z) == "20200101T000000u000000Z"

    def test_full_datetime(self):
        z = Zulu(2020, 1, 1, 20, 20, 20)
        assert str(z) == "20200101T202020u000000Z"

    def test_with_microsecond(self):
        z = Zulu(2020, 1, 1, 20, 20, 20, 123456)
        assert str(z) == "20200101T202020u123456Z"

    def test_from_aware_datetime(self):
        dt = datetime.datetime(2020, 5, 23, tzinfo=pytz.utc)
        z = Zulu(dt)
        assert z.year == 2020
        assert z.month == 5
        assert z.day == 23

    def test_from_unaware_datetime_raises(self):
        dt = datetime.datetime(2020, 5, 23)
        with pytest.raises(ZuluError):
            Zulu(dt)

    def test_glass_pattern(self):
        z = Zulu(2020, 1, 1)
        assert Zulu(z) is z

    def test_from_epoch(self):
        z = Zulu(2020, 6, 15, 12, 0, 0)
        epoch = z.timestamp()
        z2 = Zulu(epoch)
        assert z2 == z

    def test_string_raises(self):
        with pytest.raises(ZuluError):
            Zulu("some_string")


class TestZuluSeed:

    def test_str_is_seed(self):
        z = Zulu(2020, 1, 1)
        assert str(z) == "20200101T000000u000000Z"

    def test_seed_property(self):
        z = Zulu(2020, 1, 1)
        assert z.seed == "20200101T000000u000000Z"

    def test_is_seed(self):
        assert Zulu.is_seed("20200101T000000u000000Z")
        assert not Zulu.is_seed("not a seed")
        assert not Zulu.is_seed("2020-01-01T00:00:00+00:00")

    def test_from_seed(self):
        z = Zulu.from_seed("20200106T073022u399776Z")
        assert z == Zulu(2020, 1, 6, 7, 30, 22, 399776)

    def test_seed_in(self):
        z = Zulu(2020, 1, 1)
        assert Zulu.seed_in(f"text {z} here")
        assert not Zulu.seed_in("no zulu here")

    def test_find_seed(self):
        z = Zulu(2020, 1, 1)
        found = Zulu.find_seed(f"text {z} here")
        assert found == z

    def test_find_seed_none_raises(self):
        with pytest.raises((ZuluError, ValueError)):
            Zulu.find_seed("nothing here")

    def test_find_seed_multiple_raises(self):
        z1 = Zulu(2020, 1, 1)
        z2 = Zulu(2020, 2, 2)
        with pytest.raises((ZuluError, ValueError)):
            Zulu.find_seed(f"{z1} and {z2}")

    def test_find_seeds(self):
        z1 = Zulu(2020, 1, 1)
        z2 = Zulu(2020, 6, 15)
        z3 = Zulu(1989, 3, 14, 5, 5, 5)
        text = f"dates: {z1} and {z2} and {z3}"
        found = Zulu.find_seeds(text)
        assert len(found) == 3
        assert found == [z1, z2, z3]


class TestZuluIso:

    def test_is_iso(self):
        assert Zulu.is_iso("2020-01-01T00:00:00+00:00")
        assert Zulu.is_iso("2020-01-01T00:00:00.000000+00:00")
        assert not Zulu.is_iso("20200101T000000u000000Z")

    def test_from_iso(self):
        z = Zulu.from_iso("2020-01-06T07:30:22.399776+00:00")
        assert z == Zulu(2020, 1, 6, 7, 30, 22, 399776)

    def test_iso_method(self):
        z = Zulu(2020, 1, 1)
        assert z.iso() == "2020-01-01T00:00:00+00:00"

    def test_iso_full(self):
        z = Zulu(2020, 1, 1)
        assert z.iso(full=True) == "2020-01-01T00:00:00.000000+00:00"

    def test_roundtrip(self):
        z = Zulu(2020, 10, 6, 11, 7, 37, 512216)
        assert Zulu.from_iso(z.iso(full=True)) == z


class TestZuluEpoch:

    def test_epoch(self):
        z = Zulu(2020, 1, 1)
        epoch = z.epoch()
        assert isinstance(epoch, float)

    def test_from_epoch(self):
        z = Zulu(2020, 6, 15, 12, 0, 0)
        epoch = z.epoch()
        z2 = Zulu.from_epoch(epoch)
        assert z2 == z

    def test_roundtrip(self):
        z = Zulu.now()
        assert Zulu.from_epoch(z.epoch()) == z


class TestZuluRepr:

    def test_repr_date_only(self):
        z = Zulu(2020, 1, 1)
        assert repr(z) == "Zulu(2020, 1, 1)"

    def test_repr_with_time(self):
        z = Zulu(2020, 1, 1, 12, 12, 12)
        assert repr(z) == "Zulu(2020, 1, 1, 12, 12, 12)"

    def test_repr_with_microsecond(self):
        z = Zulu(2020, 1, 1, 12, 12, 12, 30000)
        assert repr(z) == "Zulu(2020, 1, 1, 12, 12, 12, 30000)"


class TestZuluStrHelper:

    def test_str_year(self):
        z = Zulu(2019, 5, 5)
        assert z.str.year == "2019"

    def test_str_month(self):
        z = Zulu(2019, 5, 5)
        assert z.str.month == "05"

    def test_str_day(self):
        z = Zulu(2019, 5, 5)
        assert z.str.day == "05"

    def test_str_time_components(self):
        z = Zulu(2019, 5, 5, 6, 7, 8)
        assert z.str.hour == "06"
        assert z.str.minute == "07"
        assert z.str.second == "08"

    def test_str_microsecond(self):
        z = Zulu(2019, 5, 5, 1, 1, 1, 23342)
        assert z.str.microsecond == "023342"

    def test_str_date(self):
        z = Zulu(2019, 5, 5)
        assert z.str.date == "20190505"

    def test_str_time(self):
        z = Zulu(2019, 5, 5)
        assert z.str.time == "000000"


class TestZuluSegments:

    def test_segments_default(self):
        z = Zulu(2023, 10, 15, 8, 30, 45)
        assert z.segments() == ["2023", "10", "15", "08", "30", "45"]

    def test_segments_date(self):
        z = Zulu(2023, 10, 15)
        assert z.segments(["date"]) == ["20231015"]

    def test_segments_time(self):
        z = Zulu(2023, 10, 15, 8, 30, 45)
        assert z.segments(["time"]) == ["083045"]

    def test_segments_year_month_day(self):
        z = Zulu(2023, 10, 15)
        assert z.segments(["year", "month", "day"]) == ["2023", "10", "15"]

    def test_segments_microsecond(self):
        z = Zulu(2023, 10, 15, 8, 30, 45, 123456)
        assert z.segments(["microsecond"]) == ["123456"]

    def test_segments_invalid_key_raises(self):
        z = Zulu(2023, 10, 15)
        with pytest.raises(ZuluError):
            z.segments(["decade"])


class TestZuluAdd:

    def test_add_days(self):
        z = Zulu(2020, 1, 1)
        z2 = z.add(days=2)
        assert z2 == Zulu(2020, 1, 3)

    def test_add_hours(self):
        z = Zulu(2020, 1, 1)
        z2 = z.add(hours=25)
        assert z2 == Zulu(2020, 1, 2, 1)

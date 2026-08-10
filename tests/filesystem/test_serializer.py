# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from mjooln import Serializer


class TestJsonRoundtrip:
    def test_dumps_loads(self):
        data = {"key": "value", "number": 42, "nested": {"a": [1, 2, 3]}}
        s = Serializer.dumps(data)
        assert isinstance(s, str)
        result = Serializer.loads(s)
        assert result == data

    def test_dumps_compact(self):
        data = {"key": "value"}
        compact = Serializer.dumps(data, human=False)
        human = Serializer.dumps(data, human=True)
        assert len(compact) < len(human)


class TestFlatRoundtrip:
    def test_to_flat(self):
        data = {"a": {"b": 1}, "c": 2}
        assert Serializer.to_flat(data) == {"a__b": 1, "c": 2}

    def test_from_flat(self):
        data = {"a__b": 1, "c": 2}
        assert Serializer.from_flat(data) == {"a": {"b": 1}, "c": 2}

    def test_dumps_flat(self):
        data = {"a": {"b": 1}, "c": 2}
        s = Serializer.dumps(data, flat=True)
        result = Serializer.loads(s)
        assert result == {"a__b": 1, "c": 2}

    def test_loads_flat(self):
        data = {"a": {"b": 1}, "c": 2}
        s = Serializer.dumps(data, flat=True)
        result = Serializer.loads(s, flat=True)
        assert result == data

    def test_roundtrip(self):
        data = {"x": {"y": {"z": 42}}, "top": 1}
        s = Serializer.dumps(data, flat=True)
        result = Serializer.loads(s, flat=True)
        assert result == data

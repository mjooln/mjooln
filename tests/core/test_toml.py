# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Toml writer round trips (security review F5)."""

import tomllib

import pytest

from mjooln.core import Toml


def roundtrip(data):
    return tomllib.loads(Toml.dumps(data))


class TestKeys:
    @pytest.mark.parametrize(
        "key",
        [
            "plain_key-1",
            "with space",
            "a.b",
            'evil]\nkey_id = "x"',
            "x = 1",
            'quote"inside',
            "back\\slash",
            "",
            "æøå",
        ],
    )
    def test_scalar_key(self, key):
        assert roundtrip({key: 1}) == {key: 1}

    @pytest.mark.parametrize("key", ["slot", "evil]\n[x", "a.b", "with space"])
    def test_table_key(self, key):
        data = {"slots": {key: {"protection": "password", "n": 1}}}
        assert roundtrip(data) == data

    def test_bare_keys_stay_bare(self):
        assert Toml.dumps({"a_b-1": 1}) == "a_b-1 = 1\n"

    def test_non_string_key_raises(self):
        with pytest.raises(TypeError):
            Toml.dumps({1: "x"})


class TestValues:
    @pytest.mark.parametrize(
        "value",
        ["tab\there", "nl\nhere", "\x00nul", "\x1besc", "del\x7f", "\b\f\r"],
    )
    def test_control_characters(self, value):
        assert roundtrip({"v": value}) == {"v": value}

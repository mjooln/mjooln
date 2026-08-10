# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln.core.atom import Atom
from mjooln.core.atoms import Atoms


TS_STR = "20200512TZ"
SPACE1 = "AB12"
SPACE2 = "CD34"
SPACE3 = "EF56"

A1 = Atom("sensor", TS_STR, SPACE1)
A2 = Atom("meter", TS_STR, SPACE2)
A3 = Atom("temp", TS_STR, SPACE3)


class TestAtomsList:
    def test_len(self):
        ats = Atoms([A1, A2, A3])
        assert len(ats) == 3

    def test_contains(self):
        ats = Atoms([A1, A2, A3])
        assert A1 in ats
        assert A2 in ats
        assert A3 in ats
        assert Atom("other", TS_STR, SPACE1) not in ats

    def test_getitem(self):
        ats = Atoms([A1, A2, A3])
        assert ats[0] == A1
        assert ats[1] == A2
        assert ats[2] == A3
        assert ats[-1] == A3

    def test_slice(self):
        ats = Atoms([A1, A2, A3])
        sliced = ats[0:2]
        assert sliced == [A1, A2]

    def test_iter(self):
        ats = Atoms([A1, A2, A3])
        items = list(ats)
        assert items == [A1, A2, A3]

    def test_iadd(self):
        ats = Atoms([A1, A2])
        ats += A3
        assert len(ats) == 3
        assert ats[2] == A3

    def test_append(self):
        ats = Atoms([A1])
        ats.append(A2)
        assert len(ats) == 2
        assert ats[1] == A2

    def test_append_invalid_raises(self):
        ats = Atoms([A1])
        with pytest.raises(TypeError):
            ats.append("not an atom")

    def test_append_non_atom_raises(self):
        ats = Atoms([A1])
        with pytest.raises(TypeError):
            ats.append(None)

    def test_unique(self):
        ats = Atoms([A1, A2, A1, A3, A2])
        unique = ats.unique()
        assert len(unique) == 3
        # unique returns a set (order not guaranteed)
        assert set(unique) == {A1, A2, A3}

    def test_str(self):
        ats = Atoms([A1])
        s = str(ats)
        assert "[" in s
        assert "]" in s

    def test_repr(self):
        ats = Atoms([A1])
        r = repr(ats)
        assert "[" in r
        assert "]" in r

    def test_init_invalid_raises(self):
        with pytest.raises(TypeError):
            Atoms([A1, "not an atom"])

    def test_max(self):
        ats = Atoms([A1, A2, A3])
        # Atom inherits from str, so max() should work
        result = max(ats)
        assert result == max([A1, A2, A3])

    def test_min(self):
        ats = Atoms([A1, A2, A3])
        # Atom inherits from str, so min() should work
        result = min(ats)
        assert result == min([A1, A2, A3])

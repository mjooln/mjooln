import pytest

from mjooln import Atom, Atoms, Strands, Zulu


S1 = Strands("this__is__one_key")
S2 = Strands("this__is__two_key")
S3 = Strands("this__is__three_key")

A1 = Atom.from_seed(
    "20251115T110203u340268Z___this__is__one_key___B2B774DD_C814_4B58_9E86_04DBE6AE55CB"
)
A2 = Atom.from_seed(
    "20251115T110203u341093Z___this__is__two_key___7C50B7B9_FAE9_4861_9539_6D00B54A0FC9"
)
A3 = Atom.from_seed(
    "20251115T110203u341233Z___this__is__three_key___F90021BA_2D89_4745_9AE3_7312BD0E7410"
)


class TestAtomsList:

    def test_len(self):
        ats = Atoms([A1, A2, A3])
        assert len(ats) == 3

    def test_contains(self):
        ats = Atoms([A1, A2, A3])
        assert A1 in ats
        assert A2 in ats
        assert A3 in ats

    def test_getitem(self):
        ats = Atoms([A1, A2, A3])
        assert ats[0] == A1
        assert ats[1] == A2
        assert ats[2] == A3
        assert ats[-1] == A3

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

    def test_append_invalid_raises(self):
        ats = Atoms([A1])
        with pytest.raises(TypeError):
            ats.append("not an atom")

    def test_unique(self):
        ats = Atoms([A1, A2, A1, A3, A2])
        unique = ats.unique()
        assert len(unique) == 3


class TestAtomsFilter:

    def test_filter_by_strands(self):
        ats = Atoms([A1, A2, A3])
        filtered = ats.filter(strands=S1)
        assert len(filtered) == 1
        assert filtered[0].strands == S1

    def test_filter_by_strands_string(self):
        ats = Atoms([A1, A2, A3])
        filtered = ats.filter(strands="this__is__two_key")
        assert len(filtered) == 1
        assert filtered[0] == A2

    def test_filter_no_match(self):
        ats = Atoms([A1, A2, A3])
        filtered = ats.filter(strands="nonexistent")
        assert len(filtered) == 0

    def test_filter_none_returns_all(self):
        ats = Atoms([A1, A2, A3])
        filtered = ats.filter()
        assert len(filtered) == 3


class TestAtomsKeys:

    def test_keys_returns_strands(self):
        ats = Atoms([A1, A2, A3])
        keys = ats.keys()
        assert len(keys) == 3
        assert keys[0] == S1
        assert keys[1] == S2
        assert keys[2] == S3

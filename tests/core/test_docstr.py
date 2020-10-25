import pytest

from mjooln import DocStr, DocStrError


def test_is():
    class Tester(str, DocStr):
        _REGEX = r'\d'

    assert not Tester.is_docstr('a')
    assert not Tester.is_docstr('aa')
    assert Tester.is_docstr('5')
    assert not Tester.is_docstr('44')


def test_find_one():
    class Tester(str, DocStr):
        _REGEX = r'\d'

        @classmethod
        def from_docstr(cls, str_: str):
            return cls(str_)

    with pytest.raises(DocStrError):
        Tester.find_one('a')
    with pytest.raises(DocStrError):
        Tester.find_one('aa')
    assert Tester.find_one('5')
    assert Tester.find_one('a4')
    assert Tester.find_one('aa4')
    assert Tester.find_one('aa4a')



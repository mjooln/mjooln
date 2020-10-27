import pytest

from mjooln import DocStr, DocStrError


def test_is():
    class Tester(str, DocStr):
        _REGEX = r'\d'

    assert not Tester.is_docstr('a')
    assert not Tester.is_docstr('aa')
    assert Tester.is_docstr('5')
    assert not Tester.is_docstr('44')
    assert not Tester.is_docstr('b4')
    assert not Tester.is_docstr('4b')


def test_is_in():
    class Tester(str, DocStr):
        _REGEX = r'\d'

    assert not Tester.is_docstr('a')
    assert not Tester.is_docstr('aa')
    assert Tester.is_docstr('5')
    assert not Tester.is_docstr('44')
    assert not Tester.is_docstr('b4')
    assert not Tester.is_docstr('4b')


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


def test_find_all():
    class Tester(str, DocStr):
        _REGEX = r'\d'

        @classmethod
        def from_docstr(cls, str_: str):
            return cls(str_)

    assert Tester.find_all('a') == []
    assert Tester.find_all('aa') == []
    assert Tester.find_all('5') == ['5']
    assert Tester.find_all('a4') == ['4']
    assert Tester.find_all('aa4') == ['4']
    assert Tester.find_all('aa4a') == ['4']
    assert Tester.find_all('a3a4a') == ['3', '4']
    assert Tester.find_all('a3a4a5') == ['3', '4', '5']
    assert Tester.find_all('2a3a4a5') == ['2', '3', '4', '5']

import pytest

from mjooln import Element, InvalidElement


def test_element():
    element = Element('some_element')
    assert element == 'some_element'
    with pytest.raises(InvalidElement):
        Element('Invalidelement')
    with pytest.raises(InvalidElement):
        Element('invalid element')
    with pytest.raises(InvalidElement):
        Element('3 invalidelement')
    with pytest.raises(InvalidElement):
        Element('_invalidelement')
    with pytest.raises(InvalidElement):
        Element('invalid__separator')


def test_is_stub():
    assert Element.is_stub('valid_key')
    assert not Element.is_stub('invalid__element__for_real')
    assert not Element.is_stub('_invalid_element')
    assert not Element.is_stub('__invalid_element')
    assert not Element.is_stub('invalid_element_')
    assert not Element.is_stub('invalid_element__')
    assert Element.is_stub('2valid_element')
    assert not Element.is_stub('invalid element')
    assert not Element.is_stub('invalid__element__no2')
    assert Element.is_stub('valid_element_2')
    assert Element.is_stub('valid_2')
    assert Element.is_stub('valid2')
    assert Element.is_stub('2_valid')
    assert Element.is_stub('2valid')
    assert not Element.is_stub('a')
    assert Element.is_stub('ab')
    assert Element.is_stub('abc')
    assert not Element.is_stub('_ab')
    assert not Element.is_stub('_a')
    assert Element.is_stub('a_b')
    assert not Element.is_stub('ab_')
    assert not Element.is_stub('a__')
    assert not Element.is_stub('__a')
    assert Element.is_stub('12')
    assert Element.is_stub('1ab')
    assert Element.is_stub('a2b')
    assert Element.is_stub('ab3')
    assert Element.is_stub('a44')
    assert Element.is_stub('55a')

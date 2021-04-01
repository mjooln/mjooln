import pytest

from mjooln.exception import PixieInPipeline
from mjooln.core import Config
from mjooln.atom import Element, InvalidElement


def test_element():
    element = Element('some_element')
    assert element == 'some_element'
    if Config.PIXIE_IN_PIPELINE:
        with pytest.raises(PixieInPipeline):
            Element('Invalidelement')
        with pytest.raises(PixieInPipeline):
            Element('invalid element')
        with pytest.raises(PixieInPipeline):
            Element('3 invalidelement')
        with pytest.raises(PixieInPipeline):
            Element('_invalidelement')
        with pytest.raises(PixieInPipeline):
            Element('invalid__separator')
    else:
        with pytest.raises(InvalidElement):
            Element.verify_element('Invalidelement')
        with pytest.raises(InvalidElement):
            Element.verify_element('invalid element')
        with pytest.raises(InvalidElement):
            Element.verify_element('3 invalidelement')
        with pytest.raises(InvalidElement):
            Element.verify_element('_invalidelement')
        with pytest.raises(InvalidElement):
            Element.verify_element('invalid__separator')


def test_is_seed():
    assert Element.is_seed('valid_key')
    assert not Element.is_seed('invalid__element__for_real')
    assert not Element.is_seed('_invalid_element')
    assert not Element.is_seed('__invalid_element')
    assert not Element.is_seed('invalid_element_')
    assert not Element.is_seed('invalid_element__')
    assert Element.is_seed('2valid_element')
    assert not Element.is_seed('invalid element')
    assert not Element.is_seed('invalid__element__no2')
    assert Element.is_seed('valid_element_2')
    assert Element.is_seed('valid_2')
    assert Element.is_seed('valid2')
    assert Element.is_seed('2_valid')
    assert Element.is_seed('2valid')
    # Handle lower element lenghts specifically. Should never be more than 3
    if Config.MINIMUM_ELEMENT_LENGTH == 1:
        assert Element.is_seed('a')
    else:
        assert not Element.is_seed('a')
    if Config.MINIMUM_ELEMENT_LENGTH <= 2:
        assert Element.is_seed('ab')
    elif Config.MINIMUM_ELEMENT_LENGTH < 2:
        assert not Element.is_seed('ab')
    assert Element.is_seed('abc')
    assert not Element.is_seed('_ab')
    assert not Element.is_seed('_a')
    assert Element.is_seed('a_b')
    assert not Element.is_seed('ab_')
    assert not Element.is_seed('a__')
    assert not Element.is_seed('__a')
    assert Element.is_seed('12')
    assert Element.is_seed('1ab')
    assert Element.is_seed('a2b')
    assert Element.is_seed('ab3')
    assert Element.is_seed('a44')
    assert Element.is_seed('55a')

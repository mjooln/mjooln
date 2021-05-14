import pytest

from mjooln.core import *


def test_word():
    word = Word('some_word')
    assert word == 'some_word'
    if PIXIE_IN_PIPELINE:
        with pytest.raises(PixieInPipeline):
            Word('Invalidword')
        with pytest.raises(PixieInPipeline):
            Word('invalid word')
        with pytest.raises(PixieInPipeline):
            Word('3 invalidword')
        with pytest.raises(PixieInPipeline):
            Word('_invalidword')
        with pytest.raises(PixieInPipeline):
            Word('invalid__separator')
    else:
        with pytest.raises(BadWord):
            Word.check('Invalidword')
        with pytest.raises(BadWord):
            Word.check('invalid word')
        with pytest.raises(BadWord):
            Word.check('3 invalidword')
        with pytest.raises(BadWord):
            Word.check('_invalidword')
        with pytest.raises(BadWord):
            Word.check('invalid__separator')


def test_is_seed():
    assert Word.is_seed('valid_key')
    assert not Word.is_seed('invalid__word__for_real')
    assert not Word.is_seed('_invalid_word')
    assert not Word.is_seed('__invalid_word')
    assert not Word.is_seed('invalid_word_')
    assert not Word.is_seed('invalid_word__')
    assert Word.is_seed('2valid_word')
    assert not Word.is_seed('invalid word')
    assert not Word.is_seed('invalid__word__no2')
    assert Word.is_seed('valid_word_2')
    assert Word.is_seed('valid_2')
    assert Word.is_seed('valid2')
    assert Word.is_seed('2_valid')
    assert Word.is_seed('2valid')
    # Handle lower word lenghts specifically. Should never be more than 3
    if MINIMUM_WORD_LENGTH == 1:
        assert Word.is_seed('a')
    else:
        assert not Word.is_seed('a')
    if MINIMUM_WORD_LENGTH <= 2:
        assert Word.is_seed('ab')
    elif MINIMUM_WORD_LENGTH < 2:
        assert not Word.is_seed('ab')
    assert Word.is_seed('abc')
    assert not Word.is_seed('_ab')
    assert not Word.is_seed('_a')
    assert Word.is_seed('a_b')
    assert not Word.is_seed('ab_')
    assert not Word.is_seed('a__')
    assert not Word.is_seed('__a')
    assert Word.is_seed('12')
    assert Word.is_seed('1ab')
    assert Word.is_seed('a2b')
    assert Word.is_seed('ab3')
    assert Word.is_seed('a44')
    assert Word.is_seed('55a')

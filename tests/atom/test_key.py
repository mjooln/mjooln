import pytest

from mjooln.exception import PixieInPipeline
from mjooln.core.config import Config
from mjooln import Key, InvalidKey


def test_key():
    key = Key('some_key')
    assert key == 'some_key'
    if Config.PIXIE_IN_PIPELINE:
        with pytest.raises(PixieInPipeline):
            Key('Invalidkey')
        with pytest.raises(PixieInPipeline):
            Key('invalid key')
        with pytest.raises(PixieInPipeline):
            Key('3invalidkey')
        with pytest.raises(PixieInPipeline):
            Key('_invalidkey')
        with pytest.raises(PixieInPipeline):
            Key('invalid___separator')
    else:
        with pytest.raises(InvalidKey):
            Key('Invalidkey')
        with pytest.raises(InvalidKey):
            Key('invalid key')
        with pytest.raises(InvalidKey):
            Key('3invalidkey')
        with pytest.raises(InvalidKey):
            Key('_invalidkey')
        with pytest.raises(InvalidKey):
            Key('invalid___separator')

    assert ['aaa', 'bbb', 'ccc'] == Key('aaa__bbb__ccc').elements()
    assert ['a_b', 'c_d', 'e_f'] == Key('a_b__c_d__e_f').elements()


def test_is_seed():
    assert Key.is_seed('valid_key')
    assert Key.is_seed('valid__key__for_real')
    assert not Key.is_seed('_invalid_key__at_all')
    assert not Key.is_seed('__invalid_key__at_all')
    assert not Key.is_seed('at_all__invalid_key_')
    assert not Key.is_seed('__at_allinvalid_key__')
    assert not Key.is_seed('2invalid_key__at_all')
    assert not Key.is_seed('invalid key__at_all')
    assert Key.is_seed('valid__key__no2')
    assert Key.is_seed('a__at_all')
    assert Key.is_seed('abc__at_all')
    assert not Key.is_seed('_ab__at_all')
    assert Key.is_seed('a_b__at_all')
    assert not Key.is_seed('at_all__ab_')
    assert not Key.is_seed('at_all__a__')
    assert not Key.is_seed('__a__at_all')



import pytest

from mjooln import Key, InvalidKey


def test_key():
    key = Key('some_key')
    assert key == 'some_key'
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


def test_is_key():
    assert Key.is_stub('valid_key')
    assert Key.is_stub('valid__key__for_real')
    assert not Key.is_stub('_invalid_key__at_all')
    assert not Key.is_stub('__invalid_key__at_all')
    assert not Key.is_stub('at_all__invalid_key_')
    assert not Key.is_stub('__at_allinvalid_key__')
    assert not Key.is_stub('2invalid_key__at_all')
    assert not Key.is_stub('invalid key__at_all')
    assert Key.is_stub('valid__key__no2')
    assert not Key.is_stub('ab__at_all')
    assert Key.is_stub('abc__at_all')
    assert not Key.is_stub('_ab__at_all')
    assert Key.is_stub('a_b__at_all')
    assert not Key.is_stub('at_all__ab_')
    assert not Key.is_stub('at_all__a__')
    assert not Key.is_stub('__a__at_all')



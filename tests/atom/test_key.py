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

    assert ['a', 'b', 'c'] == Key('a__b__c').parts()
    assert ['a_b', 'c_d', 'e_f'] == Key('a_b__c_d__e_f').parts()


def test_is_key():
    assert Key.is_key('valid_key')
    assert Key.is_key('valid__key__for_real')
    assert not Key.is_key('_invalid_key')
    assert not Key.is_key('__invalid_key')
    assert not Key.is_key('invalid_key_')
    assert not Key.is_key('invalid_key__')
    assert not Key.is_key('2invalid_key')
    assert not Key.is_key('invalid key')
    assert Key.is_key('valid__key__2')
    assert not Key.is_key('ab')
    assert Key.is_key('abc')
    assert not Key.is_key('_ab')
    assert Key.is_key('a_b')
    assert not Key.is_key('ab_')
    assert not Key.is_key('a__')
    assert not Key.is_key('__a')



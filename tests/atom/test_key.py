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
    assert Key.is_stub('valid_key')
    assert Key.is_stub('valid__key__for_real')
    assert not Key.is_stub('_invalid_key')
    assert not Key.is_stub('__invalid_key')
    assert not Key.is_stub('invalid_key_')
    assert not Key.is_stub('invalid_key__')
    assert not Key.is_stub('2invalid_key')
    assert not Key.is_stub('invalid key')
    assert Key.is_stub('valid__key__2')
    assert not Key.is_stub('ab')
    assert Key.is_stub('abc')
    assert not Key.is_stub('_ab')
    assert Key.is_stub('a_b')
    assert not Key.is_stub('ab_')
    assert not Key.is_stub('a__')
    assert not Key.is_stub('__a')



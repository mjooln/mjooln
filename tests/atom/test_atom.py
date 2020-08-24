import pytest

from mjooln import Atom, AtomError, Zulu, Key, Identity


def test_atom():
    k = Key('some_key')
    z = Zulu()
    i = Identity()
    s = Atom(z, k, i)
    assert str(s) == f'{z}{Atom.SEPARATOR}{k}{Atom.SEPARATOR}{i}'
    assert Atom.is_atom(str(s))
    assert s.key == k
    assert s.zulu == z
    assert s.identity == i
    ss = Atom(str(s))
    assert str(ss) == str(s)

    with pytest.raises(AtomError):
        Atom()
    with pytest.raises(AtomError):
        Atom(zulu=z)
    with pytest.raises(AtomError):
        Atom(zulu=z, identity=i)

    with pytest.raises(AtomError):
        Atom(f'{z}{k}{Atom.SEPARATOR}{i}')

    with pytest.raises(AtomError):
        Atom(f'{z}{Atom.SEPARATOR}{k}{i}')

    with pytest.raises(AtomError):
        Atom('This is not a segment')


def test_is_atom():
    astr = '20200824T114429u214542Z___test___12B6F700_7D40_4EEB_B688_3389AB95AC53'
    assert Atom.is_atom(astr)
    not_astr = '20200824T114429u214542Z___test___12B6F00_7D40_4EEB_B688_3389AB95AC53'
    assert not Atom.is_atom(not_astr)
    not_astr = '20200824T11442u214542Z___test___12B6F700_7D40_4EEB_B688_3389AB95AC53___test'
    assert not Atom.is_atom(not_astr)
    not_astr = '20200824T114429u214542Z__test___12B6F700_7D40_4EEB_B688_3389AB95AC53'
    assert not Atom.is_atom(not_astr)
    not_astr = '20200824T114429u214542Z___test__12B6F700_7D40_4EEB_B688_3389AB95AC53'
    assert not Atom.is_atom(not_astr)
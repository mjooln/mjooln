import pytest

from mjooln import Atom, AtomError, Zulu, Key, Identity


def test_atom():
    k = Key('some_key')
    z = Zulu()
    i = Identity()
    s = Atom(k, zulu=z, identity=i)
    assert str(s) == f'{str(z)}{Atom.SEPARATOR}{str(k)}{Atom.SEPARATOR}{str(i)}'
    assert Atom.is_atom(str(s))
    assert s.key == k
    assert s.zulu == z
    assert s.identity == i
    ss = Atom(str(s))
    assert str(ss) == str(s)

    with pytest.raises(TypeError):
        Atom()
    with pytest.raises(TypeError):
        Atom(zulu=z)
    with pytest.raises(TypeError):
        Atom(zulu=z, identity=i)

    with pytest.raises(AtomError):
        Atom(f'{z}{k}{Atom.SEPARATOR}{i}')

    with pytest.raises(AtomError):
        Atom(f'{z}{Atom.SEPARATOR}{k}{i}')

    with pytest.raises(AtomError):
        Atom('This is not a segment')


def test_atom_doc():
    a = Atom(key='test_me')
    dic = a.to_dict()
    doc = a.to_doc()
    assert dic['identity'] == doc['identity']
    assert dic['zulu'] == a.zulu
    #TODO: More


def test_default():
    with pytest.raises(AtomError):
        Atom.default()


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

    not_astr = '20200824T114429u214542Z'
    assert not Atom.is_atom(not_astr)
    not_astr = 'test'
    assert not Atom.is_atom(not_astr)
    not_astr = '12B6F700_7D40_4EEB_B688_3389AB95AC53'
    assert not Atom.is_atom(not_astr)
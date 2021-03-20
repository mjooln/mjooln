import pytest
from mjooln import Atom
from mjooln.root import Trunk, Ground, Cave, GroundProblem


def test_make_trunk(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    trunk = Trunk.make(tmp_folder, Atom(key1))
    assert trunk.origin == 'trunk'
    assert trunk.folder == tmp_folder
    with pytest.raises(AttributeError):
        _ = trunk.species
    with pytest.raises(AttributeError):
        _ = trunk.structure
    assert trunk.atom.key() == key1
    assert key1 in Cave.trunks.keys()


def test_make_ground(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    with pytest.raises(GroundProblem):
        _ = Ground.make(tmp_folder, Atom(key1))
    ground = Ground.settle(tmp_folder, Atom(key1))
    assert ground.origin == 'ground'
    assert ground.folder == tmp_folder
    with pytest.raises(AttributeError):
        _ = ground.species
    assert ground.structure == 'folder'
    assert ground.atom.key() == key1
    assert key1 in Cave.trunks.keys()





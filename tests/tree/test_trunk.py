import pytest
from mjooln import Atom
from mjooln.trunk import Trunk, Ground, Cave, GroundProblem, Tree, TreeError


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


def test_settle_ground(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    with pytest.raises(GroundProblem):
        _ = Ground.make(tmp_folder, Atom(key1))
    ground = Ground.settle(tmp_folder, Atom(key1))
    assert ground.origin == 'ground'
    assert ground.folder == tmp_folder
    with pytest.raises(AttributeError):
        _ = ground.species
    assert ground.structure == 'Ground'
    assert ground.atom.key() == key1
    assert key1 in Cave.trunks.keys()


def test_plant_tree(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    with pytest.raises(TreeError):
        _ = Tree.make(tmp_folder, Atom(key1))
    tree = Tree.plant(tmp_folder, Atom(key1))
    assert tree.origin == 'tree'
    assert tree.folder == tmp_folder.append(key1)
    with pytest.raises(AttributeError):
        _ = tree.structure
    assert tree.species == 'Tree'
    assert tree.atom.key() == key1
    atom = Atom.from_seed('20210321T093621u495156Z___test__branch___61C6E305_B0EA_4AAC_879B_2A71E9F91A53')
    assert tree.branch.grow(atom) == ['test__branch', '2021', '03', '21']
    assert key1 in Cave.trunks.keys()

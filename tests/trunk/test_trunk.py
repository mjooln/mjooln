import pytest

from mjooln.exception import GroundProblem, TreeError
from mjooln.atom import Atom
from mjooln.file import File, Folder
from mjooln.trunk import Trunk, Ground, Cave, Tree, Nutrient


def test_make_trunk(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    trunk = Trunk.make(tmp_folder, Atom(key1))
    trunk.exists()
    assert trunk.origin == 'trunk'
    assert trunk.folder == tmp_folder.append('.trunk')
    with pytest.raises(AttributeError):
        _ = trunk.species
    with pytest.raises(AttributeError):
        _ = trunk.structure
    assert trunk.atom.key() == key1
    assert key1 in Cave.trunks.keys()


def test_destroy_trunk(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    trunk = Trunk.make(tmp_folder, key1)
    trunk_folder = tmp_folder.append('.trunk')
    trunk_file = trunk_folder.file('.trunk.yaml')
    assert Cave.exists(key1)
    assert tmp_folder.exists()
    assert trunk_folder.exists()
    assert trunk_file.exists()
    trunk.destroy()
    assert not Cave.exists(key1)
    assert tmp_folder.exists()
    assert not trunk_folder.exists()
    assert not trunk_file.exists()


def test_settle_ground(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    with pytest.raises(GroundProblem):
        _ = Ground.make(tmp_folder, key1)
    ground = Ground.settle(tmp_folder, key1)
    assert Cave.exists(key1)
    assert ground.origin == 'ground'
    assert ground == tmp_folder
    with pytest.raises(AttributeError):
        _ = ground.species
    assert ground.structure == 'Ground'
    assert ground.atom.key() == key1
    assert key1 in Cave.trunks.keys()


def test_unsettle_ground(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    ground = Ground.settle(tmp_folder, key1)
    trunk_folder = tmp_folder.append('.trunk')
    trunk_file = trunk_folder.file('.trunk.yaml')
    assert Cave.exists(key1)
    assert trunk_folder.exists()
    assert trunk_file.exists()
    assert tmp_folder.exists()
    ground.unsettle()
    assert not Cave.exists(key1)
    assert not trunk_folder.exists()
    assert not trunk_file.exists()
    assert tmp_folder.exists()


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
    atom = Atom.from_seed(
        '20210321T093621u495156Z___test__branch___61C6E305_B0EA_4AAC_879B_2A71E9F91A53')
    file = tmp_folder.file('test.txt')
    nutrient = Nutrient(file, atom)
    assert tree.branch.grow(nutrient) == ['test__branch', '2021', '03', '21']
    file2 = File.make(tmp_folder, atom.seed(), extension='txt')
    nutrient2 = Nutrient(file2)
    assert nutrient.atom() == nutrient2.atom()
    assert tree.branch.grow(nutrient2) == ['test__branch', '2021', '03', '21']

    assert key1 in Cave.trunks.keys()


def test_uproot_tree(tmp_folder, trunk_keys):
    key1, key2, key3 = trunk_keys
    tree = Tree.plant(tmp_folder, key1)
    tree_folder = tmp_folder.append(key1)
    trunk_folder = tree_folder.append('.trunk')
    trunk_file = trunk_folder.file('.trunk.yaml')
    assert Cave.exists(key1)
    assert tmp_folder.exists()
    assert tree_folder.exists()
    assert trunk_folder.exists()
    assert trunk_file.exists()
    tree.uproot()
    assert not Cave.exists(key1)
    assert tmp_folder.exists()
    assert not tree_folder.exists()
    assert not trunk_folder.exists()
    assert not trunk_file.exists()

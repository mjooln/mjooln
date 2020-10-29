import pytest
from mjooln import File, NotRootException, Key, Atom
from mjooln.tree.ground import GroundProblem, Ground, NoGround
from mjooln.tree.root import Root
from mjooln.filesystem.folder import Folder
from mjooln.filesystem.filesystem import FileSystem as fs


def test_settle(tmp_folder):
    ground = Ground.settle(tmp_folder, Key('test_ground'))
    assert ground.atom.key() == 'test_ground'
    assert ground.list() == []
    assert len(list(ground.walk())) == 0
    assert len(ground.cave.list()) == 0
    ground = Ground(tmp_folder)
    assert ground.atom.key() == 'test_ground'


def test_no_ground(tmp_folder):
    with pytest.raises(NoGround):
        Ground(tmp_folder)


def test_key_mismatch(tmp_folder):
    ground = Ground.settle(tmp_folder, Key('test_ground'))
    folder = Folder(ground)
    ground_folder = Folder(folder.list('.*')[0])
    cave, cave_file = Ground._cave_and_file(ground_folder, 'test_ground')
    atom = Atom('rubbish')
    cave_file.write(atom)
    with pytest.raises(GroundProblem):
        Ground(tmp_folder)


def test_no_cave_file(tmp_folder):
    ground = Ground.settle(tmp_folder, Key('test_ground'))
    folder = Folder(ground)
    ground_folder = Folder(folder.list('.*')[0])
    cave, cave_file = Ground._cave_and_file(ground_folder, 'test_ground')
    cave_file.delete()
    with pytest.raises(GroundProblem):
        Ground(tmp_folder)


def test_settle_twice(tmp_folder):
    Ground.settle(tmp_folder, Key('test_ground'))
    with pytest.raises(GroundProblem):
        Ground.settle(tmp_folder, Key('test_ground_2'))


def test_cave(tmp_folder, tmp_files):
    ground = Ground.settle(tmp_folder, Key('test_ground'))
    assert len(ground.list()) == len(tmp_files)
    for file in tmp_files:
        file.move(ground.cave)
    assert len(ground.list()) == 0
    assert len(ground.cave.list()) == len(tmp_files)


def test_roots(tmp_folder, tmp_files):
    ground = Ground.settle(tmp_folder, Key('test_ground'))
    r1 = Root.plant(ground, Key('root_1'))
    f1 = Folder.join(ground, Key('folder_1'))
    f1.create()
    r2 = Root.plant(f1, Key('root_2'))
    f2 = Folder.join(f1, Key('folder_2'))
    f2.create()
    r3 = Root.plant(f2, Key('root_3'))
    assert len(ground.list()) == 5
    for file in tmp_files:
        file.copy(f1).copy(f2)
        file.copy(r1._folder).copy(r2._folder).copy(r3._folder)

    roots = ground.roots()
    assert len(roots) == 1

    roots = ground.roots(max_depth=2)
    assert len(roots) == 2

    roots = ground.roots(max_depth=3)
    assert len(roots) == 3


def test_list_and_walk(tmp_folder, random_string):
    fi_count = 0
    fo_count = 0
    fi_size = 0
    for i in range(10):
        fo = tmp_folder.append(f'folder_{fo_count}')
        fo.touch()
        fo_count += 1
        for j in range(7):
            fi = fs.file(fo, f'file_{fi_count}')
            fi.touch()
            fi_count += 1
            fi.write(random_string)
            fi_size += fi.size()
        for k in range(11):
            foo = fo.append(f'folder_{fo_count}')
            foo.touch()
            fo_count += 1
            for ll in range(12):
                fii = fs.file(foo, f'file_{fi_count}')
                fii.touch()
                fi_count += 1
                fii.write(random_string)
                fi_size += fii.size()

    ground = Ground.settle(tmp_folder, Key('test_ground'))

    walk_all = list(ground.walk(include_files=True,
                                include_folders=True))
    assert len(walk_all) == fi_count + fo_count
    assert len(list(ground.files())) == fi_count
    assert len(list(ground.folders())) == fo_count

    assert len(ground.list(recursive=True)) == fi_count + fo_count

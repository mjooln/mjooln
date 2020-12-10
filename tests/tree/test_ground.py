import pytest
from mjooln import Key, Atom
from mjooln.tree.ground import GroundProblem, Ground, NoGround
from mjooln.tree.root import Root
from mjooln.filesystem.file import File
from mjooln.filesystem.folder import Folder
from mjooln.filesystem.filesystem import FileSystem as fs



def test_settle(tmp_folder):
    tmp_folder = str(tmp_folder)
    ground = Ground.settle(tmp_folder, 'test_ground')
    assert ground.atom.key() == 'test_ground'
    assert ground.list() == []
    assert len(list(ground.walk())) == 0
    assert len(ground.cave().list()) == 0
    ground = Ground(tmp_folder)
    assert ground.atom.key() == 'test_ground'


def test_no_ground(tmp_folder):
    with pytest.raises(NoGround):
        Ground(tmp_folder)


def test_key_mismatch(tmp_folder):
    ground = Ground.settle(tmp_folder, 'test_ground')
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
    Ground.settle(tmp_folder, 'test_ground')
    with pytest.raises(GroundProblem):
        Ground.settle(tmp_folder, 'test_ground_2')


def test_cave(tmp_folder, tmp_files):
    ground = Ground.settle(tmp_folder, 'test_ground')
    assert len(ground.list()) == len(tmp_files)
    for file in tmp_files:
        file.move(ground.cave())
    assert len(ground.list()) == 0
    assert len(ground.cave().list()) == len(tmp_files)


def test_roots(tmp_folder, tmp_files):
    ground = Ground.settle(tmp_folder, 'test_ground')
    r1 = Root.plant(ground, 'root_1')
    f1 = Folder.join(ground, 'folder_1')
    f1.create()
    r2 = Root.plant(f1, 'root_2')
    f2 = Folder.join(f1, 'folder_2')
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


def test_locate(tmp_folder):
    f1 = tmp_folder.append('f1')
    f1.touch()
    f2 = tmp_folder.append('f2')
    f2.touch()
    f4 = f2.append('f4')
    f4.touch()
    f5 = f4.append('f5')
    f5.touch()
    assert Ground.locate(tmp_folder, max_depth=0) == []
    assert Ground.locate(tmp_folder, max_depth=1) == []
    assert Ground.locate(tmp_folder, max_depth=2) == []
    g5 = Ground.settle(f5, 'dummy5')
    assert Ground.locate(tmp_folder, max_depth=0) == []
    assert Ground.locate(tmp_folder, max_depth=1) == []
    assert Ground.locate(tmp_folder, max_depth=2) == []
    assert Ground.locate(tmp_folder, max_depth=3) == [g5]
    g4 = Ground.settle(f4, 'dummy4')
    assert len(Ground.locate(tmp_folder, max_depth=0)) == 0
    assert len(Ground.locate(tmp_folder, max_depth=1)) == 0
    assert len(Ground.locate(tmp_folder, max_depth=2)) == 1
    assert len(Ground.locate(tmp_folder, max_depth=3)) == 1
    g1 = Ground.settle(f1, 'dummy1')
    assert len(Ground.locate(tmp_folder, max_depth=0)) == 1
    assert len(Ground.locate(tmp_folder, max_depth=1)) == 1
    assert len(Ground.locate(tmp_folder, max_depth=2)) == 2
    assert len(Ground.locate(tmp_folder, max_depth=3)) == 2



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

    ground = Ground.settle(tmp_folder, 'test_ground')

    walk_all = list(ground.walk(include_files=True,
                                include_folders=True))
    assert len(walk_all) == fi_count + fo_count
    assert len(list(ground.files())) == fi_count
    assert len(list(ground.folders())) == fo_count

    assert len(ground.list(recursive=True)) == fi_count + fo_count


def test_empty(tmp_folder):
    g = Ground.settle(tmp_folder, 'my_ground')
    f = g.file('test.txt')
    c = File.join(g.cave(), 'cave_file.txt')
    c.touch()
    f.touch()
    assert g.list_folders() == []
    assert len(g.list_files()) == 1
    assert len(list(g.folders())) == 0
    assert len(list(g.files())) == 1
    assert f.exists()
    g.empty(g.name())
    assert g.list_folders() == []
    assert len(g.list_files()) == 0
    assert len(list(g.folders())) == 0
    assert len(list(g.files())) == 0
    assert c.exists()
    assert not f.exists()


def test_empty_hidden(tmp_folder):
    g = Ground.settle(tmp_folder, 'my_ground')
    fi1 = g.file('.test1.txt')
    fi1.touch()
    fo = g.folder('.test_folder')
    fo.touch()
    fi2 = File.join(fo, '.test2.txt')
    fi2.touch()
    c = File.join(g.cave(), 'cave_file.txt')
    c.touch()
    assert len(g.list_folders('.*')) == 1
    assert len(g.list_files('.*')) == 1
    assert len(list(g.folders())) == 1
    assert len(list(g.files())) == 2

    g.empty(g.name())
    assert c.exists()
    assert g.list_folders('.*') == []
    assert len(g.list_files('.*')) == 0
    assert len(list(g.folders())) == 0
    assert len(list(g.files())) == 0


def test_empty_with_depth(tmp_folder):
    g = Ground.settle(tmp_folder, 'my_ground')
    fi1 = g.file('fi1.txt')
    fi1.touch()
    fo1 = g.folder('fo1')
    fo1.touch()
    fi2 = File.join(fo1, 'fi2.txt')
    fi2.touch()
    fo2 = Folder.join(fo1, 'fo2')
    fo2.touch()
    fi3 = File.join(fo2, 'fi3.txt')
    fi3.touch()
    cfi = File.join(g.cave(), 'cave_file.txt')
    cfi.touch()
    assert len(g.list_folders()) == 1
    assert len(g.list_folders(recursive=True)) == 2
    assert len(g.list_files()) == 1
    assert len(g.list_files(recursive=True)) == 3
    assert len(list(g.folders())) == 2
    assert len(list(g.files())) == 3
    g.empty(g.name())
    assert g.list_folders() == []
    assert len(g.list_files()) == 0
    assert len(list(g.folders())) == 0
    assert len(list(g.files())) == 0
    assert cfi.exists()


def test_unsettle(tmp_folder):
    g = Ground.settle(tmp_folder, 'my_ground')
    fi1 = g.file('fi1.txt')
    fi1.touch()
    fo1 = g.folder('fo1')
    fo1.touch()
    fi2 = File.join(fo1, 'fi2.txt')
    fi2.touch()
    fo2 = Folder.join(fo1, 'fo2')
    fo2.touch()
    fi3 = File.join(fo2, 'fi3.txt')
    fi3.touch()
    cfi = File.join(g.cave(), 'cave_file.txt')
    cfi.touch()
    ground_folder = g._ground_folder
    assert ground_folder.exists()
    assert len(g.list_folders()) == 1
    assert len(g.list_folders(recursive=True)) == 2
    assert len(g.list_files()) == 1
    assert len(g.list_files(recursive=True)) == 3
    assert len(list(g.folders())) == 2
    assert len(list(g.files())) == 3

    with pytest.raises(GroundProblem):
        g.unsettle()

    with pytest.raises(GroundProblem):
        g.unsettle(force=True)

    with pytest.raises(GroundProblem):
        g.unsettle(key=g.atom.key())

    g.unsettle(force=True, key=g.atom.key())
    assert not ground_folder.exists()
    assert len(fs.list_folders(ground_folder)) == 1
    assert len(fs.list_folders(ground_folder, recursive=True)) == 2
    assert len(fs.list_files(ground_folder)) == 1
    assert len(fs.list_files(ground_folder, recursive=True)) == 3
    assert len(list(fs.folders(ground_folder))) == 2
    assert len(list(fs.files(ground_folder))) == 3
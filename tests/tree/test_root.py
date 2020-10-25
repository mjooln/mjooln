import pytest
from mjooln import Root, RootError, NotRootException, ErraticWakeSleep, \
    File, Key, Atom, Identity, Zulu


def test_plant(tmp_folder):
    root = Root.plant(tmp_folder, Key('my_root'))
    assert root._key == 'my_root'
    assert root.atom.__key == 'my_root'
    file = root._file
    dic = file.read()
    atom = Atom.from_doc(dic['atom'])
    assert atom.__key == 'my_root'
    assert file.folder().name() == 'my_root'
    assert root._folder.name() == 'my_root'

    root = Root(tmp_folder.append('my_root'))
    assert root._key == 'my_root'
    assert root.atom == atom


def test_not_root(tmp_folder):
    not_a_root = tmp_folder.append('not_a_root')
    with pytest.raises(NotRootException):
        Root(not_a_root)
    not_a_root.create()
    with pytest.raises(NotRootException):
        Root(not_a_root)
    Root._get_file(not_a_root).touch()
    with pytest.raises(NotRootException):
        Root(not_a_root)

    not_a_root = tmp_folder.append('not a root')
    with pytest.raises(NotRootException):
        Root(not_a_root)
    not_a_root.create()
    with pytest.raises(NotRootException):
        Root(not_a_root)


def test_sleep_wake(tmp_folder):
    root = Root.plant(tmp_folder, Key('my_root'))
    assert root.awake()
    assert not root.asleep()
    assert root.awake()
    assert not root.asleep()
    assert root.atom
    assert root.species
    assert root.trunk

    root.sleep()
    assert not root.awake()
    assert root.asleep()
    assert root.atom is None
    assert root.species is None
    assert root.trunk is None

    root.wake()
    assert root.awake()
    assert not root.asleep()
    assert root.atom
    assert root.species
    assert root.trunk

    root.sleep()
    root.touch()
    assert root.awake()
    assert not root.asleep()
    assert root.atom
    assert root.species
    assert root.trunk

    root.touch()
    assert root.awake()
    assert not root.asleep()
    assert root.atom
    assert root.species
    assert root.trunk


def test_wake_sleep_error(tmp_folder):
    root = Root.plant(tmp_folder, Key('my_root'))
    root.touch()
    root.species = 'donald'
    with pytest.raises(ErraticWakeSleep):
        root.touch()

    root = Root.plant(tmp_folder, Key('my_root2'))
    root.touch()
    root.atom.__key = Key('donald')
    with pytest.raises(ErraticWakeSleep):
        root.touch()

    root = Root.plant(tmp_folder, Key('my_root3'))
    root.touch()
    root.atom.__zulu = Zulu()
    with pytest.raises(ErraticWakeSleep):
        root.touch()

    root = Root.plant(tmp_folder, Key('my_root4'))
    root.touch()
    root.atom.__identity = Identity()
    with pytest.raises(ErraticWakeSleep):
        root.touch()


def test_trunk(tmp_folder):
    root = Root.plant(tmp_folder, Key('my_root'))
    root.touch()
    root.trunk.test = 'trunk_test'
    root.touch()
    assert root.trunk.test == 'trunk_test'

    root = Root(tmp_folder.append('my_root'))
    assert root.trunk.test == 'trunk_test'

    root = Root.plant(tmp_folder, Key('my_root2'))
    root.touch()
    root.trunk.test = 'trunk_test'
    root.trunk.number = 34.55
    z = Zulu()
    root.trunk.__zulu = z.stub()
    root.touch()
    assert root.trunk.test == 'trunk_test'

    root = Root(tmp_folder.append('my_root2'))
    assert root.trunk.test == 'trunk_test'
    assert root.trunk.number == 34.55
    assert root.trunk.__zulu == z.stub()


def test_elf(tmp_folder):
    folder = tmp_folder.append('not_root_yet')
    folder.create()
    root = Root.elf(folder)
    assert root.atom.__key == 'not_root_yet'
    assert root.species == root.SPECIES

    folder = tmp_folder.append('not_root_yet2')
    root = Root.elf(folder)
    assert root.atom.__key == 'not_root_yet2'
    assert root.species == root.SPECIES

    folder = tmp_folder.append('not_root_yet3')
    folder.create()
    file = Root._get_file(folder)
    file.touch()
    with pytest.raises(NotRootException):
        root = Root.elf(folder)


def test_list(tmp_folder, tmp_files):
    num_files = len(tmp_files)
    root = Root.plant(tmp_folder, Key('my_root'))
    for file in tmp_files:
        file.move(root._folder)
    rfiles = root.list()
    assert len(rfiles) == num_files


def test_walk(tmp_folder, tmp_files):
    num_files = len(tmp_files)
    root = Root.plant(tmp_folder, Key('my_root'))
    for file in tmp_files:
        file.move(root._folder)
    rfiles = []
    for x in root.walk():
        rfiles.append(x)
    assert len(rfiles) == num_files

    #
    #
    # root._root.atom.key = 'other_root'
    # with pytest.raises(RootError):
    #     root.write()
    # file = root._file
    # dic = dict()
    # dic['key'] = 'other_root'
    # dic['identity'] = root._root.atom.identity
    # dic['zulu'] = root._root.atom.stub
    # dic2 = dict()
    # dic2['_root'] = dict()
    # dic2['_root']['atom'] = dic
    # dic2['_root']['species'] = 'root'
    # file.write(dic2)
    # with pytest.raises(RootError):
    #     Root.elf(folder)


def test_uproot(tmp_folder, tmp_files):
    root = Root.plant(tmp_folder, Key('my_root'))
    root.uproot()
    root = Root.plant(tmp_folder, Key('my_root'))
    for file in tmp_files:
        file.move(root._folder)
    with pytest.raises(RootError):
        root.uproot()
    with pytest.raises(RootError):
        root.uproot(with_force=True)
    with pytest.raises(RootError):
        root.uproot(with_force=True, key=root.atom.__key)
    root.uproot(with_force=True,
                key=root.atom.__key,
                identity=root.atom.__identity)
    root = Root.plant(tmp_folder, Key('my_root'))
    assert root.atom.__key == 'my_root'
    root = Root(tmp_folder.append('my_root'))
    assert root.atom.__key == 'my_root'


def test_list_roots(tmp_folder):
    root_key = [Key(f'root_{x}') for x in range(10)]
    subfolder1 = tmp_folder.append('sub1')
    subfolder1.touch()
    subfolder2 = subfolder1.append('sub2')
    subfolder2.touch()

    for root_name in root_key:
        Root.plant(tmp_folder, root_name)
        Root.plant(subfolder1, root_name)
        Root.plant(subfolder2, root_name)

    roots = Root.list_roots(tmp_folder, recursive=False)
    assert len(root_key) == len(roots)
    roots = Root.list_roots(tmp_folder, recursive=True)
    assert 3 * len(root_key) == len(roots)

    roots = Root.list_roots(subfolder1, recursive=False)
    assert len(root_key) == len(roots)
    roots = Root.list_roots(subfolder1, recursive=True)
    assert 2 * len(root_key) == len(roots)

    roots = Root.list_roots(subfolder2, recursive=False)
    assert len(root_key) == len(roots)
    roots = Root.list_roots(subfolder2, recursive=True)
    assert len(root_key) == len(roots)


def test_walk_roots(tmp_folder):
    root_key = [Key(f'root_{x}') for x in range(10)]
    subfolder1 = tmp_folder.append('sub1')
    subfolder1.touch()
    subfolder2 = subfolder1.append('sub2')
    subfolder2.touch()

    for root_name in root_key:
        Root.plant(tmp_folder, root_name)
        Root.plant(subfolder1, root_name)
        Root.plant(subfolder2, root_name)

    roots = list(Root.walk_roots(tmp_folder))
    assert 3 * len(root_key) == len(roots)

    roots = list(Root.walk_roots(subfolder1))
    assert 2 * len(root_key) == len(roots)

    roots = list(Root.walk_roots(subfolder2))
    assert len(root_key) == len(roots)

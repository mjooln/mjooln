import pytest

from mjooln.exception import FileError, FolderError, PathError
from mjooln.file import File, Folder


def test_touch(tmp_folder):
    new_folder = tmp_folder.append('new_folder')
    assert not new_folder.exists()
    with pytest.raises(PathError):
        new_folder.is_file()
    with pytest.raises(PathError):
        new_folder.is_folder()
    new_folder.touch()
    assert new_folder.exists()
    assert not new_folder.is_file()
    assert new_folder.is_folder()
    assert new_folder.name() == 'new_folder'

    new_folder.untouch()
    assert not new_folder.exists()


def test_append(tmp_folder):
    f = tmp_folder
    assert f.append('a') == str(f) + '/a'
    assert f.append('a', 'b') == str(f) + '/a/b'
    assert f.append('a', 'b', 'c') == str(f) + '/a/b/c'
    assert f.append(['a']) == str(f) + '/a'
    assert f.append(['a', 'b']) == str(f) + '/a/b'
    assert f.append(['a', 'b', 'c']) == str(f) + '/a/b/c'


def test_list(tmp_folder):
    folder = tmp_folder
    f1 = folder.append('f1')
    assert len(folder.list()) == 0
    f1.touch()
    assert len(folder.list()) == 1
    file = File.join(folder, 'dummy.txt')
    file.write('test')
    assert len(folder.list()) == 2
    assert len(folder.list('*.txt')) == 1
    f2 = folder.append('f2')
    assert len(folder.list()) == 2
    f2.create()
    assert len(folder.list()) == 3
    with pytest.raises(FolderError):
        f2.create()


def test_list_and_walk_and_disk_usage(tmp_folder, random_string):
    fi_count = 0
    fo_count = 0
    fi_size = 0
    for i in range(10):
        fo = tmp_folder.append(f'folder_{fo_count}')
        fo.touch()
        fo_count += 1
        for j in range(7):
            fi = fo.file(f'file_{fi_count}')
            fi.touch()
            fi_count += 1
            fi.write(random_string)
            fi_size += fi.size()
        for k in range(11):
            foo = fo.append(f'folder_{fo_count}')
            foo.touch()
            fo_count += 1
            for ll in range(12):
                fii = foo.file(f'file_{fi_count}')
                fii.touch()
                fi_count += 1
                fii.write(random_string)
                fi_size += fii.size()

    assert len(tmp_folder.list(recursive=True)) == fi_count + fo_count

    walk_all = list(tmp_folder.walk(include_files=True,
                                    include_folders=True))
    assert len(walk_all) == fi_count + fo_count

    assert len(list(tmp_folder.files())) == fi_count
    assert len(list(tmp_folder.folders())) == fo_count

    assert tmp_folder.disk_usage(include_folders=False,
                                 include_files=True) == fi_size


def test_remove_empty_folders(tmp_folder):
    ifi = 0
    ifo = 0
    print(80*'#')
    for ii in range(10):
        print(ii % 2)
    print(80*'#')
    for i in range(10):
        fo = tmp_folder.append(f'fo_{ifo}')
        fo.touch()
        ifo += 1
        print(f'{i} % 2 = {i % 2}')
        if i % 2 == 0:
            print(' --> is 0')
            fi = fo.file(f'{ifi}.txt')
            fi.touch()
            print(f'Made file: {fi}')
            ifi += 1
    fos = tmp_folder.list_folders()
    print(80*'#')
    print(80*'#')
    print('Before sort:')
    for fo in fos:
        print(fo)
    print(80*'#')
    fos.sort()
    print('After sort:')
    for fo in fos:
        print(fo)
    print(80*'#')
    print(80*'#')
    sufos = fos[3:5]
    for i, fo in enumerate(sufos):
        for j in range(10):
            sfo = fo.append(f'sfo_{ifo}')
            sfo.touch()
            ifo += 1
            print(f'{j} % 2 = {j % 2}')
            if j % 2 == 0:
                print(' --> is 0')
                fi = sfo.file(f'{ifi}.txt')
                fi.touch()
                print(f'Made file: {fi}')
                ifi += 1

    print(80*'#')

    assert len(list(tmp_folder.folders())) == 30
    fobefore = list(tmp_folder.folders())
    fobefore.sort()
    assert len(list(tmp_folder.files())) == 15
    fibefore = list(tmp_folder.files())
    fibefore.sort()
    print('Folder before')
    for fo in fobefore:
        print(fo)
    print('File before')
    for fi in fibefore:
        print(fi)
    tmp_folder.remove_empty_folders()
    foafter = list(tmp_folder.folders())
    # for fo in fobefore:
    #     if fo in foafter:
    #         print(f'Not deleted: {fo}')
    #         fo = Folder.glass(fo)
    #         if fo.is_empty():
    #             print(f' --> SHOULD DELETE: {fo}')
    print('Folders after:')
    foafter.sort()
    for fo in foafter:
        print(fo)
    assert len(list(tmp_folder.folders())) == 16
    assert len(list(tmp_folder.files())) == 15

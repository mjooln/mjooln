import pytest
import mjooln as mj
from mjooln import Folder, PathError, FolderError, FileSystem as fs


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


# def test_list(tmp_folder):
#     folder = tmp_folder
#     f1 = folder.append('f1')
#     assert len(folder.folders()) == 0
#     f1.touch()
#     assert len(folder.folders()) == 1
#     file = mj.File.join(folder, 'dummy.txt')
#     file.write('test')
#     assert len(folder.folders()) == 1
#     assert len(folder.list()) == 2
#     f2 = folder.append('f2')
#     assert len(folder.list()) == 2
#     f2.create()
#     assert len(folder.list()) == 3
#     with pytest.raises(mj.FolderError):
#         f2.create()



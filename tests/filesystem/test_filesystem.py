import pytest
import mjooln as mj
from mjooln.filesystem.filesystem import FileSystem as fs


# @pytest.fixture()
# def fs_structure(tmp_folder, random_string):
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

    assert fs.disk_usage(tmp_folder,
                         include_folders=False,
                         include_files=True) == fi_size

    assert len(fs.list(tmp_folder,
                       include_folders=True,
                       include_files=False,
                       recursive=True)) == fo_count
    assert len(fs.list(tmp_folder,
                       include_folders=False,
                       include_files=True,
                       recursive=True)) == fi_count
    assert len(fs.list(tmp_folder,
                       include_folders=True,
                       include_files=True,
                       recursive=True)) == fi_count + fo_count

    walk_files = list(fs.walk(tmp_folder,
                              include_files=True,
                              include_folders=False))
    assert len(walk_files) == fi_count

    walk_folders = list(fs.walk(tmp_folder,
                                include_files=False,
                                include_folders=True))
    assert len(walk_folders) == fo_count

    walk_all = list(fs.walk(tmp_folder,
                            include_files=True,
                            include_folders=True))
    assert len(walk_all) == fo_count + fi_count


# def test_list(tmp_folder, fs_structure):
#     print(tmp_folder)
#     paths = mj.FileSystem.list(tmp_folder)
#     print(paths)

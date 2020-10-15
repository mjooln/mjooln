import pytest
import mjooln as mj
from mjooln.filesystem.filesystem import FileSystem as fs


def test_list_and_walk_and_disk_usage(tmp_folder, random_string):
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

    assert len(fs.list(tmp_folder, recursive=True)) == fi_count + fo_count

    walk_all = list(fs.walk(tmp_folder,
                            include_files=True,
                            include_folders=True))
    assert len(walk_all) == fi_count + fo_count

    assert len(list(fs.files(tmp_folder))) == fi_count
    assert len(list(fs.folders(tmp_folder))) == fo_count

    assert fs.disk_usage(tmp_folder,
                         include_folders=False,
                         include_files=True) == fi_size

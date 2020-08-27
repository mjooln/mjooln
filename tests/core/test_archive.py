import pytest
import zipfile

import mjooln as mj


def test_zip_to_gz(tmp_folder, tmp_files):
    num_files = len(tmp_files)
    zip_files = []
    content = [f.read() for f in tmp_files]
    for file in tmp_files:
        zip_file = mj.File.join(tmp_folder, file.stub() + '.zip')
        with zipfile.ZipFile(zip_file, 'w') as myzip:
            myzip.write(file)

    zfs = tmp_folder.list('*.zip')
    assert len(zfs) == num_files
    for z, c in zip(zfs, content):
        zfile = mj.File(z)
        gzfile = mj.Archive.zip_to_gz(zfile)
        assert gzfile.read() == c

    gfs = tmp_folder.list('*.gz')
    assert len(gfs) == num_files

    assert tmp_folder.list('*.zip') == []

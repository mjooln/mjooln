# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
from datetime import datetime, timezone


import pytest

from mjooln import Path, Folder, File
from mjooln.core import FolderError, PathError


class TestPathCreation:
    def test_absolute_string(self, tmp_path):
        p = Path(str(tmp_path))
        assert str(p) == str(tmp_path)
        assert isinstance(p, Path)

    def test_relative_becomes_absolute(self):
        p = Path("some_relative_dir")
        assert os.path.isabs(str(p))

    def test_tilde_expansion(self):
        p = Path("~/something")
        assert not str(p).startswith("~")
        assert str(p).startswith(os.path.expanduser("~"))

    def test_existing_path_raises(self, tmp_path):
        p = Path(str(tmp_path))
        with pytest.raises(PathError, match="Already a Path"):
            Path(p)

    def test_from_string_of_existing_path(self, tmp_path):
        p1 = Path(str(tmp_path))
        p2 = Path(str(p1))
        assert p1 == p2 and p1 is not p2

    def test_from_subclass_converts(self, tmp_path):
        p = Path(Folder(str(tmp_path)))
        assert type(p) is Path
        assert p == str(tmp_path)

    def test_existing_folder_raises(self, tmp_path):
        fo = Folder(str(tmp_path))
        with pytest.raises(FolderError, match="Already a Folder"):
            Folder(fo)

    def test_no_args_gives_cwd(self):
        p = Path()
        assert str(p) == os.getcwd()

    def test_repr(self, tmp_path):
        p = Path(str(tmp_path))
        assert repr(p) == f"Path('{p}')"


class TestPathPlatform:
    def test_platform_returns_string(self):
        assert Path.platform() in ("linux", "osx", "windows")


class TestPathConversions:
    def test_as_folder(self, tmp_path):
        p = Path(str(tmp_path))
        fo = p.as_folder()
        assert isinstance(fo, Folder)
        assert str(fo) == str(p)

    def test_as_file(self, tmp_path):
        fi_path = tmp_path / "test.txt"
        fi_path.touch()
        p = Path(str(fi_path))
        fi = p.as_file()
        assert isinstance(fi, File)


class TestPathTimestamps:
    def test_modified_returns_zulu(self, tmp_path):
        fi = tmp_path / "test.txt"
        fi.write_text("hello")
        p = Path(str(fi))
        dt = p.modified()
        assert isinstance(dt, datetime)
        assert dt.tzinfo == timezone.utc

    def test_accessed_returns_zulu(self, tmp_path):
        fi = tmp_path / "test.txt"
        fi.write_text("hello")
        p = Path(str(fi))
        dt = p.accessed()
        assert isinstance(dt, datetime)
        assert dt.tzinfo == timezone.utc

    def test_created_returns_zulu(self, tmp_path):
        fi = tmp_path / "test.txt"
        fi.write_text("hello")
        p = Path(str(fi))
        dt = p.created()
        assert isinstance(dt, datetime)
        assert dt.tzinfo == timezone.utc


class TestPathSize:
    def test_size(self, tmp_path):
        fi = tmp_path / "test.txt"
        fi.write_text("hello")
        p = Path(str(fi))
        assert p.size() == 5

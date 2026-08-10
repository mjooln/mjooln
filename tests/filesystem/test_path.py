# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
from datetime import datetime, timezone


from mjooln import Path, Folder, File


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

    def test_glass_pattern(self, tmp_path):
        p1 = Path(str(tmp_path))
        p2 = Path(p1)
        assert p1 is p2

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

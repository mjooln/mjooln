# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import File, Folder
from mjooln.core import settings


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(settings, "HOME", str(home))
    yield home


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    return Folder(str(root))


@pytest.fixture
def folder(root):
    folder = root / "sensor"
    folder.create()
    return folder


@pytest.fixture
def src(tmp_path):
    """Make a source file outside the store: ``src(name, content)``."""
    inbox = tmp_path / "inbox"
    inbox.mkdir()

    def make(name: str, content: str = "") -> File:
        file = File(str(inbox / name))
        file.write(content)
        return file

    return make

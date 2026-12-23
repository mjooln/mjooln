# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln.core import settings


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Keep store registries out of the real home folder, also for
    subprocesses (MJOOLN__HOME)."""
    home = tmp_path / "mjooln home"
    home.mkdir()
    monkeypatch.setattr(settings, "HOME", str(home))
    monkeypatch.setenv("MJOOLN__HOME", str(home))
    yield home


@pytest.fixture
def work(tmp_path, monkeypatch):
    """A working folder with a space in its name, as the cwd."""
    folder = tmp_path / "work dir"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder

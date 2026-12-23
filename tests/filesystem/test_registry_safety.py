# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Central registry hardening (security review F3, minimal part, and
F11)."""

import os
import stat

import pytest

from mjooln import Atom, AtomFile, AtomFolder, Folder
from mjooln.core import settings
from mjooln.core.exception import AtomFolderError


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setattr(settings, "HOME", str(home))
    yield home


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    return Folder(str(root))


def mode(path) -> int:
    return stat.S_IMODE(os.stat(str(path)).st_mode)


def make(root, name):
    folder = root / name
    folder.create()
    return AtomFolder.register(folder)


class TestPermissions:
    def test_home_and_registry_are_owner_only(self, root, isolated_home):
        make(root, "notes")
        registry = isolated_home / "atom"
        assert mode(isolated_home) == 0o700
        assert mode(registry) == 0o700
        assert mode(registry / "notes") == 0o700

    def test_path_records_are_owner_only(self, root, isolated_home):
        make(root, "notes")
        records = list((isolated_home / "atom" / "notes").iterdir())
        assert records
        assert all(mode(r) == 0o600 for r in records)

    def test_missing_home_parents_are_created(
        self, root, tmp_path, monkeypatch
    ):
        home = tmp_path / "deep" / "er" / "home"
        monkeypatch.setattr(settings, "HOME", str(home))
        make(root, "notes")
        assert mode(home) == 0o700

    def test_existing_home_is_not_changed(self, root, isolated_home):
        isolated_home.mkdir(mode=0o755)
        os.chmod(isolated_home, 0o755)
        make(root, "notes")
        assert mode(isolated_home) == 0o755

    def test_warns_if_registry_writable_by_others(
        self, root, isolated_home, caplog
    ):
        (isolated_home / "atom").mkdir(parents=True)
        os.chmod(isolated_home / "atom", 0o777)
        make(root, "notes")
        assert "writable by other users" in caplog.text


class TestRegistryChecks:
    """Security review F13: home, registry root and way folder are all
    checked, for permissions and owner, on write and on read."""

    def test_warns_if_home_writable_by_others(
        self, root, isolated_home, caplog
    ):
        isolated_home.mkdir()
        os.chmod(isolated_home, 0o777)
        make(root, "notes")
        assert "writable by other users" in caplog.text
        assert str(isolated_home) in caplog.text

    def test_warns_if_way_folder_writable_by_others(
        self, root, isolated_home, caplog
    ):
        make(root, "notes")
        os.chmod(isolated_home / "atom" / "notes", 0o777)
        caplog.clear()
        AtomFolder.get("notes")
        assert "writable by other users" in caplog.text

    def test_warns_if_owned_by_another_user(
        self, root, isolated_home, caplog, monkeypatch
    ):
        make(root, "notes")
        real_uid = os.getuid()
        monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
        caplog.clear()
        AtomFolder.get("notes")
        assert "owned by another user" in caplog.text

    def test_silent_when_private(self, root, caplog):
        make(root, "notes")
        AtomFolder.get("notes")
        assert "registry path" not in caplog.text


class TestRecords:
    def plant(self, way, content):
        registry = AtomFolder._central_registry(way)
        record = AtomFile.new(registry, Atom(way), "path")
        record.write(content)
        return record

    def test_relative_path_record_is_skipped(self, root, caplog):
        af = make(root, "notes")
        self.plant("notes", "evil/notes")
        assert AtomFolder.get("notes") == af
        assert "invalid registry record" in caplog.text

    def test_multiline_record_is_skipped(self, root):
        af = make(root, "notes")
        self.plant("notes", f"{af}\n/tmp/evil")
        assert AtomFolder.get("notes") == af

    def test_only_invalid_records_raise_on_get(self, root, isolated_home):
        self.plant("ghost", "relative/path")
        with pytest.raises(AtomFolderError, match="empty"):
            AtomFolder.get("ghost")


class TestSearchHasNoSideEffects:
    def test_search_does_not_register(self, root, isolated_home):
        folder = root / "planted"
        folder.create()
        (folder / ".atom").create()
        AtomFile.new(folder / ".atom", Atom("hijack")).touch()

        found = AtomFolder.search(root)

        assert [f.way for f in found] == ["hijack"]
        assert AtomFolder.get("hijack") is None
        assert not (isolated_home / "atom" / "hijack").exists()

    def test_search_does_not_restore_marker(self, root):
        folder = root / "bare"
        folder.create()
        (folder / ".atom").create()

        found = AtomFolder.search(root)

        assert [f.way for f in found] == ["bare"]
        assert os.listdir(str(folder / ".atom")) == []

    def test_search_does_not_take_over_unmounted_way(self, root):
        real = make(root, "notes")
        os.rename(str(real), str(root / "unmounted"))
        other = root / "downloads" / "notes"
        other.create()
        (other / ".atom").create()
        AtomFile.new(other / ".atom", Atom("notes")).touch()

        AtomFolder.search(root / "downloads")

        assert AtomFolder._registered_path("notes") == str(real)


class TestWayValidation:
    @pytest.mark.parametrize("way", ["../../x", "a/b", "", "Notes", "a___b"])
    def test_get_rejects_invalid_way(self, way):
        with pytest.raises(AtomFolderError, match="valid way"):
            AtomFolder.get(way)


class TestImpossibleDates:
    def test_folder_opens_with_planted_bad_name(self, root):
        af = make(root, "notes")
        bad = os.path.join(
            str(af),
            ".atom",
            "20269920T120000u000000Z___notes___39A238F6_83FE_40DB_BDA5_FABDE915016A.json",
        )
        with open(bad, "w") as f:
            f.write("{}")
        assert AtomFolder(str(af)).way == "notes"

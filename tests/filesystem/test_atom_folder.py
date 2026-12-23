# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
from datetime import datetime, timezone
import shutil

import pytest

from mjooln import Atom, Folder, AtomFolder
from mjooln.core import settings
from mjooln.core.exception import AtomFolderError


def _at(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, timezone.utc)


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


class TestAtomFolderMake:
    def test_make_creates_marker(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.register(folder)
        assert isinstance(s, AtomFolder)
        assert AtomFolder.is_atom_folder(folder)
        assert s.name == "my_store"
        assert s.way == "my_store"

    def test_make_raises_if_already_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder)
        with pytest.raises(FileExistsError):
            AtomFolder.register(folder)

    def test_make_raises_if_parent_missing(self, root):
        folder = root / "missing_parent" / "my_store"
        with pytest.raises(FileNotFoundError):
            AtomFolder.register(folder)

    def test_make_raises_on_invalid_name(self, root):
        folder = root / "My-AtomFolder"
        folder.create()
        with pytest.raises(AtomFolderError):
            AtomFolder.register(folder)

    def test_make_raises_on_invalid_folder_name_suggests_way_kwarg(self, root):
        folder = root / "My-AtomFolder"
        folder.create()
        with pytest.raises(AtomFolderError, match="way="):
            AtomFolder.register(folder)

    def test_make_raises_on_invalid_explicit_way(self, root):
        folder = root / "my_store"
        folder.create()
        with pytest.raises(AtomFolderError, match="Way must only contain"):
            AtomFolder.register(folder, way="Not-A-Way")


class TestAtomFolderOpen:
    def test_open_existing_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder)

        s = AtomFolder(folder)
        assert s.name == "my_store"

    def test_open_reuses_same_atom(self, root):
        folder = root / "my_store"
        folder.create()
        s1 = AtomFolder.register(folder)
        s2 = AtomFolder(folder)
        assert s1.atom == s2.atom

    def test_open_non_store_raises(self, root):
        folder = root / "not_a_store"
        folder.create()
        with pytest.raises(AtomFolderError):
            AtomFolder(folder)

    def test_store_is_a_folder(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.register(folder)
        assert isinstance(s, Folder)
        assert s == folder

    def test_store_lists_like_folder_and_ignores_marker(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.register(folder)
        s.file("data.txt").write("hello")
        names = [f.name for f in s.list()]
        assert names == ["data.txt"]


class TestAtomFolderGetAndSearch:
    def test_get_by_way(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder)

        found = AtomFolder.get("my_store")
        assert found is not None
        assert found == folder

    def test_get_unknown_way_returns_none(self):
        assert AtomFolder.get("does_not_exist") is None

    def test_search_finds_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder)

        found = AtomFolder.search(root)
        assert len(found) == 1
        assert found[0].name == "my_store"

    def test_search_does_not_descend_into_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder)
        (folder / "sub").create()

        found = AtomFolder.search(root)
        assert len(found) == 1

    def test_ways_lists_registered_ways(self, root):
        first = root / "my_store"
        first.create()
        AtomFolder.register(first)
        second = root / "other_store"
        second.create()
        AtomFolder.register(second)

        assert AtomFolder.ways() == ["my_store", "other_store"]

    def test_ways_empty_when_no_registry(self):
        assert AtomFolder.ways() == []

    def test_get_all_returns_all_atom_folders(self, root):
        first = root / "my_store"
        first.create()
        AtomFolder.register(first)
        second = root / "other_store"
        second.create()
        AtomFolder.register(second)

        all_folders = AtomFolder.get_all()
        assert {af.way for af in all_folders} == {"my_store", "other_store"}
        assert all(isinstance(af, AtomFolder) for af in all_folders)

    def test_get_all_empty_when_no_registry(self):
        assert AtomFolder.get_all() == []


class TestAtomFolderUnmake:
    def test_unmake_deletes_marker_and_central_registry(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.register(folder)
        s.unregister()

        assert not AtomFolder.is_atom_folder(folder)
        assert AtomFolder.get("my_store") is None
        assert folder.exists()

    def test_unmake_leaves_content_and_junk_files_in_place(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.register(folder)
        s.file("data.txt").write("hello")
        folder.file(".DS_Store").write("junk")

        s.unregister()

        assert not AtomFolder.is_atom_folder(folder)
        assert folder.file("data.txt").exists()
        assert folder.file(".DS_Store").exists()


class TestAtomFolderEmpty:
    def test_empty_wipes_content_but_restores_store_status(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.register(folder)
        s.file("data.txt").write("hello")
        atom_before = s.atom

        s.empty()

        assert AtomFolder.is_atom_folder(folder)
        assert not folder.file("data.txt").exists()
        reopened = AtomFolder(folder)
        assert reopened.atom == atom_before
        assert AtomFolder.get("my_store") == folder


class TestAtomFolderCollision:
    def test_make_raises_on_way_collision(self, root, tmp_path):
        folder_a = root / "shared_name"
        folder_a.create()
        AtomFolder.register(folder_a)

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "shared_name"
        folder_b.create()

        with pytest.raises(AtomFolderError, match="shared_name"):
            AtomFolder.register(folder_b)

        # Rejected folder must not be left half-initialized as a store
        assert not AtomFolder.is_atom_folder(folder_b)

    def test_way_collision_raises(self, root, tmp_path):
        folder_a = root / "shared_name"
        folder_a.create()
        AtomFolder.register(folder_a)

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "shared_name"
        folder_b.create()
        (folder_b / AtomFolder._MARKER).create()
        # Seed folder_b's local registry with an unrelated atom so it
        # collides with folder_a's central registry entry.
        from mjooln.core import Atom

        bogus_atom = Atom("shared_name")
        (folder_b / AtomFolder._MARKER).file(f"{bogus_atom}.path").write(
            str(folder_b)
        )

        with pytest.raises(AtomFolderError):
            AtomFolder(folder_b)


class TestAtomFolderRegistryTrimming:
    def test_latest_atom_file_does_not_trim(self, root):
        from mjooln.core import Atom

        registry = root / "registry"
        registry.create()
        base_epoch = 1_600_000_000.0
        atoms = [
            Atom("shared_name", time=_at(base_epoch + i))
            for i in range(AtomFolder._MAX_REGISTRY_FILES + 3)
        ]
        for atom in atoms:
            registry.file(f"{atom}.path").write(str(root))

        latest = AtomFolder._latest_atom_file(registry)

        assert latest is not None
        assert latest.atom == atoms[-1]
        assert len(list(registry.atom_files())) == len(atoms)

    def test_trim_keeps_newest(self, root):
        from mjooln.core import Atom

        registry = root / "registry"
        registry.create()
        base_epoch = 1_600_000_000.0
        atoms = [
            Atom("shared_name", time=_at(base_epoch + i))
            for i in range(AtomFolder._MAX_REGISTRY_FILES + 3)
        ]
        for atom in atoms:
            registry.file(f"{atom}.path").write(str(root))
        registry.file(
            f"{Atom('shared_name', time=_at(base_epoch))}.toml"
        ).write("")

        AtomFolder._trim(registry, "path")

        paths = [f.atom for f in registry.atom_files() if f.extension == "path"]
        assert sorted(paths) == atoms[-AtomFolder._MAX_REGISTRY_FILES :]
        # Other extensions are not touched
        assert any(f.extension == "toml" for f in registry.atom_files())

    def test_subclass_can_change_retention(self, root):
        class KeepAll(AtomFolder):
            @classmethod
            def _prune(cls, files):
                return []

        folder = root / "my_store"
        folder.create()
        af = KeepAll.register(folder)
        for i in range(AtomFolder._MAX_REGISTRY_FILES + 3):
            af.write_config("toml", f"a = {i}\n")

        configs = [
            f for f in (folder / AtomFolder._MARKER).atom_files() if f.extension
        ]
        assert len(configs) == AtomFolder._MAX_REGISTRY_FILES + 3


class TestAtomFolderWay:
    def test_make_with_custom_way(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.register(folder, way="my_tag")

        assert af.way == "my_tag"
        assert af.atom.way == "my_tag"
        assert af.name == "my_store"

    def test_make_with_custom_way_allows_hidden_folder(self, root):
        folder = root / ".hidden_store"
        folder.create()
        af = AtomFolder.register(folder, way="my_tag")

        assert af.way == "my_tag"
        assert AtomFolder.get("my_tag") == folder

    def test_make_with_custom_way_still_validates_way(self, root):
        folder = root / "my_store"
        folder.create()
        with pytest.raises(AtomFolderError):
            AtomFolder.register(folder, way="Not-A-Way")

    def test_get_by_custom_way(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder, way="my_tag")

        found = AtomFolder.get("my_tag")
        assert found is not None
        assert found == folder
        assert AtomFolder.get("my_store") is None

    def test_custom_way_collision(self, root, tmp_path):
        folder_a = root / "store_a"
        folder_a.create()
        AtomFolder.register(folder_a, way="shared_tag")

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "store_b"
        folder_b.create()

        with pytest.raises(AtomFolderError, match="shared_tag"):
            AtomFolder.register(folder_b, way="shared_tag")

    def test_reopen_preserves_custom_way(self, root):
        folder = root / "my_store"
        folder.create()
        af1 = AtomFolder.register(folder, way="my_tag")
        af2 = AtomFolder(folder)

        assert af2.atom == af1.atom
        assert af2.way == "my_tag"


class TestAtomFolderRegistryFiles:
    def test_local_marker_is_bare_and_path_is_central(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.register(folder)

        local = list((folder / AtomFolder._MARKER).atom_files())
        central = list(AtomFolder._central_registry("my_store").atom_files())
        assert [f.extension for f in local] == [None]
        assert local[0].size() == 0
        assert [f.extension for f in central] == ["path"]
        assert central[0].read().strip() == str(folder)
        assert af.atom == local[0].atom
        assert central[0].atom.space == af.atom.space

    def test_bare_atom_files_are_ignored(self, root):
        from mjooln.core import Atom

        registry = root / "registry"
        registry.create()
        registry.file(str(Atom("my_store"))).touch()

        assert AtomFolder._latest_atom_file(registry) is None

    def test_extension_filter(self, root):
        from mjooln.core import Atom

        registry = root / "registry"
        registry.create()
        registry.file(f"{Atom('my_store')}.toml").write("a = 1")

        assert AtomFolder._latest_atom_file(registry, "path") is None
        assert AtomFolder._latest_atom_file(registry) is not None

    def test_collision_detected_by_central_path(self, root, tmp_path):
        folder_a = root / "shared_name"
        folder_a.create()
        AtomFolder.register(folder_a)
        # Same way, different folder: a second marker with no local path file
        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "shared_name"
        folder_b.create()
        (folder_b / AtomFolder._MARKER).create()

        with pytest.raises(AtomFolderError, match="collision"):
            AtomFolder(folder_b)


class TestAtomFolderOpaqueConfig:
    """A local registry file with a non-path extension is configuration."""

    @pytest.fixture
    def config_folder(self, root):
        from mjooln.core import Atom

        folder = root / "my_store"
        folder.create()
        af = AtomFolder.register(folder)
        marker = folder / AtomFolder._MARKER
        config = marker.file(f"{Atom(af.way, space=af.atom.space)}.toml")
        config.write('extension = "json"\n')
        return folder, af, config

    def test_open_keeps_config_as_identity(self, config_folder):
        folder, af, config = config_folder
        reopened = AtomFolder(folder)
        assert reopened.way == "my_store"
        assert reopened.atom.way == af.way

    def test_search_returns_config_folder_as_atom_folder(
        self, root, config_folder
    ):
        found = AtomFolder.search(root)
        assert [f.way for f in found] == ["my_store"]
        assert isinstance(found[0], AtomFolder)

    def test_empty_preserves_config_and_history(self, config_folder):
        folder, af, config = config_folder
        marker = folder / AtomFolder._MARKER
        before = {f.name: f.read() for f in marker.atom_files()}
        af.file("data.txt").write("hello")

        af.empty()

        assert not folder.file("data.txt").exists()
        after = {f.name: f.read() for f in marker.atom_files()}
        assert after == before
        assert AtomFolder(folder).way == "my_store"


class TestAtomFolderWriteConfig:
    @pytest.fixture
    def af(self, root):
        folder = root / "my_store"
        folder.create()
        return AtomFolder.register(folder)

    def test_existing_atom_folder_raises(self, af):
        with pytest.raises(AtomFolderError, match="Already an AtomFolder"):
            AtomFolder(af)

    def test_no_config_initially(self, af):
        assert af.config_file is None

    def test_write_config_creates_revision(self, af):
        before = af.atom
        regfile = af.write_config("toml", "a = 1\n")

        assert af.config_file == regfile
        assert regfile.read() == "a = 1\n"
        assert af.atom.way == before.way
        assert af.atom.space == before.space
        assert af.atom.time > before.time
        assert AtomFolder(str(af)).atom == af.atom

    def test_write_config_does_not_touch_central_registry(self, af):
        central = AtomFolder._central_registry(af.way)
        before = [f.name for f in central.atom_files()]

        af.write_config("toml", "a = 1\n")

        assert [f.name for f in central.atom_files()] == before

    def test_write_config_keeps_history_up_to_max(self, af):
        for i in range(AtomFolder._MAX_REGISTRY_FILES + 3):
            af.write_config("toml", f"a = {i}\n")

        local = list((af / AtomFolder._MARKER).atom_files())
        configs = [f for f in local if f.extension == "toml"]
        assert len(configs) == AtomFolder._MAX_REGISTRY_FILES
        # The bare identity marker is never trimmed
        assert any(f.extension is None for f in local)
        assert af.config_file is not None
        assert af.config_file.read() == (
            f"a = {AtomFolder._MAX_REGISTRY_FILES + 2}\n"
        )

    @pytest.mark.parametrize("ext", ["path", "Bad", "a.b", ""])
    def test_write_config_rejects_invalid_extension(self, af, ext):
        with pytest.raises(AtomFolderError):
            af.write_config(ext, "x")


class TestAtomFolderConfigApi:
    @pytest.fixture
    def af(self, root):
        folder = root / "my_store"
        folder.create()
        return AtomFolder.register(folder)

    def test_read_config_none_initially(self, af):
        assert af.read_config() is None
        assert af.config_files() == []

    def test_read_config_returns_latest(self, af):
        af.write_config("json", '{"a": 1}')
        af.write_config("json", '{"a": 2}')
        assert af.read_config() == '{"a": 2}'
        assert AtomFolder(str(af)).read_config() == '{"a": 2}'

    def test_latest_wins_across_extensions(self, af):
        af.write_config("toml", "a = 1\n")
        af.write_config("json", '{"a": 2}')
        assert af.config_file.extension == "json"
        assert af.read_config() == '{"a": 2}'

    def test_config_files_oldest_first(self, af):
        written = [af.write_config("json", str(i)) for i in range(3)]
        assert af.config_files() == written

    def test_config_files_excludes_marker(self, af):
        af.write_config("json", "{}")
        assert all(f.extension for f in af.config_files())

    def test_trim_counts_all_config_extensions(self, af):
        for i in range(AtomFolder._MAX_REGISTRY_FILES):
            af.write_config("toml", f"a = {i}\n")
        for i in range(3):
            af.write_config("json", str(i))

        files = af.config_files()
        assert len(files) == AtomFolder._MAX_REGISTRY_FILES
        assert [f.extension for f in files[-3:]] == ["json"] * 3
        assert af.read_config() == "2"


class TestAtomFolderMoved:
    @pytest.fixture
    def moved(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.register(folder)
        af.write_config("toml", "a = 1\n")
        new = root / "moved_store"
        os.rename(str(folder), str(new))
        return af, new

    def test_get_before_reopen_raises_with_hint(self, moved):
        with pytest.raises(AtomFolderError, match="moved"):
            AtomFolder.get("my_store")

    def test_open_at_new_path_updates_registry(self, moved):
        af, new = moved
        reopened = AtomFolder(new)

        assert reopened.atom == af.atom
        assert reopened.config_file is not None
        assert AtomFolder.get("my_store") == new

    def test_get_all_skips_stale_entry(self, moved, root):
        other = root / "other"
        other.create()
        AtomFolder.register(other)

        assert [f.way for f in AtomFolder.get_all()] == ["other"]

    def test_copy_raises(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.register(folder)
        copy = root / "my_store_copy"
        shutil.copytree(str(folder), str(copy))

        with pytest.raises(AtomFolderError, match="copy"):
            AtomFolder(copy)

    def test_make_takes_over_stale_way(self, moved, root):
        af, new = moved
        shutil.rmtree(str(new))
        folder = root / "my_store"
        folder.create()

        made = AtomFolder.register(folder)

        assert made.atom.space != af.atom.space
        assert AtomFolder.get("my_store") == folder

    def test_reads_do_not_delete(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.register(folder)
        central = AtomFolder._central_registry(af.way)
        for i in range(AtomFolder._MAX_REGISTRY_FILES + 3):
            central.file(
                f"{Atom(af.way, space=af.atom.space, time=_at(1_600_000_000.0 + i))}.path"
            ).write(str(folder))
        count = len(list(central.atom_files()))

        AtomFolder(folder)
        AtomFolder.get("my_store")

        assert len(list(central.atom_files())) == count


class TestAtomFolderRepair:
    def test_empty_marker_restored_from_name(self, root):
        folder = root / "my_store"
        folder.create()
        (folder / AtomFolder._MARKER).create()

        af = AtomFolder(folder)

        assert af.way == "my_store"

    def test_empty_marker_with_invalid_name_raises(self, root):
        folder = root / "My-Store"
        folder.create()
        (folder / AtomFolder._MARKER).create()

        with pytest.raises(AtomFolderError, match="way="):
            AtomFolder(folder)

    def test_unmake_leaves_foreign_central_entry(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.register(folder)
        central = AtomFolder._central_registry("my_store")
        central.file(f"{Atom('my_store')}.path").write("/somewhere/else")

        af.unregister()

        assert central.exists()

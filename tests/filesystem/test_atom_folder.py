# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import Folder, AtomFolder
from mjooln.core import settings
from mjooln.core.exception import AtomFolderError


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
        s = AtomFolder.make(folder)
        assert isinstance(s, AtomFolder)
        assert AtomFolder.is_atom_folder(folder)
        assert s.name == "my_store"
        assert s.way == "my_store"

    def test_make_raises_if_already_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.make(folder)
        with pytest.raises(FileExistsError):
            AtomFolder.make(folder)

    def test_make_raises_if_parent_missing(self, root):
        folder = root / "missing_parent" / "my_store"
        with pytest.raises(FileNotFoundError):
            AtomFolder.make(folder)

    def test_make_raises_on_invalid_name(self, root):
        folder = root / "My-AtomFolder"
        folder.create()
        with pytest.raises(AtomFolderError):
            AtomFolder.make(folder)

    def test_make_raises_on_invalid_folder_name_suggests_way_kwarg(self, root):
        folder = root / "My-AtomFolder"
        folder.create()
        with pytest.raises(AtomFolderError, match="way="):
            AtomFolder.make(folder)

    def test_make_raises_on_invalid_explicit_way(self, root):
        folder = root / "my_store"
        folder.create()
        with pytest.raises(AtomFolderError, match="Way must only contain"):
            AtomFolder.make(folder, way="Not-A-Way")


class TestAtomFolderOpen:
    def test_open_existing_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.make(folder)

        s = AtomFolder(folder)
        assert s.name == "my_store"

    def test_open_reuses_same_atom(self, root):
        folder = root / "my_store"
        folder.create()
        s1 = AtomFolder.make(folder)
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
        s = AtomFolder.make(folder)
        assert isinstance(s, Folder)
        assert s == Folder(folder)

    def test_store_lists_like_folder_and_ignores_marker(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.make(folder)
        s.file("data.txt").write("hello")
        names = [f.name for f in s.list()]
        assert names == ["data.txt"]


class TestAtomFolderGetAndSearch:
    def test_get_by_way(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.make(folder)

        found = AtomFolder.get("my_store")
        assert found is not None
        assert found == Folder(folder)

    def test_get_unknown_way_returns_none(self):
        assert AtomFolder.get("does_not_exist") is None

    def test_search_finds_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.make(folder)

        found = AtomFolder.search(root)
        assert len(found) == 1
        assert found[0].name == "my_store"

    def test_search_does_not_descend_into_store(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.make(folder)
        (folder / "sub").create()

        found = AtomFolder.search(root)
        assert len(found) == 1

    def test_ways_lists_registered_ways(self, root):
        first = root / "my_store"
        first.create()
        AtomFolder.make(first)
        second = root / "other_store"
        second.create()
        AtomFolder.make(second)

        assert AtomFolder.ways() == ["my_store", "other_store"]

    def test_ways_empty_when_no_registry(self):
        assert AtomFolder.ways() == []

    def test_get_all_returns_all_atom_folders(self, root):
        first = root / "my_store"
        first.create()
        AtomFolder.make(first)
        second = root / "other_store"
        second.create()
        AtomFolder.make(second)

        all_folders = AtomFolder.get_all()
        assert {af.way for af in all_folders} == {"my_store", "other_store"}
        assert all(isinstance(af, AtomFolder) for af in all_folders)

    def test_get_all_empty_when_no_registry(self):
        assert AtomFolder.get_all() == []


class TestAtomFolderUnmake:
    def test_unmake_deletes_marker_and_central_registry(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.make(folder)
        s.unmake()

        assert not AtomFolder.is_atom_folder(folder)
        assert AtomFolder.get("my_store") is None
        assert folder.exists()

    def test_unmake_leaves_content_and_junk_files_in_place(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.make(folder)
        s.file("data.txt").write("hello")
        folder.file(".DS_Store").write("junk")

        s.unmake()

        assert not AtomFolder.is_atom_folder(folder)
        assert folder.file("data.txt").exists()
        assert folder.file(".DS_Store").exists()


class TestAtomFolderEmpty:
    def test_empty_wipes_content_but_restores_store_status(self, root):
        folder = root / "my_store"
        folder.create()
        s = AtomFolder.make(folder)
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
        AtomFolder.make(folder_a)

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "shared_name"
        folder_b.create()

        with pytest.raises(AtomFolderError, match="shared_name"):
            AtomFolder.make(folder_b)

        # Rejected folder must not be left half-initialized as a store
        assert not AtomFolder.is_atom_folder(folder_b)

    def test_way_collision_raises(self, root, tmp_path):
        folder_a = root / "shared_name"
        folder_a.create()
        AtomFolder.make(folder_a)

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
    def test_latest_atom_file_trims_excess(self, root):
        from mjooln.core import Atom

        registry = root / "registry"
        registry.create()
        base_epoch = 1_600_000_000.0
        atoms = [
            Atom("shared_name", base_epoch + i)
            for i in range(AtomFolder._MAX_REGISTRY_FILES + 3)
        ]
        for atom in atoms:
            registry.file(f"{atom}.path").write(str(root))

        latest = AtomFolder._latest_atom_file(registry)

        remaining = list(registry.atom_files())
        assert len(remaining) == AtomFolder._MAX_REGISTRY_FILES
        assert latest is not None
        assert Atom(latest.stub) == atoms[-1]
        remaining_atoms = {Atom(f.stub) for f in remaining}
        for stale_atom in atoms[:3]:
            assert stale_atom not in remaining_atoms


class TestAtomFolderWay:
    def test_make_with_custom_way(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.make(folder, way="my_tag")

        assert af.way == "my_tag"
        assert af.atom.way == "my_tag"
        assert af.name == "my_store"

    def test_make_with_custom_way_allows_hidden_folder(self, root):
        folder = root / ".hidden_store"
        folder.create()
        af = AtomFolder.make(folder, way="my_tag")

        assert af.way == "my_tag"
        assert AtomFolder.get("my_tag") == folder

    def test_make_with_custom_way_still_validates_way(self, root):
        folder = root / "my_store"
        folder.create()
        with pytest.raises(AtomFolderError):
            AtomFolder.make(folder, way="Not-A-Way")

    def test_get_by_custom_way(self, root):
        folder = root / "my_store"
        folder.create()
        AtomFolder.make(folder, way="my_tag")

        found = AtomFolder.get("my_tag")
        assert found is not None
        assert found == Folder(folder)
        assert AtomFolder.get("my_store") is None

    def test_custom_way_collision(self, root, tmp_path):
        folder_a = root / "store_a"
        folder_a.create()
        AtomFolder.make(folder_a, way="shared_tag")

        other_root = Folder(str(tmp_path / "other_root"))
        other_root.create()
        folder_b = other_root / "store_b"
        folder_b.create()

        with pytest.raises(AtomFolderError, match="shared_tag"):
            AtomFolder.make(folder_b, way="shared_tag")

    def test_reopen_preserves_custom_way(self, root):
        folder = root / "my_store"
        folder.create()
        af1 = AtomFolder.make(folder, way="my_tag")
        af2 = AtomFolder(folder)

        assert af2.atom == af1.atom
        assert af2.way == "my_tag"


class TestAtomFolderRegistryFiles:
    def test_registry_files_have_path_extension(self, root):
        folder = root / "my_store"
        folder.create()
        af = AtomFolder.make(folder)

        local = list((folder / AtomFolder._MARKER).atom_files())
        central = list(AtomFolder._central_registry("my_store").atom_files())
        assert [f.extension for f in local] == ["path"]
        assert [f.extension for f in central] == ["path"]
        assert local[0].read().strip() == str(folder)
        assert central[0].name == local[0].name
        assert af.atom == local[0].atom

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
        AtomFolder.make(folder_a)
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
        af = AtomFolder.make(folder)
        marker = folder / AtomFolder._MARKER
        config = marker.file(f"{Atom(af.way, af.atom.space)}.toml")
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
        return AtomFolder.make(folder)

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
        assert AtomFolder(af).atom == af.atom

    def test_write_config_adds_central_path_file(self, af):
        af.write_config("toml", "a = 1\n")

        central = AtomFolder._latest_atom_file(
            AtomFolder._central_registry(af.way), "path"
        )
        assert central is not None
        assert central.atom == af.atom
        assert central.read().strip() == str(af)

    def test_write_config_keeps_history_up_to_max(self, af):
        for i in range(AtomFolder._MAX_REGISTRY_FILES + 3):
            af.write_config("toml", f"a = {i}\n")

        local = list((af / AtomFolder._MARKER).atom_files())
        assert len(local) <= AtomFolder._MAX_REGISTRY_FILES
        assert af.config_file is not None
        assert af.config_file.read() == (
            f"a = {AtomFolder._MAX_REGISTRY_FILES + 2}\n"
        )

    @pytest.mark.parametrize("ext", ["path", "gz", "Bad"])
    def test_write_config_rejects_invalid_extension(self, af, ext):
        with pytest.raises(AtomFolderError):
            af.write_config(ext, "x")

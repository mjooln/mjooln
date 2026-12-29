# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import AtomFile, Atom, File, Folder
from mjooln.core import AtomError, FileError


@pytest.fixture
def folder(tmp_path):
    return Folder(str(tmp_path))


class TestAtomFileValidNames:
    def test_bare_atom(self):
        a = Atom("sensor")
        fi = AtomFile(str(a))
        assert fi.atom == a
        assert fi.extension is None
        assert fi.extensions == []

    def test_hidden_bare_atom(self):
        a = Atom("sensor")
        fi = AtomFile("." + str(a))
        assert fi.atom == a
        assert fi.is_hidden
        assert fi.extension is None

    @pytest.mark.parametrize(
        "exts",
        [
            ["json"],
            ["json", "gz", "age"],
            ["gz"],
            ["age"],
            ["json", "txt"],
            ["JSON"],
            ["some__ext"],
            ["_x"],
        ],
    )
    def test_any_extensions(self, exts):
        a = Atom("sensor")
        fi = AtomFile(".".join([str(a), *exts]))
        assert fi.atom == a
        assert fi.extensions == exts
        assert fi.extension == exts[-1]

    def test_hidden_with_extensions(self):
        a = Atom("sensor")
        fi = AtomFile(f".{a}.json.gz")
        assert fi.is_hidden
        assert fi.atom == a
        assert fi.extensions == ["json", "gz"]


class TestAtomFileInvalidNames:
    @pytest.mark.parametrize(
        "name", ["not_an_atom.json", "sensor", "", ".json", "Sensor.json"]
    )
    def test_stub_not_an_atom(self, name):
        with pytest.raises(FileError):
            AtomFile(name)


class TestAtomFileMatches:
    def test_matches_agrees_with_constructor(self):
        a = Atom("sensor")
        assert AtomFile.matches(str(a))
        assert AtomFile.matches(f"{a}.json.gz.age")
        assert AtomFile.matches(f"{a}.gz")
        assert AtomFile.matches(f".{a}.anything")
        assert not AtomFile.matches("not_an_atom.json")


class TestAtomFileNew:
    def test_existing_atom_file_raises(self, folder):
        fi = AtomFile.new(folder, Atom("sensor"), "csv")
        with pytest.raises(FileError, match="Already an AtomFile"):
            AtomFile(fi)

    def test_file_converts_to_atom_file_and_back(self, folder):
        fi = AtomFile.new(folder, Atom("sensor"), "csv")
        plain = File(fi)
        assert type(plain) is File
        assert type(AtomFile(plain)) is AtomFile

    def test_new_bare(self, folder):
        a = Atom("sensor")
        fi = AtomFile.new(folder, a)
        assert isinstance(fi, AtomFile)
        assert fi.atom == a
        assert fi.extensions == []
        assert fi.folder == folder
        assert not fi.exists()

    def test_new_with_extensions_and_hidden(self, folder):
        a = Atom("sensor")
        fi = AtomFile.new(folder, a, "json", "gz", hidden=True)
        assert fi.name == f".{a}.json.gz"
        assert fi.atom == a

    def test_new_from_atom_string(self, folder):
        a = Atom("sensor")
        fi = AtomFile.new(folder, str(a), "json")
        assert fi.atom == a

    def test_new_from_way_raises(self, folder):
        with pytest.raises(AtomError, match="Not an atom"):
            AtomFile.new(folder, "sensor", "json")


class TestAtomFileMoveCopy:
    def test_move_extensions_stays_atom_file(self, folder):
        fi = AtomFile.new(folder, Atom("sensor"), "txt")
        fi.write("x")
        moved = fi.move(extensions=["md"])
        assert isinstance(moved, AtomFile)
        assert moved.atom == fi.atom
        assert moved.extensions == ["md"]

    def test_move_stub_to_other_atom(self, folder):
        fi = AtomFile.new(folder, Atom("sensor"), "txt")
        fi.write("x")
        other = Atom("other")
        moved = fi.move(stub=str(other))
        assert isinstance(moved, AtomFile)
        assert moved.atom == other

    def test_move_stub_to_non_atom_becomes_file(self, folder):
        fi = AtomFile.new(folder, Atom("sensor"), "txt")
        fi.write("x")
        moved = fi.move(stub="plain")
        assert type(moved) is File
        assert moved.name == "plain.txt"

    def test_copy_hidden(self, folder):
        fi = AtomFile.new(folder, Atom("sensor"), "txt")
        fi.write("x")
        copied = fi.copy(hidden=True)
        assert isinstance(copied, AtomFile)
        assert copied.is_hidden
        assert copied.read() == "x"
        assert fi.exists()


class TestFolderAtomFiles:
    def test_atom_files_returns_atom_files(self, folder):
        a = Atom("sensor")
        AtomFile.new(folder, a, "json").write_json({"k": "v"})
        files = list(folder.atom_files())
        assert len(files) == 1
        assert isinstance(files[0], AtomFile)
        assert files[0].atom == a

    def test_atom_files_skips_non_atom_stubs(self, folder):
        a = Atom("sensor")
        AtomFile.new(folder, a, "json").write_json({"k": "v"})
        folder.file(f"{a}.gz").write("junk")
        folder.file("not_an_atom.txt").write("junk")
        files = list(folder.atom_files())
        assert sorted(f.extensions for f in files) == [["gz"], ["json"]]

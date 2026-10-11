# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import pytest

from mjooln import AtomFile, Atom, Folder
from mjooln.core import FileError


@pytest.fixture
def folder(tmp_path):
    return Folder(str(tmp_path))


class TestAtomFileValidNames:
    def test_bare_atom(self):
        a = Atom("sensor")
        fi = AtomFile(str(a))
        assert fi.atom == a
        assert fi.extension is None
        assert fi.compression is None
        assert fi.encryption is None
        assert not fi.is_compressed
        assert not fi.is_encrypted

    def test_hidden_bare_atom(self):
        a = Atom("sensor")
        fi = AtomFile("." + str(a))
        assert fi.atom == a
        assert fi.is_hidden
        assert fi.extension is None

    def test_atom_with_data_extension(self):
        a = Atom("sensor")
        fi = AtomFile(f"{a}.json")
        assert fi.atom == a
        assert fi.extension == "json"
        assert fi.compression is None
        assert fi.encryption is None

    def test_atom_with_data_extension_and_compression(self):
        a = Atom("sensor")
        fi = AtomFile(f"{a}.json.gz")
        assert fi.extension == "json"
        assert fi.compression == "gz"
        assert fi.encryption is None
        assert fi.is_compressed

    def test_atom_with_data_extension_and_encryption(self):
        a = Atom("sensor")
        fi = AtomFile(f"{a}.json.mjc")
        assert fi.extension == "json"
        assert fi.compression is None
        assert fi.encryption == "mjc"
        assert fi.is_encrypted

    def test_atom_with_data_extension_compression_and_encryption(self):
        a = Atom("sensor")
        fi = AtomFile(f"{a}.json.gz.mjc")
        assert fi.extension == "json"
        assert fi.compression == "gz"
        assert fi.encryption == "mjc"
        assert fi.is_compressed
        assert fi.is_encrypted

    def test_strand_data_extension(self):
        a = Atom("sensor")
        fi = AtomFile(f"{a}.some_ext")
        assert fi.extension == "some_ext"


class TestAtomFileInvalidNames:
    def test_non_atom_stem(self):
        with pytest.raises(FileError):
            AtomFile("not_an_atom.json")

    def test_compression_without_data_extension(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.gz")

    def test_encryption_without_data_extension(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.mjc")

    def test_compression_and_encryption_without_data_extension(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.gz.mjc")

    def test_reserved_extension_as_data(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.gz.gz")

    def test_two_data_extensions(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.json.txt")

    def test_compression_after_encryption(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.json.mjc.gz")

    def test_uppercase_data_extension(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.JSON")

    def test_leading_underscore_data_extension(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}._txt")

    def test_double_underscore_data_extension(self):
        a = Atom("sensor")
        with pytest.raises(FileError):
            AtomFile(f"{a}.some__ext")


class TestAtomFileMatches:
    def test_matches_agrees_with_constructor(self):
        a = Atom("sensor")
        assert AtomFile.matches(str(a))
        assert AtomFile.matches(f"{a}.json.gz.mjc")
        assert not AtomFile.matches(f"{a}.gz")
        assert not AtomFile.matches("not_an_atom.json")


class TestAtomFileBuild:
    def test_build_bare(self, folder):
        a = Atom("sensor")
        fi = AtomFile.build(folder, a)
        assert fi.atom == a
        assert fi.extension is None

    def test_build_with_extensions(self, folder):
        a = Atom("sensor")
        fi = AtomFile.build(folder, a, "json", compression="gz", encrypted=True)
        assert fi.extension == "json"
        assert fi.compression == "gz"
        assert fi.encryption == "mjc"
        assert fi.folder == folder


class TestFolderAtomFiles:
    def test_atom_files_returns_atom_files(self, folder):
        a = Atom("sensor")
        AtomFile.build(folder, a, "json").write_json({"k": "v"})
        files = list(folder.atom_files())
        assert len(files) == 1
        assert isinstance(files[0], AtomFile)
        assert files[0].atom == a

    def test_atom_files_skips_near_misses(self, folder):
        a = Atom("sensor")
        AtomFile.build(folder, a, "json").write_json({"k": "v"})
        folder.file(f"{a}.gz").write("junk")
        folder.file("not_an_atom.txt").write("junk")
        files = list(folder.atom_files())
        assert len(files) == 1
        assert files[0].extension == "json"


class TestIsDataExtension:
    @pytest.mark.parametrize("ext", ["json", "some_ext", "t2"])
    def test_valid(self, ext):
        assert AtomFile.is_data_extension(ext)

    @pytest.mark.parametrize(
        "ext", ["gz", "mjc", "Json", "a.b", "_x", "x_", "1x", ""]
    )
    def test_invalid(self, ext):
        assert not AtomFile.is_data_extension(ext)

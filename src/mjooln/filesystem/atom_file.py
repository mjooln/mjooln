# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomFile: a File whose stub is an Atom."""

from mjooln.core import Atom, FileError
from mjooln.filesystem.file import File
from mjooln.filesystem.folder import Folder


class AtomFile(File):
    """A File whose stub is an Atom: ``[.]<atom>[.<extension>...]``.

    The leading dot (hidden) and the extensions are free; only the stub
    is checked. What the extensions mean is up to the user, or to an
    ``AtomStore`` through its configuration.

    By convention, an atom file without an extension has no contents (for
    example a marker). This is not enforced.

    Constructing an ``AtomFile`` from a name whose stub is not an atom
    raises ``FileError``.

    Example::

        fi = AtomFile.new("~/data", Atom("sensor"), "json")
        fi.atom                         # Atom('...___sensor___...')
        fi.move(extensions=["md"])      # still an AtomFile
    """

    def __new__(cls, *args, **kwargs) -> "AtomFile":
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]  # type: ignore[return-value]
        self = super().__new__(cls, *args, **kwargs)
        if not cls.matches(self.name):
            raise FileError(
                f"Not a valid AtomFile name (stub is not an atom): "
                f"{self.name!r}"
            )
        return self  # type: ignore[return-value]

    @staticmethod
    def _stub_of(name: str) -> str:
        return name.removeprefix(".").split(".")[0]

    @classmethod
    def matches(cls, name: str) -> bool:
        """True if the stub of file name *name* is a valid atom, without
        constructing an instance."""
        return Atom.matches(cls._stub_of(name))

    @classmethod
    def new(  # type: ignore[override]
        cls,
        folder: "Folder | str",
        atom: "Atom | str",
        *extensions: str,
        hidden: bool = False,
    ) -> "AtomFile":
        """Return the atom file ``[.]<atom>[.<ext>...]`` in *folder*.
        *atom* is an Atom or a complete atom string (see
        ``Atom.parse``). Only builds the path; nothing is created on
        disk."""
        if not isinstance(atom, Atom):
            atom = Atom.parse(atom)
        return cls(File.new(folder, str(atom), *extensions, hidden=hidden))

    @property
    def atom(self) -> Atom:
        """The Atom this file's stub is."""
        return Atom.parse(self.stub)

    def _same_kind(self, path: File) -> File:
        """A move or copy stays an AtomFile if the new stub is an atom."""
        if self.matches(path.name):
            return AtomFile(path)
        return File(path)

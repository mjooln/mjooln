# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomFolder: a Folder with a persistent identity, discoverable by way
from anywhere via a central registry."""

import os
import logging

from mjooln.core import Atom, AtomFolderError
from mjooln.core import settings
from .atom_file import AtomFile
from .folder import Folder

_logger = logging.getLogger(__name__)


class AtomFolder(Folder):
    """A Folder that carries a persistent identity (its ``atom``),
    independent of its path, and can be found by its *way* from anywhere
    via a central registry kept at ``~/.mjooln/atom/<way>``. The way is
    the atom's way and may differ from the folder's path name
    (``self.name``); it's exposed as ``self.way``.

    Example::

        af = AtomFolder.make("~/projects/my_data")
        af.file("readme.txt").write("hello")

        # ... later, from anywhere, without knowing the path:
        same_af = AtomFolder.get("my_data")
        same_af.way  # 'my_data'

    Since AtomFolder extends Folder, it behaves like one -- list(), file(),
    walk(), etc. all work directly on it, and the hidden ``.atom``
    marker folder is excluded from listings like any other hidden entry.

    Registry files are atom files with the ``path`` extension, holding the
    folder's path. A local registry file with any other extension is
    opaque configuration (e.g. an AtomStore's), and is not read as a path.
    """

    WORD = "atom"
    _MARKER = "." + WORD
    _MAX_REGISTRY_FILES = 10
    _PATH_EXTENSION = "path"

    def __init__(self, folder: Folder | str):
        self._registry = self / self._MARKER
        self._atom = self._get_atom()

    def __repr__(self):
        return f"AtomFolder('{self}')"

    @property
    def atom(self) -> Atom:
        """Atom identifying this atom folder."""
        return self._atom

    @property
    def way(self) -> str:
        """This atom folder's identity (its atom's way), which may differ
        from the folder's path name (``self.name``)."""
        return self._atom.way

    @property
    def config_file(self) -> "AtomFile | None":
        """The latest local registry file holding configuration (any
        extension but ``path``), or None if the latest revision is a
        plain path file."""
        regfile = self._latest_atom_file(self._registry)
        if regfile is None or regfile.extension == self._PATH_EXTENSION:
            return None
        return regfile

    def write_config(self, extension: str, content: str) -> "AtomFile":
        """Record a new configuration revision: a local registry file with
        the same way and space as this atom folder but a new time, and a
        matching path file in the central registry. History is kept up to
        ``_MAX_REGISTRY_FILES`` revisions. *extension* says how the
        content is to be read, and cannot be ``path``."""
        if extension == self._PATH_EXTENSION or not (
            AtomFile.is_data_extension(extension)
        ):
            raise AtomFolderError(
                f"Invalid configuration extension: {extension!r}"
            )
        atom = Atom(self._atom.way, self._atom.space)
        regfile = AtomFile.build(self._registry, atom, extension)
        regfile.write(content)
        central_registry = self._central_registry(atom.way)
        self._write_atom(central_registry, atom, str(self))
        self._latest_atom_file(self._registry)
        self._latest_atom_file(central_registry, self._PATH_EXTENSION)
        self._atom = atom
        _logger.debug(f"Wrote config revision {regfile.name} for {self}")
        return regfile

    @classmethod
    def _central_registry(cls, way: str) -> Folder:
        """The central registry folder for an atom folder way."""
        return Folder(settings.HOME) / cls.WORD / way

    @staticmethod
    def _latest_atom_file(
        folder: Folder, extension: str | None = None
    ) -> "AtomFile | None":
        """Return the most recent atom file in ``folder``, trimming any
        excess beyond ``_MAX_REGISTRY_FILES``. Only files with a data
        extension count (bare atoms carry no content), optionally
        restricted to *extension*. Returns None if there are none."""
        fis = [
            fi
            for fi in folder.atom_files()
            if fi.extension is not None
            and (extension is None or fi.extension == extension)
        ]
        if not fis:
            return None
        fis.sort()
        if len(fis) > AtomFolder._MAX_REGISTRY_FILES:
            excess = fis[: -AtomFolder._MAX_REGISTRY_FILES]
            for fi in excess:
                fi.delete()
                _logger.debug(f"Removed excess registry file: {fi.name}")
            fis = fis[-AtomFolder._MAX_REGISTRY_FILES :]
        return fis[-1]

    @staticmethod
    def _write_atom(folder: Folder, atom: Atom, path: str) -> None:
        """Write a new registry file recording atom -> path."""
        AtomFile.build(
            folder, atom, data_extension=AtomFolder._PATH_EXTENSION
        ).write(path)

    def _read_local_atom(self) -> "Atom | None":
        """Read and validate the atom from the local registry, or None
        if missing/stale. The atom's way is this atom folder's identity,
        which may differ from the folder's path name. Only a ``path``
        file is checked against this folder's path; any other extension
        is configuration and trusted as is."""
        regfile = self._latest_atom_file(self._registry)
        if regfile is None:
            return None
        if regfile.extension == self._PATH_EXTENSION:
            path = regfile.read().strip()
            if path != str(self):
                _logger.warning(
                    f"Atom folder registry file {regfile.name} has path "
                    f"{path} but atom folder is {self}."
                )
                return None
        return Atom(regfile.stub)

    def _get_atom(self) -> Atom:
        """Resolve this atom folder's atom, repairing or creating registry
        entries as needed. Raises AtomFolderError if this isn't an atom
        folder, or if the central registry belongs to a different atom
        folder (way collision)."""
        if not self._registry.exists():
            raise AtomFolderError(
                f"Not an atom folder: {self}. Use AtomFolder.make()"
            )

        atom = self._read_local_atom()
        if atom is None:
            _logger.debug(
                "No valid atom in atom folder registry. Creating new."
            )
            # Fall back to the folder's path name as the way
            atom = Atom(self.name)
            self._write_atom(self._registry, atom, str(self))

        central_registry = self._central_registry(atom.way)
        central_registry.touch()
        central_file = self._latest_atom_file(
            central_registry, self._PATH_EXTENSION
        )
        if central_file is None:
            _logger.debug(
                f"Central atom folder registry empty for {atom.way}. "
                f"Populating from atom folder registry."
            )
            self._write_atom(central_registry, atom, str(self))
        else:
            central_path = central_file.read().strip()
            if central_path != str(self):
                raise AtomFolderError(
                    f"Central atom folder registry file {central_file.name} "
                    f"has path {central_path} but atom folder is {self}. "
                    f"The way '{atom.way}' is registered to another "
                    f"folder. This may indicate a way collision. Please "
                    f"check your atom folder and central registry."
                )

        return atom

    @classmethod
    def is_atom_folder(cls, folder: Folder | str) -> bool:
        """True if *folder* has been turned into an atom folder (has an
        ``.atom`` marker), without constructing an AtomFolder."""
        return (Folder(folder) / cls._MARKER).exists()

    @classmethod
    def make(cls, folder: Folder | str, way: str | None = None) -> "AtomFolder":
        """Turn *folder* into an atom folder and return it. *way* is the
        atom folder's identity (its atom's way) and central registry key;
        it defaults to the folder's name. Supplying a custom *way* lets
        the folder's path name be anything -- e.g. a hidden folder, or one
        that doesn't itself follow way naming -- while still giving it a
        proper identity. Raises FileNotFoundError if the parent folder
        doesn't exist, FileExistsError if *folder* is already an atom
        folder, and AtomFolderError if *way* is invalid or already
        registered to a different folder."""
        folder = Folder(folder)
        if way is None:
            way = folder.name
        if not folder.parent.exists():
            raise FileNotFoundError(
                f"Parent folder does not exist: {folder.parent}"
            )
        if cls.is_atom_folder(folder):
            raise FileExistsError(f"Atom folder already exists: {folder}")
        if not Atom.is_way(way):
            if way == folder.name:
                raise AtomFolderError(
                    f"Folder name must only contain lowercase a-z, digits "
                    f"and underscores, and must not start or end with an "
                    f"underscore. Folder name is: {way!r}. Either rename "
                    f"the folder, or keep it and pass a valid `way=` "
                    f"argument instead."
                )
            raise AtomFolderError(
                f"Way must only contain lowercase a-z, digits and "
                f"underscores, and must not start or end with an "
                f"underscore. Way is: {way!r}."
            )
        existing = cls._latest_atom_file(
            cls._central_registry(way), cls._PATH_EXTENSION
        )
        if existing is not None:
            raise AtomFolderError(
                f"Atom folder way '{way}' is already registered to "
                f"another folder: {existing.read().strip()}. Choose a "
                f"different way, or remove the stale central registry "
                f"entry if that folder no longer exists."
            )
        marker = folder / cls._MARKER
        marker.create()
        cls._write_atom(marker, Atom(way), str(folder))
        return cls(folder)

    def unmake(self):
        """Strip atom folder status from this folder: removes the local
        and central registries. The folder itself, and all of its
        contents (including any other hidden files), are left untouched
        on disk."""
        self._registry.empty()
        self._registry.remove()

        central_registry = self._central_registry(self._atom.way)
        if central_registry.exists():
            central_registry.empty()
            central_registry.remove()
        else:
            _logger.warning(
                f"Central atom folder registry does not exist: {central_registry}. This may indicate a problem with your atom folder registry."
            )

    def empty(self):
        """Recursively delete all contents of the atom folder, like
        Folder.empty(), but preserve atom folder status: the local
        registry files (including any configuration) are restored
        afterward, since Folder.empty() would otherwise also wipe the
        ``.atom`` marker."""
        central_registry = self._central_registry(self._atom.way)
        central_file = self._latest_atom_file(
            central_registry, self._PATH_EXTENSION
        )
        if central_file is None or central_file.read().strip() != str(self):
            raise AtomFolderError(
                f"Cannot empty atom folder {self}: central registry entry "
                f"is missing or does not point to this atom folder. "
                f"Refusing to empty, to avoid losing the atom folder's "
                f"identity."
            )
        snapshot = {
            fi.name: fi.read(mode="rb") for fi in self._registry.atom_files()
        }
        super().empty()
        self._registry.create()
        for name, data in snapshot.items():
            self._registry.file(name).write(data, mode="wb")

    @classmethod
    def ways(cls) -> list[str]:
        """All atom folder ways currently registered in the central
        registry."""
        root = Folder(settings.HOME) / cls.WORD
        if not root.exists():
            return []
        return sorted(f.name for f in root.list_folders())

    @classmethod
    def get_all(cls) -> list["AtomFolder"]:
        """Return all registered atom folders as AtomFolder objects."""
        atom_folders = []
        for way in cls.ways():
            atom_folder = cls.get(way)
            if atom_folder is not None:
                atom_folders.append(atom_folder)
        return atom_folders

    @classmethod
    def get(cls, way: str) -> "AtomFolder | None":
        """Resolve an atom folder by way using the central registry,
        from anywhere. Returns None if none is registered under *way*."""
        central_registry = cls._central_registry(way)
        if not central_registry.exists():
            return None
        regfile = cls._latest_atom_file(central_registry, cls._PATH_EXTENSION)
        if regfile is None:
            raise AtomFolderError(
                f"Central atom folder registry is empty for way: {way}. This may indicate a problem with your atom folder registry."
            )

        folder = regfile.read().strip()
        return cls(folder)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["AtomFolder"]:
        """Find all atom folders under *root* (default: home folder).
        Does not descend into an atom folder's own contents once found."""
        if root is None:
            root = Folder.home()
        root = Folder(root)
        _logger.debug(f"Searching for atom folders in {root}")
        atom_folders = []
        for dirpath, dirnames, _ in os.walk(str(root), topdown=True):
            current = Folder(dirpath)
            if cls._MARKER in dirnames:
                atom_folders.append(cls(current))
                dirnames.clear()
            else:
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        return atom_folders

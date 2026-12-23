# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomFolder: a Folder with a persistent identity, discoverable by way
from anywhere via a central registry."""

import logging
import os
import re

from mjooln.core import Atom, AtomFolderError
from mjooln.core import settings
from .atom_file import AtomFile
from .folder import Folder

_logger = logging.getLogger(__name__)

# A configuration extension: lowercase letters and digits, optionally
# joined by single underscores (the strand grammar).
_EXTENSION_RE = re.compile(r"[a-z](?:[a-z0-9]|_[a-z0-9])*")


class AtomFolder(Folder):
    """A Folder that carries a persistent identity (its ``atom``),
    independent of its path, and can be found by its *way* from anywhere.
    The way is the atom's way and may differ from the folder's path name
    (``self.name``); it's exposed as ``self.way``.

    Example::

        af = AtomFolder.register("~/projects/my_data")
        af.file("readme.txt").write("hello")

        # ... later, from anywhere, without knowing the path:
        same_af = AtomFolder.get("my_data")
        same_af.way  # 'my_data'

    Since AtomFolder extends Folder, it behaves like one -- list(), file(),
    walk(), etc. all work directly on it, and the hidden ``.atom``
    folder is excluded from listings like any other hidden entry.

    Two places hold an atom folder's records:

    - The local ``.atom`` folder holds its identity: an empty, bare
      ``<atom>`` marker file written by ``register()``, and configuration
      revisions ``<atom>.<extension>`` with the same way and space and a
      newer time. The latest atom file there is the folder's atom.
    - The central registry, ``~/.mjooln/atom/<way>/``, holds
      ``<atom>.path`` files with the folder's path. The latest one is
      where the folder is.

    The local ``.atom`` folder is the truth. If the folder is moved, it
    is found again when opened at its new path: the central registry is
    updated as long as the old path no longer holds an atom folder with
    the same way. Old records are trimmed on write, never on read; see
    ``_prune()``.
    """

    WORD = "atom"
    _error: type[OSError] = AtomFolderError
    _MARKER = "." + WORD
    _MAX_REGISTRY_FILES = 10
    _PATH_EXTENSION = "path"

    def __init__(self, folder: Folder | str):
        self._registry = self / self._MARKER
        self._atom = self._get_atom()

    @classmethod
    def _unregistered(cls, folder: Folder | str) -> "AtomFolder":
        """Open *folder* from its local ``.atom`` only, without reading or
        writing the central registry or restoring a missing marker. Used
        by ``search()``, which must have no side effects."""
        self = cls.__new__(cls, folder)
        self._registry = self / self._MARKER
        self._atom = self._get_atom(register=False)
        return self

    def __repr__(self):
        return f"AtomFolder('{self}')"

    @property
    def atom(self) -> Atom:
        """Atom identifying this atom folder: the latest atom file in its
        ``.atom`` folder. Way and space are fixed for the folder's life;
        the time is that of the latest revision."""
        return self._atom

    @property
    def way(self) -> str:
        """This atom folder's identity (its atom's way), which may differ
        from the folder's path name (``self.name``)."""
        return self._atom.way

    @property
    def config_file(self) -> "AtomFile | None":
        """The latest configuration revision (an atom file with an
        extension in ``.atom``), or None if there is none. The latest
        time wins, whatever the extension."""
        return self._latest_atom_file(self._registry)

    def config_files(self) -> list[AtomFile]:
        """All kept configuration revisions, oldest first."""
        return self._sorted_atom_files(self._registry)

    def read_config(self) -> str | None:
        """The content of the latest configuration revision, or None if
        there is none. Its extension (``config_file.extension``) says how
        to read it."""
        config_file = self.config_file
        return None if config_file is None else config_file.read()

    def write_config(self, extension: str, content: str) -> "AtomFile":
        """Record a new configuration revision: an atom file in ``.atom``
        with this folder's way and space, a new time and *extension*,
        which says how the content is to be read. It must be lowercase
        letters and digits, optionally joined by single underscores, and
        cannot be ``path``. The new revision becomes the current
        configuration whatever the extension of earlier ones. Older
        revisions are trimmed per ``_prune()``."""
        if extension == self._PATH_EXTENSION or not (
            _EXTENSION_RE.fullmatch(extension)
        ):
            raise AtomFolderError(
                f"Invalid configuration extension: {extension!r}"
            )
        atom = Atom(self._atom.way, space=self._atom.space)
        regfile = AtomFile.new(self._registry, atom, extension)
        regfile.write(content)
        self._trim(self._registry)
        self._atom = atom
        _logger.debug(f"Wrote config revision {regfile.name} for {self}")
        return regfile

    @classmethod
    def _central_registry(cls, way: str) -> Folder:
        """The central registry folder for an atom folder way. Raises
        AtomFolderError if *way* is not a valid way."""
        if not Atom.is_way(way):
            raise AtomFolderError(f"Not a valid way: {way!r}")
        return Folder(settings.HOME) / cls.WORD / way

    @classmethod
    def _make_private(cls, folder: Folder) -> None:
        """Create the central registry *folder*, and the mjooln home and
        registry root above it, as owner-only (0o700) where they are
        missing. Existing folders are left as they are; see
        ``_check_registry``."""
        root = Folder(settings.HOME) / cls.WORD
        os.makedirs(settings.HOME, mode=0o700, exist_ok=True)
        for path in (root, folder):
            try:
                os.mkdir(path, 0o700)
            except FileExistsError:
                pass
        cls._check_registry(folder)

    @classmethod
    def _check_registry(cls, folder: Folder) -> None:
        """Warn if the mjooln home, the registry root or the registry
        *folder* of a way is writable by other users or owned by another
        user. Anyone who can write any of them can redirect
        ``AtomFolder.get()`` and ``Store.named()``. The owner check
        is skipped where the platform has no user ids."""
        getuid = getattr(os, "getuid", None)
        home = Folder(settings.HOME)
        for path in (home, home / cls.WORD, folder):
            try:
                st = os.stat(path)
            except FileNotFoundError:
                continue
            problems = []
            if st.st_mode & 0o022:
                problems.append("is writable by other users")
            if getuid is not None and st.st_uid != getuid():
                problems.append("is owned by another user")
            if problems:
                _logger.warning(
                    f"The atom folder registry path {path} "
                    f"{' and '.join(problems)}. Anyone who can write there "
                    f"can redirect AtomFolder.get() and Store.named(). "
                    f"Make it yours and use chmod 700."
                )

    @staticmethod
    def _sorted_atom_files(
        folder: Folder,
        extension: str | None = None,
        include_bare: bool = False,
    ) -> list[AtomFile]:
        """Atom files in *folder*, oldest atom first. Files with an
        extension count, optionally restricted to *extension*; bare atom
        files only if *include_bare*. Never deletes anything."""
        if not folder.exists():
            return []
        fis = []
        for fi in folder.atom_files():
            ext = fi.extension
            if ext is None:
                if include_bare:
                    fis.append(fi)
            elif extension is None or ext == extension:
                fis.append(fi)
        fis.sort(key=lambda fi: fi.atom)
        return fis

    @classmethod
    def _latest_atom_file(
        cls,
        folder: Folder,
        extension: str | None = None,
        include_bare: bool = False,
    ) -> "AtomFile | None":
        """The most recent atom file in *folder*, selected as in
        ``_sorted_atom_files``, or None if there is none."""
        fis = cls._sorted_atom_files(folder, extension, include_bare)
        return fis[-1] if fis else None

    @classmethod
    def _prune(cls, files: list[AtomFile]) -> list[AtomFile]:
        """Return which of *files* to delete. *files* are the revisions
        of one kind (config revisions in ``.atom``, or path records in the
        central registry), oldest first, including the one just
        written. The default keeps the
        newest ``_MAX_REGISTRY_FILES``. Override to change retention;
        the newest file must be kept."""
        return files[: -cls._MAX_REGISTRY_FILES]

    @classmethod
    def _trim(cls, folder: Folder, extension: str | None = None) -> None:
        """Delete old revisions in *folder*, as chosen by ``_prune()``:
        files with *extension*, or all files with an extension if None.
        Bare atom files are never trimmed. Called after each write."""
        for fi in cls._prune(cls._sorted_atom_files(folder, extension)):
            fi.delete()
            _logger.debug(f"Removed old registry file: {fi.name}")

    @classmethod
    def _local_atom(cls, folder: Folder | str) -> "Atom | None":
        """The identity atom recorded in *folder*'s ``.atom`` (its latest
        atom file, bare or not), or None if there is none. Does not
        construct an AtomFolder, so it has no side effects."""
        latest = cls._latest_atom_file(
            Folder(str(folder)) / cls._MARKER, include_bare=True
        )
        return None if latest is None else latest.atom

    @classmethod
    def _registered_path(cls, way: str) -> "str | None":
        """The path the central registry has for *way*: the newest record
        that holds a single absolute path. Other records are skipped with
        a warning. None if there is no valid record."""
        registry = cls._central_registry(way)
        cls._check_registry(registry)
        records = cls._sorted_atom_files(registry, cls._PATH_EXTENSION)
        for regfile in reversed(records):
            path = regfile.read().strip()
            if os.path.isabs(path) and not any(c in path for c in "\n\r\0"):
                return path
            _logger.warning(f"Skipping invalid registry record: {regfile}")
        return None

    @classmethod
    def _holds_way(cls, path: str, way: str) -> bool:
        """True if *path* is an atom folder whose identity has *way*."""
        if not cls.is_atom_folder(path):
            return False
        atom = cls._local_atom(path)
        return atom is not None and atom.way == way

    def _write_path(self, atom: Atom) -> None:
        """Record this folder's path in the central registry, under
        *atom*'s way and space with a new time."""
        central_registry = self._central_registry(atom.way)
        self._make_private(central_registry)
        record = AtomFile.new(
            central_registry,
            Atom(atom.way, space=atom.space),
            self._PATH_EXTENSION,
        )
        record._replace_with(lambda out: out.write(str(self).encode()))
        self._trim(central_registry, self._PATH_EXTENSION)

    def _get_atom(self, register: bool = True) -> Atom:
        """Resolve this atom folder's atom from ``.atom``, and bring the
        central registry up to date (unless *register* is False). Raises
        AtomFolderError if this isn't an atom folder, or if the way is
        registered to another atom folder that still exists."""
        if not self._registry.exists():
            raise AtomFolderError(
                f"Not an atom folder: {self}. Use AtomFolder.register()"
            )

        atom = self._local_atom(self)
        if atom is None and not register:
            if not Atom.is_way(self.name):
                raise AtomFolderError(
                    f"Atom folder {self} has an empty {self._MARKER} folder "
                    f"and its name is not a valid way."
                )
            return Atom(self.name)
        if atom is None:
            if not Atom.is_way(self.name):
                raise AtomFolderError(
                    f"Atom folder {self} has an empty {self._MARKER} folder "
                    f"and its name is not a valid way, so its identity "
                    f"cannot be restored. Use unregister() and register() with a "
                    f"`way=` argument."
                )
            _logger.warning(
                f"Atom folder {self} has an empty {self._MARKER} folder. "
                f"Restoring identity from the folder name."
            )
            atom = Atom(self.name)
            AtomFile.new(self._registry, atom).touch()

        if not register:
            return atom
        registered = self._registered_path(atom.way)
        if registered is None:
            _logger.debug(f"Registering atom folder {atom.way} at {self}")
            self._write_path(atom)
        elif registered != str(self):
            if self._holds_way(registered, atom.way):
                raise AtomFolderError(
                    f"The way '{atom.way}' is registered to the atom folder "
                    f"at {registered}, which still exists. {self} has the "
                    f"same way. This is a way collision, or a copy of the "
                    f"folder. Rename the way of one of them, or unregister one."
                )
            _logger.info(
                f"Atom folder {atom.way} was registered at {registered}, "
                f"which no longer holds it. Updating registry to {self}."
            )
            self._write_path(atom)

        return atom

    @classmethod
    def is_atom_folder(cls, folder: Folder | str) -> bool:
        """True if *folder* has been turned into an atom folder (has an
        ``.atom`` folder), without constructing an AtomFolder."""
        return (Folder(str(folder)) / cls._MARKER).exists()

    @classmethod
    def register(
        cls, folder: Folder | str, way: str | None = None
    ) -> "AtomFolder":
        """Turn *folder* into an atom folder and return it. *way* is the
        atom folder's identity (its atom's way) and central registry key;
        it defaults to the folder's name. Supplying a custom *way* lets
        the folder's path name be anything -- e.g. a hidden folder, or one
        that doesn't itself follow way naming -- while still giving it a
        proper identity. Raises FileNotFoundError if the parent folder
        doesn't exist, FileExistsError if *folder* is already an atom
        folder, and AtomFolderError if *way* is invalid or registered to
        another atom folder that still exists."""
        folder = Folder._from(folder)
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
        registered = cls._registered_path(way)
        if registered is not None and cls._holds_way(registered, way):
            raise AtomFolderError(
                f"Atom folder way '{way}' is already registered to another "
                f"folder: {registered}. Choose a different way."
            )
        folder.touch()
        marker = folder / cls._MARKER
        marker.create()
        AtomFile.new(marker, Atom(way)).touch()
        return cls(folder)

    def unregister(self):
        """Strip atom folder status from this folder: removes the local
        ``.atom`` folder, and the central registry entry if it points
        here. The folder itself, and all of its other contents, are left
        untouched on disk."""
        self._registry.empty()
        self._registry.remove()

        central_registry = self._central_registry(self._atom.way)
        registered = self._registered_path(self._atom.way)
        if registered == str(self):
            central_registry.empty()
            central_registry.remove()
        else:
            _logger.warning(
                f"Central registry for {self._atom.way} does not point to "
                f"{self} (it has {registered}). Left in place."
            )

    def empty(self):
        """Recursively delete all contents of the atom folder, like
        Folder.empty(), but preserve atom folder status: the ``.atom``
        files (identity and configuration) are restored afterward, since
        Folder.empty() would otherwise also wipe them."""
        if self._registered_path(self._atom.way) != str(self):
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
        """Return all registered atom folders as AtomFolder objects.
        Registry entries that no longer point to their atom folder are
        skipped with a warning."""
        atom_folders = []
        for way in cls.ways():
            try:
                atom_folder = cls.get(way)
            except AtomFolderError as e:
                _logger.warning(f"Skipping atom folder {way}: {e}")
                continue
            if atom_folder is not None:
                atom_folders.append(atom_folder)
        return atom_folders

    @classmethod
    def get(cls, way: str) -> "AtomFolder | None":
        """Resolve an atom folder by way using the central registry,
        from anywhere. Returns None if none is registered under *way*.
        Raises AtomFolderError if the registered path no longer holds
        the atom folder; opening it once at its new path updates the
        registry."""
        central_registry = cls._central_registry(way)
        if not central_registry.exists():
            return None
        registered = cls._registered_path(way)
        if registered is None:
            raise AtomFolderError(
                f"Central atom folder registry is empty for way: {way}. This may indicate a problem with your atom folder registry."
            )
        if not cls._holds_way(registered, way):
            raise AtomFolderError(
                f"Atom folder '{way}' is registered at {registered}, which "
                f"no longer holds it. If it was moved, open it once at its "
                f"new path to update the registry."
            )
        return cls(registered)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["AtomFolder"]:
        """Find all atom folders under *root* (default: home folder).
        Does not descend into an atom folder's own contents once found.
        Has no side effects: found folders are not registered (opening
        one with ``AtomFolder(path)`` does that)."""
        if root is None:
            root = Folder.home()
        root = Folder._from(root)
        _logger.debug(f"Searching for atom folders in {root}")
        atom_folders = []
        for dirpath, dirnames, _ in os.walk(str(root), topdown=True):
            current = Folder(dirpath)
            if cls._MARKER in dirnames:
                atom_folders.append(cls._unregistered(current))
                dirnames.clear()
            else:
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        return atom_folders

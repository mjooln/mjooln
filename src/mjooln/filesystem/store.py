# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Store: a Folder with a persistent identity, discoverable by name from
anywhere via a central registry."""

import os
import logging

from mjooln.core import Atom, StoreError
from mjooln.core import settings
from .file import File
from .folder import Folder

_logger = logging.getLogger(__name__)


class Store(Folder):
    """A Folder that carries a persistent identity (its ``atom``),
    independent of its path, and can be found by name from anywhere via a
    central registry kept at ``~/.mjooln/store/<name>``.

    Example::

        store = Store.make("~/projects/my_data")
        store.file("readme.txt").write("hello")

        # ... later, from anywhere, without knowing the path:
        same_store = Store.get("my_data")

    Since Store extends Folder, it behaves like one -- list(), file(),
    walk(), etc. all work directly on it, and the hidden ``.store``
    marker folder is excluded from listings like any other hidden entry.
    """

    WORD = "store"
    _MARKER = "." + WORD
    _MAX_REGISTRY_FILES = 10

    def __init__(self, folder: Folder | str):
        self._registry = self / self._MARKER
        self._atom = self._get_atom()

    def __repr__(self):
        return f"Store('{self}')"

    @property
    def atom(self) -> Atom:
        """Atom identifying this store."""
        return self._atom

    @classmethod
    def _central_registry(cls, name: str) -> Folder:
        """The central registry folder for a store name."""
        return Folder(settings.HOME) / cls.WORD / name

    @staticmethod
    def _latest_atom_file(folder: Folder) -> "File | None":
        """Return the most recent atom file in ``folder``, trimming any
        excess beyond ``_MAX_REGISTRY_FILES``. Returns None if empty."""
        fis = list(folder.atom_files())
        if not fis:
            return None
        fis.sort()
        if len(fis) > Store._MAX_REGISTRY_FILES:
            excess = fis[: -Store._MAX_REGISTRY_FILES]
            for fi in excess:
                fi.remove()
                _logger.debug(f"Removed excess registry file: {fi.name}")
            fis = fis[-Store._MAX_REGISTRY_FILES :]
        return fis[-1]

    @staticmethod
    def _write_atom(folder: Folder, atom: Atom, path: str) -> None:
        """Write a new registry file recording atom -> path."""
        folder.file(str(atom)).write(path)

    def _read_local_atom(self) -> "Atom | None":
        """Read and validate the atom from the local registry, or None
        if missing/stale."""
        regfile = self._latest_atom_file(self._registry)
        if regfile is None:
            return None
        path = regfile.read().strip()
        if path != str(self):
            _logger.warning(
                f"Store registry file {regfile.name} has path {path} "
                f"but store folder is {self}."
            )
            return None
        atom = Atom(regfile.stub)
        if atom.way != self.name:
            _logger.warning(
                f"Store registry file {regfile.name} has atom "
                f"{regfile.stub} but store folder is {self}."
            )
            return None
        return atom

    def _get_atom(self) -> Atom:
        """Resolve this store's atom, repairing or creating registry
        entries as needed. Raises StoreError if this isn't a store, or
        if the central registry belongs to a different store (name
        collision)."""
        if not self._registry.exists():
            raise StoreError(f"Not a store: {self}. Use Store.make()")

        atom = self._read_local_atom()
        if atom is None:
            _logger.debug("No valid atom in store registry. Creating new.")
            atom = Atom(self.name)
            self._write_atom(self._registry, atom, str(self))

        central_registry = self._central_registry(self.name)
        central_registry.touch()
        central_file = self._latest_atom_file(central_registry)
        if central_file is None:
            _logger.debug(
                f"Central store registry empty for {self.name}. "
                f"Populating from store registry."
            )
            self._write_atom(central_registry, atom, str(self))
        else:
            central_atom = Atom(central_file.stub)
            if central_atom != atom:
                raise StoreError(
                    f"Central store registry file {central_file.name} has "
                    f"atom {central_file.stub} but store atom is {atom}. "
                    f"Central registry should match store registry. "
                    f"This may indicate a store name collision. "
                    f"Please check your store and central registry."
                )

        return atom

    @classmethod
    def is_store(cls, folder: Folder | str) -> bool:
        """True if *folder* has been turned into a store (has a ``.store``
        marker), without constructing a Store."""
        return (Folder(folder) / cls._MARKER).exists()

    @classmethod
    def make(cls, folder: Folder | str) -> "Store":
        """Turn *folder* into a store and return it. Raises
        FileNotFoundError if the parent folder doesn't exist,
        FileExistsError if *folder* is already a store, and StoreError if
        the name is invalid or already registered to a different folder."""
        folder = Folder(folder)
        if not folder.parent.exists():
            raise FileNotFoundError(
                f"Parent folder does not exist: {folder.parent}"
            )
        if cls.is_store(folder):
            raise FileExistsError(f"Store already exists: {folder}")
        if not Atom._WAY_RE.fullmatch(folder.name):
            raise StoreError(
                f"Store folder name must only contain lowercase a-z, digits and underscores. Name must not start or end with underscore. Folder name is: {folder.name}"
            )
        existing = cls._latest_atom_file(cls._central_registry(folder.name))
        if existing is not None:
            raise StoreError(
                f"Store name '{folder.name}' is already registered to "
                f"another folder: {existing.read().strip()}. Choose a "
                f"different name, or remove the stale central registry "
                f"entry if that folder no longer exists."
            )
        (folder / cls._MARKER).create()
        return cls(folder)

    def unmake(self):
        """Strip store status from this folder: removes the local and
        central registries. The folder itself, and all of its contents
        (including any other hidden files), are left untouched on disk."""
        self._registry.empty()
        self._registry.remove()

        central_registry = self._central_registry(self.name)
        if central_registry.exists():
            central_registry.empty()
            central_registry.remove()
        else:
            _logger.warning(
                f"Central store registry does not exist: {central_registry}. This may indicate a problem with your store registry."
            )

    def empty(self):
        """Recursively delete all contents of the store folder, like
        Folder.empty(), but preserve store status: the store's atom is
        restored from the central registry afterward, since
        Folder.empty() would otherwise also wipe the ``.store`` marker."""
        central_registry = self._central_registry(self.name)
        central_file = self._latest_atom_file(central_registry)
        if central_file is None or Atom(central_file.stub) != self._atom:
            raise StoreError(
                f"Cannot empty store {self}: central registry entry is "
                f"missing or does not match this store's atom. Refusing "
                f"to empty, to avoid losing the store's identity."
            )
        super().empty()
        self._registry.create()
        self._write_atom(self._registry, self._atom, str(self))

    @classmethod
    def get(cls, name: str) -> "Store | None":
        """Resolve a store by name using the central registry, from
        anywhere. Returns None if no store is registered under *name*."""
        central_registry = cls._central_registry(name)
        if not central_registry.exists():
            return None
        regfile = cls._latest_atom_file(central_registry)
        if regfile is None:
            raise StoreError(
                f"Central store registry is empty for store name: {name}. This may indicate a problem with your store registry."
            )

        folder = regfile.read().strip()
        return cls(folder)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["Store"]:
        """Find all stores under *root* (default: home folder). Does not
        descend into a store's own contents once found."""
        if root is None:
            root = Folder.home()
        root = Folder(root)
        _logger.debug(f"Searching for stores in {root}")
        stores = []
        for dirpath, dirnames, _ in os.walk(str(root), topdown=True):
            current = Folder(dirpath)
            if cls._MARKER in dirnames:
                stores.append(cls(current))
                dirnames.clear()
            else:
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        return stores

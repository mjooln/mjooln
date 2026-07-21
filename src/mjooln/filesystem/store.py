import os
import logging

from mjooln.core import HOME, Atom
from .folder import Folder
from .file import File

_logger = logging.getLogger(__name__)


def _registry_dir() -> Folder:
    d = Folder(HOME) / ".stores"
    d.touch()
    return d


class Store:

    _MARKER = ".store"

    def __init__(self, folder: Folder | str):
        self._folder = Folder(folder)
        if not (self._folder / self._MARKER).exists():
            raise ValueError(f"Not a store: {self._folder}. Use Store.tag()")

    @property
    def name(self) -> str:
        return self._folder.name

    @classmethod
    def is_store(cls, folder: Folder | str) -> bool:
        return (Folder(folder) / cls._MARKER).exists()

    @classmethod
    def tag(cls, folder: Folder | str) -> "Store":
        folder = Folder(folder)
        if not folder.exists():
            raise FileNotFoundError(f"Folder does not exist: {folder}")
        marker = folder / cls._MARKER
        marker.touch()
        reg = _registry_dir()
        tmp = reg.file(folder.name + ".tmp")
        tmp.write_text(str(folder))
        os.replace(str(tmp), str(reg.file(folder.name)))
        return cls(folder)

    def untag(self) -> None:
        marker = self._folder / self._MARKER
        if list(os.scandir(str(marker))):
            raise ValueError(
                f"Store marker has content. Clear it first."
            )
        marker.remove()
        entry = _registry_dir().file(self.name)
        if entry.exists():
            entry.delete()

    @classmethod
    def get(cls, name: str) -> "Store | None":
        entry = _registry_dir().file(name)
        if not entry.exists():
            return None
        path = entry.read_text().strip()
        folder = Folder(path)
        if not cls.is_store(folder):
            entry.delete()
            return None
        return cls(folder)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["Store"]:
        if root is None:
            root = Folder.home()
        root = Folder(root)
        stores = []
        for dirpath, dirnames, _ in os.walk(str(root), topdown=True):
            current = Folder(dirpath)
            if cls._MARKER in dirnames:
                stores.append(cls(current))
                dirnames.clear()
            else:
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        return stores

    def folder(self, atom: Atom) -> Folder:
        return self._folder / atom.key.split("__")

    def file(self, atom: Atom, extension: str) -> File:
        return self.folder(atom).file(str(atom) + "." + extension)

import logging

from mjooln.filesystem import File, Folder
from mjooln.primitives import Way
from mjooln.atom import Atom, Atoms

_logger = logging.getLogger(__name__)


class Fiber:
    def __init__(
        self, folder: Folder | str, atom: Atom | str, extension: str
    ) -> None:
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)

        self._atom: Atom = atom
        self._file: File = Folder(folder).file(str(atom) + "." + extension)
        _logger.debug(
            f"Created Fiber: atom={self._atom}, path={self._file}"
        )

    @property
    def atom(self) -> Atom:
        return self._atom

    @property
    def file(self) -> File:
        return self._file

    @classmethod
    def find(
        cls, folder: Folder | str, way: Way | str, extension: str | None = None
    ) -> list["Fiber"]:
        folder = Folder(folder)
        way = Way(way)

        pattern = f"*{way}*.{extension}" if extension else f"*{way}*"
        _logger.debug(f"Searching for fibers in {folder} with pattern {pattern}")

        files = folder.list_files(pattern)
        atoms = Atoms([Atom.from_seed(f.stem) for f in files])
        _logger.debug(f"Found {len(atoms)} atoms matching way={way}")

        if not atoms:
            _logger.info(f"No fibers found for way={way} in {folder}")
            return None

        selected = max(atoms)
        _logger.debug(f"Selected fiber with atom={selected} (max of {len(atoms)})")
        return cls(folder, selected, extension)

import logging

from mjooln.core import MjoolnException, AtomError
from mjooln.core.exception import TrunkError
from mjooln.core.settings import HOME
from mjooln.core.toml import Toml
from mjooln.filesystem import Folder, File
from mjooln.primitives import Atom, Zulu, Way, Strand
from mjooln.trunk.fiber import Fiber


_logger = logging.getLogger(__name__)

# Reserved strand prefix for all trunk atoms

_STRAND = Strand("t_r_u_n_k")
_SETTINGS_FOLDER = ".trunk"
_REGISTRY = Folder(HOME) / "trunks"
_REGISTRY.touch()
_DEFAULT_STRUCTURE = ["year", "month", "day", "strands"]


class Trunk:
    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @classmethod
    def is_trunk(cls, folder: Folder | str) -> bool:
        """Check if a trunk exists at the given folder path."""
        return Folder(folder).append(_SETTINGS_FOLDER).exists()
    
    @classmethod
    def get(cls, strand: Strand | str) -> "Trunk":
        """Get the trunk for the given strand, or None if not found."""
        fiber = Fiber.find(_REGISTRY, Way(_STRAND, Strand(strand)), "toml")
        if not fiber:
            return None
        return cls(fiber.file.folder.parent)
    
    @classmethod
    def search(cls, folder: Folder | str = Folder.home()) -> list["Trunk"]:
        """Search for trunks under the given folder path. Default is the user's home folder."""
        folder = Folder(folder)
        trunks = []
        for fo in folder.walk(
            include_folders=True,
            include_files=False,
            include_hidden=True,
            include_visible=False,
        ):
            if cls.is_trunk(fo):
                try:
                    trunks.append(cls(fo))
                except TrunkError as e:
                    _logger.warning(f"Skipping invalid trunk at {fo}: {e}")
        return trunks

    @classmethod
    def create(
        cls,
        strand: Strand | str,
        folder: Folder | str,
        structure: list[str] | None = None,
    ) -> "Trunk":
        root = Folder(folder) / strand
        root.touch()

        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")

        fiber = Fiber(
            atom=Atom(Way(_STRAND, Strand(strand))),
            folder=root / _SETTINGS_FOLDER,
            extension="toml",
        )
        fiber.file.folder.touch()
        Toml.write(
            fiber.file,
            {
                "trunk": {
                    "strand": strand,
                    "atom": str(fiber.atom),
                    "structure": structure or _DEFAULT_STRUCTURE,
                }
            },
        )

        fiber.file.copy(_REGISTRY)

    def __init__(self, folder: Folder | str):
        folder = Folder(folder)
        if not self.is_trunk(folder):
            raise TrunkError(
                f"No trunk found at: {folder}. "
                f"Use Trunk.create() to initialise a new trunk."
            )
        self._root = folder
        self._strand = Strand(folder.name)
        self._way = Way(_STRAND, self._strand)
        self._fiber = Fiber.find(folder / _SETTINGS_FOLDER, self._way, "toml")
        settings = Toml.read(self._fiber.file)
        self._atom = Atom.from_seed(settings["trunk"]["atom"])
        self._structure = settings["trunk"]["structure"]
        if not self._strand == self._atom.way.second:
            raise TrunkError(
                f"Strand mismatch: {self._strand} != {self._atom.way.second}"
            )

    @property
    def root(self) -> Folder:
        return self._root

    @property
    def strand(self) -> Strand:
        return self._strand

    @property
    def way(self) -> Way:
        return self._way

    @property
    def atom(self) -> Atom:
        return self._atom

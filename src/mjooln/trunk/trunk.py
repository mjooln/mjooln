import logging

from mjooln.core import HOME, Toml, TrunkError
from mjooln.filesystem import Folder
from mjooln.filesystem.file import File
from mjooln.primitives import Way, Strand
from mjooln.atom import Atom

from mjooln.trunk.fiber import Fiber


_logger = logging.getLogger(__name__)

# Reserved strand prefix for all trunk atoms

_TRUNK = Strand("t_r_u_n_k")
_TRUNK_FOLDER_NAME = ".trunk"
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
        return Folder(folder).append(_TRUNK_FOLDER_NAME).exists()

    @classmethod
    def get(cls, strand: Strand | str) -> "Trunk":
        """Get the trunk for the given strand, or None if not found."""
        fiber = Fiber.find(_REGISTRY, Way(_TRUNK, Strand(strand)), "toml")
        if not fiber:
            return None
        return cls.from_fiber(fiber)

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
        extension: str,
        structure: list[str] | None = None,
    ) -> "Trunk":
        root = Folder(folder) / strand
        root.touch()

        if "." in extension:
            raise TrunkError(f"Invalid extension: {extension}. Extension should not include a dot.")

        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")

        fiber = Fiber(
            atom=Atom(Way(_TRUNK, Strand(strand))),
            folder=root / _TRUNK_FOLDER_NAME,
            extension="toml",
        )
        fiber.file.folder.touch()
        Toml.write(
            fiber.file,
            {
                "trunk": {
                    "strand": strand,
                    "atom": str(fiber.atom),
                    "root": str(root),
                    "structure": structure or _DEFAULT_STRUCTURE,
                    "extension": extension,
                }
            },
        )

        fiber.file.copy(_REGISTRY)

    @classmethod
    def from_fiber(cls, fiber: Fiber) -> "Trunk":
        """Create a trunk from the given fiber. The fiber's atom must have a way with the reserved trunk strand prefix."""
        if not fiber.atom.way.first == _TRUNK:
            raise TrunkError(
                f"Invalid fiber atom way: {fiber.atom.way}. Expected first strand to be '{_TRUNK}'"
            )
        settings = Toml.read(fiber.file)
        return cls(settings["trunk"]["root"])

    def __init__(self, folder: Folder | str):
        folder = Folder(folder)
        if not self.is_trunk(folder):
            raise TrunkError(
                f"No trunk found at: {folder}. "
                f"Use Trunk.create() to initialise a new trunk."
            )
        self._root = folder
        self._strand = Strand(folder.name)
        self._way = Way(_TRUNK, self._strand)
        self._fiber = Fiber.find(folder / _TRUNK_FOLDER_NAME, self._way, "toml")
        settings = Toml.read(self._fiber.file)
        self._atom = Atom.from_seed(settings["trunk"]["atom"])
        self._structure = settings["trunk"]["structure"]
        self._extension = settings["trunk"]["extension"]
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

    def __repr__(self) -> str:
        return f"Trunk('{self._root}')"
    
    # ------------------------------------------------------------------
    # File add and get

    def branch(self, atom: Atom | str) -> Folder:
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)

        return self._root / atom.segments(self._structure)
    
    def fibre(self, atom: Atom | str) -> Fiber:
        """Get the fiber for the given atom, or None if not found."""
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)
        if atom.way.first == _TRUNK:
            raise TrunkError(f"Invalid atom way: {atom.way}. First strand cannot be '{_TRUNK}' as it is reserved for trunk atoms.")
        
        fiber = Fiber(self.branch(atom), atom, self._extension)
        return fiber

    def add(self, file: File|str, way: Way|str|None=None, delete_original:bool=True) -> Fiber:
        file = File(file)
        if Atom.is_seed(file.stub()):
            raise TrunkError(f"File name {file.stub()} is an Atom seed, which is reserved for trunk fibers. Please rename the file.")
        
        if not file.extension == self._extension:
            raise TrunkError(f"Invalid file extension: {file.extension}. Expected: {self._extension}")
        
        if way is None and Way.matches(file.stub()):
            atom = Atom(Way(file.stub()))
            fibre = Fiber(self._root, atom, self._extension)
        elif way is not None:
            way = Way(way)
            atom = Atom(way)
            fibre = Fiber(self._root, atom, self._extension)
        else:
            raise TrunkError(f"Cannot determine atom way for file: {file}. Please provide a valid way or ensure the file name (without extension) is a valid way.")

        if delete_original:
            file.move(fibre.file)
        else:
            file.copy(fibre.file)
        return fibre
    
    def get(self, atom: Atom | str) -> File:
        """Get the file for the given atom, or None if not found."""
        fiber = self.fibre(atom)
        if fiber.file.exists():
            return fiber.file
        return None


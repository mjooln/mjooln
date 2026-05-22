import logging

from mjooln.core import HOME, Toml, TrunkError
from mjooln.filesystem import Folder, File
from mjooln.primitives import Way, Strand
from mjooln.atom import Atom, Atoms


_logger = logging.getLogger(__name__)

_TRUNK = Strand("t_r_u_n_k")
_TRUNK_FOLDER_NAME = ".trunk"
_DEFAULT_STRUCTURE = ["year", "month", "day", "strands"]


def _find_latest(
    folder: Folder, way: Way, extension: str
) -> File | None:
    """Return the file with the highest Atom for *way* in *folder*."""
    files = folder.list_files(f"*{way}*.{extension}")
    if not files:
        return None
    atoms = Atoms([Atom.from_seed(f.stem) for f in files])
    if not atoms:
        return None
    atom = max(atoms)
    return folder.file(f"{atom}.{extension}")


class Trunk:
    _registry: Folder | None = None

    @classmethod
    def _get_registry(cls) -> Folder:
        if cls._registry is None:
            cls._registry = Folder(HOME) / "trunks"
            cls._registry.touch()
        return cls._registry

    # ------------------------------------------------------------------
    # Construction

    @classmethod
    def is_trunk(cls, folder: Folder | str) -> bool:
        """Return True if *folder* contains a trunk."""
        return Folder(folder).append(_TRUNK_FOLDER_NAME).exists()

    @classmethod
    def get(cls, strand: Strand | str) -> "Trunk | None":
        """Get the trunk for *strand* from the registry, or None."""
        registry = cls._get_registry()
        way = Way(_TRUNK, Strand(strand))
        settings_file = _find_latest(registry, way, "toml")
        if not settings_file:
            return None
        settings = Toml.read(settings_file)
        return cls(settings["trunk"]["root"])

    @classmethod
    def search(
        cls, folder: Folder | str = Folder.home()
    ) -> list["Trunk"]:
        """Search for trunks under *folder* (default: home)."""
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
                    _logger.warning(
                        f"Skipping invalid trunk at {fo}: {e}"
                    )
        return trunks

    @classmethod
    def create(
        cls,
        strand: Strand | str,
        folder: Folder | str,
        extension: str,
        structure: list[str] | None = None,
    ) -> "Trunk":
        """Create a new trunk and return it."""
        strand = Strand(strand)
        root = Folder(folder) / strand
        root.touch()

        if "." in extension:
            raise TrunkError(
                f"Invalid extension {extension!r}: do not include a dot."
            )
        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")

        atom = Atom(Way(_TRUNK, strand))
        settings_folder = root / _TRUNK_FOLDER_NAME
        settings_folder.touch()
        settings_file = settings_folder.file(f"{atom}.toml")
        Toml.write(
            settings_file,
            {
                "trunk": {
                    "strand": str(strand),
                    "atom": str(atom),
                    "root": str(root),
                    "structure": structure or _DEFAULT_STRUCTURE,
                    "extension": extension,
                }
            },
        )
        settings_file.copy(cls._get_registry())
        _logger.info(f"Created trunk '{strand}' at {root}")
        return cls(root)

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

        settings_folder = folder / _TRUNK_FOLDER_NAME
        settings_file = _find_latest(settings_folder, self._way, "toml")
        if settings_file is None:
            raise TrunkError(
                f"No settings file found in {settings_folder}"
            )

        settings = Toml.read(settings_file)
        self._atom = Atom.from_seed(settings["trunk"]["atom"])
        self._structure = settings["trunk"]["structure"]
        self._extension = settings["trunk"]["extension"]

        if self._strand != self._atom.way.second:
            raise TrunkError(
                f"Strand mismatch: "
                f"{self._strand} != {self._atom.way.second}"
            )
        _logger.debug(f"Loaded trunk '{self._strand}' from {self._root}")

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
    # Navigation

    def branch(self, atom: Atom | str) -> Folder:
        """Return the Folder where *atom* lives within this trunk."""
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)
        return self._root / atom.segments(self._structure)

    def twig(self, atom: Atom | str) -> str:
        """Return the relative path of *atom*'s folder within this trunk."""
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)
        return self.branch(atom) - self._root

    def leaf(self, atom: Atom | str) -> File:
        """Return the File for *atom*. May not exist yet."""
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)
        if atom.way.first == _TRUNK:
            raise TrunkError(
                f"Reserved prefix '{_TRUNK}' cannot be used for leaves."
            )
        return self.branch(atom).file(f"{atom}.{self._extension}")

    def latest(self, way: Way | str) -> File | None:
        """Return the leaf with the highest Atom for *way*, or None."""
        way = Way(way)
        files = self._root.list_files(
            f"*{way}*.{self._extension}", recursive=True
        )
        if not files:
            return None
        atoms = Atoms([Atom.from_seed(f.stem) for f in files])
        if not atoms:
            return None
        return self.leaf(max(atoms))

    # ------------------------------------------------------------------
    # Ingestion

    def add(
        self,
        file: File | str,
        way: Way | str | None = None,
        delete_original: bool = True,
    ) -> File:
        """Add *file* to the trunk and return the new leaf File."""
        file = File(file)

        if Atom.is_seed(file.stub()):
            raise TrunkError(
                f"File name '{file.stub()}' is already an Atom seed."
            )
        if file.extension != self._extension:
            raise TrunkError(
                f"Extension mismatch: got '{file.extension}', "
                f"expected '{self._extension}'."
            )
        if way is None and Way.matches(file.stub()):
            atom = Atom(Way(file.stub()))
        elif way is not None:
            atom = Atom(Way(way))
        else:
            raise TrunkError(
                f"Cannot determine way for '{file}'. "
                f"Provide 'way' or use a way-formatted filename."
            )

        target = self.leaf(atom)
        target.folder.touch()
        if delete_original:
            file.move(target)
        else:
            file.copy(target)
        _logger.debug(f"Added '{file.name}' as leaf {atom}")
        return target


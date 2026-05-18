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

TRUNK = Strand("t_r_u_n_k")
SETTINGS_FOLDER = ".trunk"
REGISTRY = Folder(HOME) / "trunks"
REGISTRY.touch()

class Trunk:


    DEFAULT_STRUCTURE = ["year", "month", "day", "strand1", "strand2"]

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @classmethod
    def is_trunk(cls, folder: Folder | str) -> bool:
        """Check if a trunk exists at the given folder path."""
        return Folder(folder).append(SETTINGS_FOLDER).exists()
    
    @classmethod
    def search(cls, folder: Folder | str) -> list["Trunk"]:
        """Search for trunks under the given folder path."""
        folder = Folder(folder)
        trunks = []
        for fo in folder.walk(include_folders=True, include_files=False,
                              include_hidden=True):
             if cls.is_trunk(fo):
                try:
                    trunks.append(cls(fo))
                except TrunkError as e:
                    _logger.warning(f"Skipping invalid trunk at {fo}: {e}")
        for sub in folder.list_folders():
            if cls.is_trunk(sub):
                try:
                    trunks.append(cls(sub))
                except TrunkError as e:
                    _logger.warning(f"Skipping invalid trunk at {sub}: {e}")
        return trunks

    @classmethod
    def create(
        cls,
        strand: Strand|str,
        folder: Folder | str,
        structure: list[str] | None = None,
    ) -> "Trunk":
        root = Folder(folder) / strand
        root.touch()

        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")
        
        fiber = Fiber(
            atom=Atom(Way(TRUNK, Strand(strand))),
            folder=root / SETTINGS_FOLDER,
            extension="toml",
        )
        fiber.file.folder.touch()
        Toml.write(fiber.file, {
            "trunk": {
                "strand": strand,
                "atom": str(fiber.atom),
                "structure": structure or cls.DEFAULT_STRUCTURE,
            }
        })

        fiber.file.copy(REGISTRY)

    def __init__(self, folder: Folder | str):
        folder = Folder(folder)
        if not self.is_trunk(folder):
            raise TrunkError(
                f"No trunk found at: {folder}. "
                f"Use Trunk.create() to initialise a new trunk."
            )
        self._root = folder
        self._strand = Strand(folder.name)
        self._way = Way(TRUNK, self._strand)
        self._fiber = Fiber.find(folder / SETTINGS_FOLDER, self._way, "toml")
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
    


    # def __init__(self, folder: Folder | str):
    #     folder = Folder(folder)
    #     if not self.is_trunk(folder):
    #         raise TrunkError(
    #             f"No trunk found at: {folder}. "
    #             f"Use Trunk.create() to initialise a new trunk."
    #         )
    #     self._root = folder
    #     settings = Toml.read(folder / )
    #     settings = self._read_settings()
    #     trunk_cfg = settings["trunk"]
    #     self._name: str = trunk_cfg["name"]
    #     self._atom: Atom = Atom.from_seed(trunk_cfg["atom"])
    #     self._structure: list[str] = trunk_cfg["structure"]
    #     self._extension: str = trunk_cfg.get("extension", DEFAULT_EXTENSION)
    #     # Pre-expand "strands" → ["strand1", …, "strandN"] for uniform single-level walking
    #     strand_count = trunk_cfg.get("strand_count")
    #     self._effective_structure: list[str] = self._expand_strands(self._structure, strand_count)

 
    # # ------------------------------------------------------------------
    # # Properties
    # # ------------------------------------------------------------------

    # @property
    # def root(self) -> Folder:
    #     return self._root

    # @property
    # def name(self) -> str:
    #     return self._name

    # @property
    # def atom(self) -> Atom:
    #     return self._atom

    # @property
    # def structure(self) -> list[str]:
    #     return list(self._structure)

    # @property
    # def extension(self) -> str:
    #     return self._extension

    # def __repr__(self) -> str:
    #     return f"Trunk('{self._name}', root='{self._root}')"

    # # ------------------------------------------------------------------
    # # Core operations
    # # ------------------------------------------------------------------

    # def folder_for(self, atom: Atom) -> Folder:
    #     """Resolve the subfolder path for an atom (does not create it)."""
    #     return self._root.append(self._segments(atom))

    # def path_for(self, atom: Atom, extension: str | None = None) -> File:
    #     """Resolve the full file path for an atom (does not create it)."""
    #     ext = extension or self._extension
    #     folder = self.folder_for(atom)
    #     return folder.file(str(atom) + ext)

    # def store(self, atom: Atom, data, extension: str | None = None) -> File:
    #     """Write data to the correct subfolder, creating folders as needed."""
    #     file = self.path_for(atom, extension)
    #     file.folder.touch()
    #     file.write(data)
    #     return file

    # def read(self, atom: Atom, extension: str | None = None):
    #     """Read data from the file for this atom."""
    #     return self.path_for(atom, extension).read()

    # def exists(self, atom: Atom, extension: str | None = None) -> bool:
    #     """Check if a file exists for this atom."""
    #     return self.path_for(atom, extension).exists()

    # def since(self, zulu: Zulu, extension: str | None = None) -> list[File]:
    #     """Return files for atoms with zulu >= given timestamp.

    #     Time-based structure parts (year, month, day, hour) allow folder-level
    #     pruning. Strand parts walk all subfolders at that level.
    #     """
    #     ext = extension or self._extension
    #     results: list[File] = []
    #     self._walk_since(self._root, self._effective_structure, zulu, ext, results, on_boundary=True)
    #     return sorted(results)

    # def delete(self, confirm: str) -> None:
    #     """Permanently delete the trunk and all its contents.

    #     Pass the trunk name as ``confirm`` to proceed.
    #     """
    #     if confirm != self._name:
    #         raise TrunkError(
    #             f"Confirmation mismatch. Pass trunk name '{self._name}' to confirm deletion."
    #         )
    #     import shutil
    #     shutil.rmtree(str(self._root))
    #     _logger.info(f"Trunk '{self._name}' deleted from: {self._root}")

    # # ------------------------------------------------------------------
    # # Internal helpers
    # # ------------------------------------------------------------------

    # def _read_settings(self) -> dict:
    #     settings_file = Folder(self._root / SETTINGS_FOLDER).file(SETTINGS_FILE)
    #     with open(str(settings_file), "rb") as f:
    #         return tomllib.load(f)

    # def _segments(self, atom: Atom) -> list[str]:
    #     """Map this trunk's structure onto an atom, returning one folder name per part.

    #     Delegates to ``atom.segments()``, which handles all part types including
    #     ``strands`` expansion and all time parts. Wraps AtomError as TrunkError.
    #     """
    #     try:
    #         return atom.segments(self._structure)
    #     except AtomError as e:
    #         raise TrunkError(str(e)) from e

    # def _walk_since(
    #     self,
    #     folder: Folder,
    #     remaining: list[str],
    #     zulu: Zulu,
    #     extension: str,
    #     results: list[File],
    #     on_boundary: bool,
    # ) -> None:
    #     if not folder.exists():
    #         return

    #     if not remaining:
    #         for item in folder.list(pattern=f"*{extension}", folders=False):
    #             if Atom.seed_in(item.name):
    #                 atom = Atom.find_seed(item.name)
    #                 if atom.zulu >= zulu:
    #                     results.append(item)
    #         return

    #     part = remaining[0]
    #     rest = remaining[1:]

    #     if _STRAND_N_RE.match(part):
    #         # Strand parts cannot be pruned by time — walk all subfolders
    #         for sub in folder.list_folders():
    #             self._walk_since(sub, rest, zulu, extension, results, on_boundary)
    #     else:
    #         # Time parts: prune by threshold when on the boundary
    #         threshold = self._time_threshold(part, zulu) if on_boundary else None
    #         for sub in folder.list_folders():
    #             if threshold is None or sub.name >= threshold:
    #                 child_on_boundary = on_boundary and sub.name == threshold
    #                 self._walk_since(sub, rest, zulu, extension, results, child_on_boundary)

    # @staticmethod
    # def _time_threshold(part: str, zulu: Zulu) -> str:
    #     return {
    #         PART_YEAR: zulu.str.year,
    #         PART_MONTH: zulu.str.month,
    #         PART_DAY: zulu.str.day,
    #         PART_HOUR: zulu.str.hour,
    #     }[part]

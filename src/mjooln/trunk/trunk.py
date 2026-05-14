import logging
import re
import tomllib

from mjooln.filesystem import Folder, File
from mjooln.primitives import Atom, Zulu, Strands
from mjooln.exception import MjoolnException


_logger = logging.getLogger(__name__)

# Reserved strands prefix for all trunk atoms, as per principle #8
TRUNK_PREFIX = "trunk"

# Hidden settings folder inside every trunk root
SETTINGS_FOLDER = ".trunk"
SETTINGS_FILE = "settings.toml"

# Fixed structure parts
PART_STRANDS = "strands"
PART_YEAR = "year"
PART_MONTH = "month"
PART_DAY = "day"
PART_HOUR = "hour"

_FIXED_PARTS = (PART_STRANDS, PART_YEAR, PART_MONTH, PART_DAY, PART_HOUR)

# Dynamic strand parts: strand1, strand2, ...  (1-based, no leading zeros)
_STRAND_N_RE = re.compile(r'^strand([1-9]\d*)$')

DEFAULT_STRUCTURE = [PART_YEAR, PART_MONTH, PART_DAY]
DEFAULT_EXTENSION = ".json"


def _strand_index(part: str) -> int | None:
    """Return 1-based strand index if part is 'strandN', else None."""
    m = _STRAND_N_RE.match(part)
    return int(m.group(1)) if m else None


def _is_valid_part(part: str) -> bool:
    return part in _FIXED_PARTS or _strand_index(part) is not None


def _min_strand_count(structure: list[str]) -> int:
    """Return the minimum number of strands an atom must have for this structure."""
    indices = [_strand_index(p) for p in structure if _strand_index(p) is not None]
    return max(indices) if indices else 0


class TrunkError(MjoolnException):
    pass


class Trunk:
    """A self-describing folder that stores Atom-named files in a predefined structure.

    Identity
    --------
    A trunk has a name (a Strand) and an Atom whose strands are
    ``trunk__<name>``.  Both are stored in ``.trunk/settings.toml`` inside the
    root folder, making the trunk portable and self-contained.

    Structure
    ---------
    The folder hierarchy below root is defined by an ordered list of parts.
    Valid parts:

      Fixed:    ``strands``, ``year``, ``month``, ``day``, ``hour``
      Dynamic:  ``strand1``, ``strand2``, … (individual strands, 1-based)

    Each part maps to one folder level derived from the file's Atom.
    Using ``strandN`` requires that every stored atom has at least N strands.

    Lifecycle
    ---------
    - ``Trunk.create(path, name, structure)`` — initialise a new trunk
    - ``Trunk(path)``                          — open an existing trunk
    - ``Trunk.is_trunk(path)``                 — check without raising

    Operations
    ----------
    - ``store(atom, data)``   — write data to the correct subfolder
    - ``read(atom)``          — read data for an atom
    - ``exists(atom)``        — check whether a file exists for an atom
    - ``since(zulu)``         — list files newer than a timestamp
    - ``delete(confirm)``     — remove the entire trunk (requires name as confirmation)
    """

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @classmethod
    def create(
        cls,
        path: Folder | str,
        name: str,
        structure: list[str] | None = None,
        extension: str = DEFAULT_EXTENSION,
    ) -> "Trunk":
        root = Folder(path)
        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")
        _structure = structure or DEFAULT_STRUCTURE
        for part in _structure:
            if not _is_valid_part(part):
                raise TrunkError(
                    f"Invalid structure part {part!r}. "
                    f"Use one of {_FIXED_PARTS} or 'strandN' (e.g. 'strand1', 'strand2')."
                )
        strands = Strands(f"{TRUNK_PREFIX}__{name}")
        atom = Atom(strands)
        root.create()
        settings_folder = Folder(root / SETTINGS_FOLDER)
        settings_folder.create()
        settings_file = settings_folder.file(SETTINGS_FILE)
        toml_lines = [
            "[trunk]",
            f'name = "{name}"',
            f'atom = "{atom}"',
            f"structure = [{', '.join(repr(p) for p in _structure)}]",
            f'extension = "{extension}"',
        ]
        settings_file.write("\n".join(toml_lines) + "\n")
        _logger.info(f"Trunk '{name}' created at: {root}")
        return cls(root)

    def __init__(self, path: Folder | str):
        root = Folder(path)
        if not self.is_trunk(root):
            raise TrunkError(
                f"No trunk found at: {root}. "
                f"Use Trunk.create() to initialise a new trunk."
            )
        self._root = root
        settings = self._read_settings()
        trunk_cfg = settings["trunk"]
        self._name = trunk_cfg["name"]
        self._atom = Atom.from_seed(trunk_cfg["atom"])
        self._structure: list[str] = trunk_cfg["structure"]
        self._extension: str = trunk_cfg.get("extension", DEFAULT_EXTENSION)
        self._min_strand_count: int = _min_strand_count(self._structure)

    # ------------------------------------------------------------------
    # Class-level helpers
    # ------------------------------------------------------------------

    @classmethod
    def is_trunk(cls, path: Folder | str) -> bool:
        root = Folder(path)
        settings_file = Folder(root / SETTINGS_FOLDER).file(SETTINGS_FILE)
        return settings_file.exists()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def root(self) -> Folder:
        return self._root

    @property
    def name(self) -> str:
        return self._name

    @property
    def atom(self) -> Atom:
        return self._atom

    @property
    def structure(self) -> list[str]:
        return list(self._structure)

    @property
    def extension(self) -> str:
        return self._extension

    @property
    def min_strand_count(self) -> int:
        """Minimum number of strands an atom must have to be stored in this trunk."""
        return self._min_strand_count

    def __repr__(self) -> str:
        return f"Trunk('{self._name}', root='{self._root}')"

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def folder_for(self, atom: Atom) -> Folder:
        """Resolve the subfolder path for an atom (does not create it)."""
        return self._root.append(self._segments(atom))

    def path_for(self, atom: Atom, extension: str | None = None) -> File:
        """Resolve the full file path for an atom (does not create it)."""
        ext = extension or self._extension
        folder = self.folder_for(atom)
        return folder.file(str(atom) + ext)

    def store(self, atom: Atom, data, extension: str | None = None) -> File:
        """Write data to the correct subfolder, creating folders as needed."""
        file = self.path_for(atom, extension)
        file.folder.touch()
        file.write(data)
        return file

    def read(self, atom: Atom, extension: str | None = None):
        """Read data from the file for this atom."""
        return self.path_for(atom, extension).read()

    def exists(self, atom: Atom, extension: str | None = None) -> bool:
        """Check if a file exists for this atom."""
        return self.path_for(atom, extension).exists()

    def since(self, zulu: Zulu, extension: str | None = None) -> list[File]:
        """Return files for atoms with zulu >= given timestamp.

        Uses the folder structure to prune the search where possible.
        Time-based parts (year, month, day, hour) allow pruning.
        Strand-based parts (strands, strandN) walk all subfolders.
        """
        ext = extension or self._extension
        results: list[File] = []
        self._walk_since(self._root, self._structure, zulu, ext, results, on_boundary=True)
        return sorted(results)

    def delete(self, confirm: str) -> None:
        """Permanently delete the trunk and all its contents.

        Pass the trunk name as ``confirm`` to proceed.
        """
        if confirm != self._name:
            raise TrunkError(
                f"Confirmation mismatch. Pass trunk name '{self._name}' to confirm deletion."
            )
        import shutil
        shutil.rmtree(str(self._root))
        _logger.info(f"Trunk '{self._name}' deleted from: {self._root}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _read_settings(self) -> dict:
        settings_file = Folder(self._root / SETTINGS_FOLDER).file(SETTINGS_FILE)
        with open(str(settings_file), "rb") as f:
            return tomllib.load(f)

    def _segments(self, atom: Atom) -> list[str]:
        strand_parts = atom.strands.parts()  # tuple of Strand objects
        if self._min_strand_count > len(strand_parts):
            raise TrunkError(
                f"Atom strands '{atom.strands}' has {len(strand_parts)} strand(s), "
                f"but this trunk's structure requires at least {self._min_strand_count}."
            )
        segments = []
        for part in self._structure:
            if part == PART_STRANDS:
                segments.append(str(atom.strands))
            elif part == PART_YEAR:
                segments.append(atom.zulu.str.year)
            elif part == PART_MONTH:
                segments.append(atom.zulu.str.month)
            elif part == PART_DAY:
                segments.append(atom.zulu.str.day)
            elif part == PART_HOUR:
                segments.append(atom.zulu.str.hour)
            else:
                n = _strand_index(part)  # guaranteed non-None by validation
                segments.append(str(strand_parts[n - 1]))
        return segments

    def _walk_since(
        self,
        folder: Folder,
        remaining: list[str],
        zulu: Zulu,
        extension: str,
        results: list[File],
        on_boundary: bool,
    ) -> None:
        if not folder.exists():
            return

        if not remaining:
            for item in folder.list(pattern=f"*{extension}", folders=False):
                if Atom.seed_in(item.name):
                    atom = Atom.find_seed(item.name)
                    if atom.zulu >= zulu:
                        results.append(item)
            return

        part = remaining[0]
        rest = remaining[1:]

        # Strand-based parts cannot be pruned by time — walk all subfolders
        if part == PART_STRANDS or _strand_index(part) is not None:
            for sub in folder.list_folders():
                self._walk_since(sub, rest, zulu, extension, results, on_boundary)
        else:
            threshold = self._threshold_for(part, zulu) if on_boundary else None
            for sub in folder.list_folders():
                if threshold is None or sub.name >= threshold:
                    child_on_boundary = on_boundary and sub.name == threshold
                    self._walk_since(sub, rest, zulu, extension, results, child_on_boundary)

    @staticmethod
    def _threshold_for(part: str, zulu: Zulu) -> str:
        if part == PART_YEAR:
            return zulu.str.year
        elif part == PART_MONTH:
            return zulu.str.month
        elif part == PART_DAY:
            return zulu.str.day
        elif part == PART_HOUR:
            return zulu.str.hour
        return ""



class TrunkError(MjoolnException):
    pass


class Trunk:
    """A self-describing folder that stores Atom-named files in a predefined structure.

    Identity
    --------
    A trunk has a name (a Strand) and an Atom whose strands are
    ``trunk__<name>``.  Both are stored in ``.trunk/settings.toml`` inside the
    root folder, making the trunk portable and self-contained.

    Structure
    ---------
    The folder hierarchy below root is defined by an ordered list of parts
    chosen from: ``strands``, ``year``, ``month``, ``day``, ``hour``.
    Each part maps to one folder level derived from the file's Atom.

    Lifecycle
    ---------
    - ``Trunk.create(path, name, structure)`` — initialise a new trunk
    - ``Trunk(path)``                          — open an existing trunk
    - ``Trunk.is_trunk(path)``                 — check without raising

    Operations
    ----------
    - ``store(atom, data)``   — write data to the correct subfolder
    - ``read(atom)``          — read data for an atom
    - ``exists(atom)``        — check whether a file exists for an atom
    - ``since(zulu)``         — list files newer than a timestamp
    - ``delete()``            — remove the entire trunk (requires confirmation)
    """

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @classmethod
    def create(
        cls,
        path: Folder | str,
        name: str,
        structure: list[str] | None = None,
        extension: str = DEFAULT_EXTENSION,
    ) -> "Trunk":
        root = Folder(path)
        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")
        for part in (structure or DEFAULT_STRUCTURE):
            if part not in VALID_PARTS:
                raise TrunkError(
                    f"Invalid part {part!r}. Valid parts: {VALID_PARTS}"
                )
        strands = Strands(f"{TRUNK_PREFIX}__{name}")
        atom = Atom(strands)
        root.create()
        settings_folder = Folder(root / SETTINGS_FOLDER)
        settings_folder.create()
        settings_file = settings_folder.file(SETTINGS_FILE)
        toml_lines = [
            "[trunk]",
            f'name = "{name}"',
            f'atom = "{atom}"',
            f"structure = [{', '.join(repr(p) for p in (structure or DEFAULT_STRUCTURE))}]",
            f'extension = "{extension}"',
        ]
        settings_file.write("\n".join(toml_lines) + "\n")
        _logger.info(f"Trunk '{name}' created at: {root}")
        return cls(root)

    def __init__(self, path: Folder | str):
        root = Folder(path)
        if not self.is_trunk(root):
            raise TrunkError(
                f"No trunk found at: {root}. "
                f"Use Trunk.create() to initialise a new trunk."
            )
        self._root = root
        settings = self._read_settings()
        trunk_cfg = settings["trunk"]
        self._name = trunk_cfg["name"]
        self._atom = Atom.from_seed(trunk_cfg["atom"])
        self._structure: list[str] = trunk_cfg["structure"]
        self._extension: str = trunk_cfg.get("extension", DEFAULT_EXTENSION)

    # ------------------------------------------------------------------
    # Class-level helpers
    # ------------------------------------------------------------------

    @classmethod
    def is_trunk(cls, path: Folder | str) -> bool:
        root = Folder(path)
        settings_file = Folder(root / SETTINGS_FOLDER).file(SETTINGS_FILE)
        return settings_file.exists()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def root(self) -> Folder:
        return self._root

    @property
    def name(self) -> str:
        return self._name

    @property
    def atom(self) -> Atom:
        return self._atom

    @property
    def structure(self) -> list[str]:
        return list(self._structure)

    @property
    def extension(self) -> str:
        return self._extension

    def __repr__(self) -> str:
        return f"Trunk('{self._name}', root='{self._root}')"

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def folder_for(self, atom: Atom) -> Folder:
        """Resolve the subfolder path for an atom (does not create it)."""
        return self._root.append(self._segments(atom))

    def path_for(self, atom: Atom, extension: str | None = None) -> File:
        """Resolve the full file path for an atom (does not create it)."""
        ext = extension or self._extension
        folder = self.folder_for(atom)
        return folder.file(str(atom) + ext)

    def store(self, atom: Atom, data, extension: str | None = None) -> File:
        """Write data to the correct subfolder, creating folders as needed."""
        file = self.path_for(atom, extension)
        file.folder.touch()
        file.write(data)
        return file

    def read(self, atom: Atom, extension: str | None = None):
        """Read data from the file for this atom."""
        return self.path_for(atom, extension).read()

    def exists(self, atom: Atom, extension: str | None = None) -> bool:
        """Check if a file exists for this atom."""
        return self.path_for(atom, extension).exists()

    def since(self, zulu: Zulu, extension: str | None = None) -> list[File]:
        """Return files for atoms with zulu >= given timestamp.

        Uses the folder structure to prune the search where possible.
        """
        ext = extension or self._extension
        results: list[File] = []
        self._walk_since(self._root, self._structure, zulu, ext, results, on_boundary=True)
        return sorted(results)

    def delete(self, confirm: str) -> None:
        """Permanently delete the trunk and all its contents.

        Pass the trunk name as ``confirm`` to proceed.
        """
        if confirm != self._name:
            raise TrunkError(
                f"Confirmation mismatch. Pass trunk name '{self._name}' to confirm deletion."
            )
        import shutil
        shutil.rmtree(str(self._root))
        _logger.info(f"Trunk '{self._name}' deleted from: {self._root}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _read_settings(self) -> dict:
        settings_file = Folder(self._root / SETTINGS_FOLDER).file(SETTINGS_FILE)
        with open(str(settings_file), "rb") as f:
            return tomllib.load(f)

    def _segments(self, atom: Atom) -> list[str]:
        segments = []
        for part in self._structure:
            if part == PART_STRANDS:
                segments.append(str(atom.strands))
            elif part == PART_YEAR:
                segments.append(atom.zulu.str.year)
            elif part == PART_MONTH:
                segments.append(atom.zulu.str.month)
            elif part == PART_DAY:
                segments.append(atom.zulu.str.day)
            elif part == PART_HOUR:
                segments.append(atom.zulu.str.hour)
        return segments

    def _walk_since(
        self,
        folder: Folder,
        remaining: list[str],
        zulu: Zulu,
        extension: str,
        results: list[File],
        on_boundary: bool,
    ) -> None:
        if not folder.exists():
            return

        if not remaining:
            for item in folder.list(pattern=f"*{extension}", folders=False):
                if Atom.seed_in(item.name):
                    atom = Atom.find_seed(item.name)
                    if atom.zulu >= zulu:
                        results.append(item)
            return

        part = remaining[0]
        rest = remaining[1:]

        if part == PART_STRANDS:
            for sub in folder.list_folders():
                self._walk_since(sub, rest, zulu, extension, results, on_boundary)
        else:
            threshold = self._threshold_for(part, zulu) if on_boundary else None
            for sub in folder.list_folders():
                if threshold is None or sub.name >= threshold:
                    child_on_boundary = on_boundary and sub.name == threshold
                    self._walk_since(sub, rest, zulu, extension, results, child_on_boundary)

    @staticmethod
    def _threshold_for(part: str, zulu: Zulu) -> str:
        if part == PART_YEAR:
            return zulu.str.year
        elif part == PART_MONTH:
            return zulu.str.month
        elif part == PART_DAY:
            return zulu.str.day
        elif part == PART_HOUR:
            return zulu.str.hour
        return ""

import logging
import re
import tomllib

from mjooln.filesystem import Folder, File
from mjooln.primitives import Atom, Zulu, Way
from mjooln.exception import MjoolnException, AtomError


_logger = logging.getLogger(__name__)

# Reserved way prefix for all trunk atoms
TRUNK_PREFIX = "trunk"

# Hidden settings folder inside every trunk root
SETTINGS_FOLDER = ".trunk"
SETTINGS_FILE = "settings.toml"

# Valid time-based structure parts
PART_YEAR = "year"
PART_MONTH = "month"
PART_DAY = "day"
PART_HOUR = "hour"
_TIME_PARTS = {PART_YEAR, PART_MONTH, PART_DAY, PART_HOUR}

# strandN parts: strand1, strand2, ...  (1-based, no leading zeros)
_STRAND_N_RE = re.compile(r'^strand([1-9]\d*)$')

DEFAULT_STRUCTURE = [PART_YEAR, PART_MONTH, PART_DAY]
DEFAULT_EXTENSION = ".json"


def _is_valid_part(part: str) -> bool:
    return part in _TIME_PARTS or part == "strands" or _STRAND_N_RE.match(part) is not None


class TrunkError(MjoolnException):
    pass


class Trunk:
    """A self-describing folder that stores Atom-named files in a predefined structure.

    Identity
    --------
    A trunk has a name and an Atom whose way is ``trunk__<name>``. Both are
    stored in ``.trunk/settings.toml``, making the trunk portable and
    self-contained.

    Structure
    ---------
    The folder hierarchy below root is defined by an ordered list of parts.
    Valid parts:

      Time:   ``year``, ``month``, ``day``, ``hour``
      Strand: ``strand1``, ``strand2``, … (individual strand, 1-based)
              ``strands`` — expands to one folder level per strand
                            (requires ``strand_count`` when creating)

    Each part maps to exactly one folder level derived from the atom.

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
    - ``since(zulu)``         — list files with zulu >= timestamp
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
        strand_count: int | None = None,
    ) -> "Trunk":
        root = Folder(path)
        if cls.is_trunk(root):
            raise TrunkError(f"Trunk already exists at: {root}")
        _structure = structure or DEFAULT_STRUCTURE
        for part in _structure:
            if not _is_valid_part(part):
                raise TrunkError(
                    f"Invalid structure part {part!r}. "
                    f"Valid time parts: {sorted(_TIME_PARTS)}; "
                    f"strand parts: 'strands', 'strand1', 'strand2', …"
                )
        if "strands" in _structure:
            if strand_count is None:
                raise TrunkError(
                    "strand_count is required when 'strands' is in structure."
                )
            if not isinstance(strand_count, int) or strand_count < 1:
                raise TrunkError("strand_count must be a positive integer.")
        atom = Atom(Way(f"{TRUNK_PREFIX}__{name}"))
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
        if strand_count is not None:
            toml_lines.append(f"strand_count = {strand_count}")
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
        self._name: str = trunk_cfg["name"]
        self._atom: Atom = Atom.from_seed(trunk_cfg["atom"])
        self._structure: list[str] = trunk_cfg["structure"]
        self._extension: str = trunk_cfg.get("extension", DEFAULT_EXTENSION)
        # Pre-expand "strands" → ["strand1", …, "strandN"] for uniform single-level walking
        strand_count = trunk_cfg.get("strand_count")
        self._effective_structure: list[str] = self._expand_strands(self._structure, strand_count)

    # ------------------------------------------------------------------
    # Class-level helpers
    # ------------------------------------------------------------------

    @classmethod
    def is_trunk(cls, path: Folder | str) -> bool:
        root = Folder(path)
        settings_file = Folder(root / SETTINGS_FOLDER).file(SETTINGS_FILE)
        return settings_file.exists()

    @staticmethod
    def _expand_strands(structure: list[str], strand_count: int | None) -> list[str]:
        """Replace 'strands' with 'strand1'..'strandN' for uniform single-level walking."""
        result = []
        for part in structure:
            if part == "strands":
                if strand_count is None:
                    raise TrunkError(
                        "strand_count missing in settings but 'strands' is in structure."
                    )
                result.extend(f"strand{i}" for i in range(1, strand_count + 1))
            else:
                result.append(part)
        return result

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

        Time-based structure parts (year, month, day, hour) allow folder-level
        pruning. Strand parts walk all subfolders at that level.
        """
        ext = extension or self._extension
        results: list[File] = []
        self._walk_since(self._root, self._effective_structure, zulu, ext, results, on_boundary=True)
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
        """Map this trunk's structure onto an atom, returning one folder name per part.

        Delegates to ``atom.segments()``, which handles all part types including
        ``strands`` expansion and all time parts. Wraps AtomError as TrunkError.
        """
        try:
            return atom.segments(self._structure)
        except AtomError as e:
            raise TrunkError(str(e)) from e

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

        if _STRAND_N_RE.match(part):
            # Strand parts cannot be pruned by time — walk all subfolders
            for sub in folder.list_folders():
                self._walk_since(sub, rest, zulu, extension, results, on_boundary)
        else:
            # Time parts: prune by threshold when on the boundary
            threshold = self._time_threshold(part, zulu) if on_boundary else None
            for sub in folder.list_folders():
                if threshold is None or sub.name >= threshold:
                    child_on_boundary = on_boundary and sub.name == threshold
                    self._walk_since(sub, rest, zulu, extension, results, child_on_boundary)

    @staticmethod
    def _time_threshold(part: str, zulu: Zulu) -> str:
        return {
            PART_YEAR: zulu.str.year,
            PART_MONTH: zulu.str.month,
            PART_DAY: zulu.str.day,
            PART_HOUR: zulu.str.hour,
        }[part]

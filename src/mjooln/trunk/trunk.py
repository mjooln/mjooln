import logging
from enum import Enum

from mjooln.filesystem import Folder, File
from mjooln.primitives import Atom, Zulu


class Part(Enum):
    """Folder segment types that can be extracted from an Atom."""

    STRANDS = "strands"
    YEAR = "year"
    MONTH = "month"
    DAY = "day"
    HOUR = "hour"


class Trunk:
    """A folder with structured subfolders and Atom-named files.

    The folder structure is fixed at creation time via a list of Part values.
    Files are stored as ``<atom_seed><extension>`` in the resolved subfolder.

    Example::

        trunk = Trunk(root, [Part.STRANDS, Part.YEAR, Part.MONTH, Part.DAY])
        # Stores file at: root/user_admin/2023/10/23/<atom>.json

    """

    _logger = logging.getLogger(__name__)

    def __init__(self, root: Folder, structure: list[Part]):
        if not structure:
            raise ValueError("Trunk structure must have at least one Part")
        self._root = Folder(root)
        self._structure = list(structure)

    @property
    def root(self) -> Folder:
        return self._root

    @property
    def structure(self) -> list[Part]:
        return list(self._structure)

    def _segments(self, atom: Atom) -> list[str]:
        """Resolve folder segments for an atom.

        Each Part produces exactly one folder level.
        STRANDS uses the full strands string (e.g. 'user_admin') as a single folder name.
        """
        segments = []
        for part in self._structure:
            if part == Part.STRANDS:
                segments.append(str(atom.strands))
            elif part == Part.YEAR:
                segments.append(atom.zulu.str.year)
            elif part == Part.MONTH:
                segments.append(atom.zulu.str.month)
            elif part == Part.DAY:
                segments.append(atom.zulu.str.day)
            elif part == Part.HOUR:
                segments.append(atom.zulu.str.hour)
        return segments

    def folder_for(self, atom: Atom) -> Folder:
        """Resolve the subfolder path for an atom (does not create it)."""
        return self._root.append(self._segments(atom))

    def path_for(self, atom: Atom, extension: str = ".json") -> File:
        """Resolve the full file path for an atom (does not create it)."""
        folder = self.folder_for(atom)
        return folder.file(str(atom) + extension)

    def store(self, atom: Atom, data, extension: str = ".json") -> File:
        """Write data to the correct subfolder, creating folders as needed.

        Returns the File that was written.
        """
        file = self.path_for(atom, extension)
        folder = file.folder
        if not folder.exists():
            folder.create()
        file.write(data)
        return file

    def read(self, atom: Atom, extension: str = ".json"):
        """Read data from the file for this atom."""
        file = self.path_for(atom, extension)
        return file.read()

    def exists(self, atom: Atom, extension: str = ".json") -> bool:
        """Check if a file exists for this atom."""
        return self.path_for(atom, extension).exists()

    def since(self, zulu: Zulu, extension: str = ".json") -> list[File]:
        """Find files written after a timestamp, using folder structure to prune.

        Walks only folders that could contain files newer than the given timestamp.
        """
        files = []
        self._walk_since(self._root, self._structure, zulu, extension, files, on_boundary=True)
        return sorted(files)

    def _walk_since(
        self,
        folder: Folder,
        remaining_structure: list[Part],
        zulu: Zulu,
        extension: str,
        results: list[File],
        on_boundary: bool,
    ):
        """Recursively walk folders, pruning based on timestamp.

        on_boundary: True if all parent folders matched the cutoff exactly.
        When on_boundary, we apply threshold filtering. When off boundary
        (parent was strictly greater), all subfolders are valid.
        """
        if not folder.exists():
            return

        if not remaining_structure:
            # Leaf level — scan files
            pattern = f"*{extension}"
            for item in folder.list(pattern=pattern, folders=False):
                if Atom.seed_in(item.name):
                    atom = Atom.from_seed(Atom._REGEX.search(item.name).group())
                    if atom.zulu >= zulu:
                        results.append(item)
            return

        part = remaining_structure[0]
        rest = remaining_structure[1:]

        if part == Part.STRANDS:
            # Can't prune by strands — walk all
            for subfolder in folder.list_folders():
                self._walk_since(subfolder, rest, zulu, extension, results, on_boundary)
        elif part in (Part.YEAR, Part.MONTH, Part.DAY, Part.HOUR):
            threshold = self._threshold_for(part, zulu) if on_boundary else None
            for subfolder in folder.list_folders():
                if threshold is None or subfolder.name >= threshold:
                    child_on_boundary = on_boundary and subfolder.name == threshold
                    self._walk_since(subfolder, rest, zulu, extension, results, child_on_boundary)

    def _threshold_for(self, part: Part, zulu: Zulu) -> str:
        """Get the threshold string for pruning."""
        if part == Part.YEAR:
            return zulu.str.year
        elif part == Part.MONTH:
            return zulu.str.month
        elif part == Part.DAY:
            return zulu.str.day
        elif part == Part.HOUR:
            return zulu.str.hour
        return ""

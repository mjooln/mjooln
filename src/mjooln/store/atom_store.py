# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomStore: a file store keyed by atom, laid out by time and strands."""

import filecmp
import json
import logging
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass

from mjooln.core import Atom, AtomStoreError, FileError
from mjooln.filesystem import AtomFile, AtomFolder, File, Folder

_logger = logging.getLogger(__name__)


def _as_atom(atom: Atom | str) -> Atom:
    """*atom* itself, or the atom a complete atom string is."""
    return atom if isinstance(atom, Atom) else Atom.parse(atom)


# Time depths, coarsest first, with where each level's folder name sits
# in the atom's time string (YYYYMMDDTHHMMSSuffffffZ) and the pattern a
# folder at that level must match.
_DEPTHS = ("year", "month", "day", "hour", "minute", "second")
_LEVEL_SLICES = ((0, 4), (4, 6), (6, 8), (9, 11), (11, 13), (13, 15))
_LEVEL_PATTERNS = tuple(
    re.compile(p)
    for p in (r"\d{4}", r"\d{2}", r"\d{2}", r"\d{2}", r"\d{2}", r"\d{2}")
)


@dataclass(frozen=True)
class AtomStoreConfig:
    """Configuration of an AtomStore. *depth* is the finest time folder
    level: ``year``, ``month``, ``day`` (default), ``hour``, ``minute``
    or ``second``. *version* is the config format version."""

    depth: str = "day"
    version: int = 1

    VERSION = 1

    def __post_init__(self) -> None:
        if self.depth not in _DEPTHS:
            raise AtomStoreError(
                f"Invalid store depth: {self.depth!r}. Must be one of {_DEPTHS}."
            )
        if self.version != self.VERSION:
            raise AtomStoreError(
                f"Unsupported store config version: {self.version!r}. "
                f"This mjooln reads version {self.VERSION}."
            )

    @property
    def levels(self) -> int:
        """Number of time folder levels."""
        return _DEPTHS.index(self.depth) + 1

    def dumps(self) -> str:
        """The configuration as a JSON string."""
        return json.dumps({"version": self.version, "depth": self.depth})

    @classmethod
    def from_file(cls, file: File) -> "AtomStoreConfig":
        """Read a configuration from a JSON *file*. Raises AtomStoreError
        if it is malformed, has missing or unknown keys or is invalid."""
        try:
            data = json.loads(file.read())
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise AtomStoreError(f"Invalid store config {file}: {e}") from e
        if not isinstance(data, dict):
            raise AtomStoreError(f"Store config {file} is not a JSON object")
        keys = {"version", "depth"}
        unknown = set(data) - keys
        if unknown:
            raise AtomStoreError(
                f"Unknown keys in store config {file}: {sorted(unknown)}"
            )
        missing = keys - set(data)
        if missing:
            raise AtomStoreError(
                f"Missing keys in store config {file}: {sorted(missing)}"
            )
        return cls(depth=data["depth"], version=data["version"])


class AtomStore:
    """A file store: files are added and got by atom. The store's name is
    its way.

    Files live at
    ``<store>/<YYYY>/<MM>/<DD>[/<hh>[/<mm>[/<ss>]]]/<strand1>/.../<atom>[.<ext>...]``,
    with the time folders (UTC, from the atom's time) down to the
    configured depth. The atom alone identifies a stored file; the
    extensions are kept as they are and mean nothing to the store.

    A store is not a path: it holds its folder rather than being one.
    ``store.folder`` is the explicit way out to the underlying
    AtomFolder.

    Example::

        store = AtomStore.make("~/data/notes")
        stored = store.add("~/inbox/draft.md", "notes__daily")
        store.get(stored.atom, "~/outbox")
    """

    CONFIG_EXTENSION = "json"

    def __init__(self, folder: Folder | str):
        af = folder if isinstance(folder, AtomFolder) else AtomFolder(folder)
        config_file = af.config_file
        if config_file is None or config_file.extension != (
            self.CONFIG_EXTENSION
        ):
            raise AtomStoreError(
                f"Not an atom store: {af}. It has no store configuration. "
                f"Use AtomStore.make() on a new folder."
            )
        self._folder = af
        self._config = AtomStoreConfig.from_file(config_file)

    def __repr__(self):
        return f"AtomStore({self._folder.way!r})"

    @property
    def folder(self) -> AtomFolder:
        """The underlying AtomFolder. Writing to it directly bypasses the
        store."""
        return self._folder

    @property
    def atom(self) -> Atom:
        """Atom of the latest configuration revision. Way and space are
        fixed for the lifetime of the store; the time is the revision."""
        return self._folder.atom

    @property
    def way(self) -> str:
        """The store's name."""
        return self._folder.way

    @property
    def config(self) -> AtomStoreConfig:
        """The store's configuration."""
        return self._config

    # ------------------------------------------------------------------
    # Making and finding stores

    @classmethod
    def make(
        cls,
        folder: Folder | str,
        way: str | None = None,
        depth: str = "day",
    ) -> "AtomStore":
        """Turn *folder* into an atom store. *way* is the store's name,
        and defaults to the folder's name. *depth* is the finest time
        folder level (see AtomStoreConfig). Raises AtomStoreError on
        invalid configuration, and whatever AtomFolder.make() raises
        otherwise."""
        config = AtomStoreConfig(depth)
        af = AtomFolder.make(folder, way)
        try:
            af.write_config(cls.CONFIG_EXTENSION, config.dumps())
        except BaseException:
            af.unmake()
            raise
        _logger.debug(f"Made atom store {af.way} at {af}")
        return cls(af)

    @classmethod
    def named(cls, way: str) -> "AtomStore | None":
        """Resolve an atom store by way (its name) from anywhere. Returns
        None if nothing is registered under *way*, and raises
        AtomStoreError if it is registered but is not a store."""
        af = AtomFolder.get(way)
        if af is None:
            return None
        return cls(af)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["AtomStore"]:
        """Find all atom stores under *root* (default: home folder).
        Atom folders that are not stores are skipped."""
        stores = []
        for af in AtomFolder.search(root):
            try:
                stores.append(cls(af))
            except AtomStoreError:
                continue
        return stores

    # ------------------------------------------------------------------
    # Layout

    def _leaf(self, atom: Atom) -> Folder:
        """The folder an atom's files live in."""
        parts = [
            atom.timestr[start:end]
            for start, end in _LEVEL_SLICES[: self._config.levels]
        ]
        return Folder(os.path.join(self._folder, *parts, *atom.strands))

    def _files(self, atom: Atom) -> list[AtomFile]:
        """The stored files of *atom*, sorted by name."""
        leaf = self._leaf(atom)
        stub = str(atom)
        try:
            with os.scandir(leaf) as entries:
                names = [
                    e.name
                    for e in entries
                    if (e.name == stub or e.name.startswith(stub + "."))
                    and e.is_file()
                ]
        except (FileNotFoundError, NotADirectoryError):
            return []
        return [AtomFile(leaf.file(name)) for name in sorted(names)]

    def _stored(
        self, atom: Atom, multiple: bool, action: str
    ) -> list[AtomFile]:
        """The stored files of *atom*. Raises AtomStoreError if there are
        none, or several and *multiple* is False."""
        files = self._files(atom)
        if not files:
            raise AtomStoreError(f"Not stored in {self}: {atom}")
        if len(files) > 1 and not multiple:
            raise AtomStoreError(
                f"{len(files)} files stored with {atom} in {self}: "
                f"{[f.name for f in files]}. Use multiple=True to {action} "
                f"all of them."
            )
        return files

    def _contains(self, path: str) -> bool:
        """True if *path* is the store folder or inside it, with links
        resolved."""
        root = os.path.realpath(self._folder)
        real = os.path.realpath(path)
        return os.path.commonpath([root, real]) == root

    def _prune_folders(self, folder: Folder) -> None:
        """Remove *folder* and its parents up to the store root while they
        are empty."""
        root = os.path.abspath(self._folder)
        path = os.path.abspath(folder)
        while path != root and path.startswith(root + os.sep):
            try:
                os.rmdir(path)
            except OSError:
                return
            path = os.path.dirname(path)

    # ------------------------------------------------------------------
    # Files

    def exists(self, atom: Atom | str) -> bool:
        """True if a file with *atom* is stored."""
        return bool(self._files(_as_atom(atom)))

    def add(
        self,
        file: File | str,
        atom: Atom | str | None = None,
        move: bool = False,
        overwrite: bool = False,
    ) -> AtomFile:
        """Copy (or with *move*, move) *file* into the store and return
        the stored file. The atom is *atom* if given (an Atom or a complete
        atom string), else the file's stub, which must then be an atom. The file's extensions are kept. Raises
        AtomStoreError if the file does not exist, is inside the store
        already, or there is no atom; AtomError if *atom* is a string
        that is not an atom. If the same file name is already stored and
        *overwrite* is False: identical content returns the stored file
        and logs a warning (a retry; the source is kept, also with
        *move*), different content raises AtomStoreError. This holds for
        concurrent writers too: exactly one writes. *overwrite* only replaces a stored file with the same name (same extensions):
        if the atom is stored under other extensions, it raises, and the
        atom must be removed first. The file is written through a
        temporary file, so a crash never leaves a partial file under the
        atom's name."""
        source = File(str(file))
        if os.path.islink(source):
            raise AtomStoreError(
                f"Will not add a symbolic link: {source}. Add the file it "
                f"points to instead."
            )
        if not source.is_file():
            raise AtomStoreError(f"Not a file: {source}")
        if self._contains(source):
            raise AtomStoreError(
                f"File is inside the store {self}: {source}. Add files "
                f"from outside the store."
            )
        if atom is None:
            if not AtomFile.matches(source.name):
                raise AtomStoreError(
                    f"File stub is not an atom: {source.name}. Give an atom."
                )
            atom = AtomFile(source).atom
        atom = _as_atom(atom)
        target = File.new(self._leaf(atom), str(atom), *source.extensions)
        existing = self._files(atom)
        others = [f.name for f in existing if f != target]
        if others:
            raise AtomStoreError(
                f"Already stored in {self} with other extensions: "
                f"{others}. Use remove() first to replace them."
            )
        if existing and not overwrite:
            return self._already_stored(source, target, atom)
        try:
            if move:
                source.move(target, overwrite=overwrite)
            else:
                source.copy(target, overwrite=overwrite)
        except FileError:
            if overwrite or not target.exists():
                self._prune_folders(target.folder)
                raise
            # Another writer stored it between the check and the write
            return self._already_stored(source, target, atom)
        except BaseException:
            self._prune_folders(target.folder)
            raise
        _logger.debug(f"Added {atom} to {self}")
        return AtomFile(target)

    def _already_stored(
        self, source: File, target: File, atom: Atom
    ) -> AtomFile:
        """*target* exists and is not to be overwritten: return it if it
        holds the same bytes as *source* (a retry; logged as a warning,
        and *source* is kept even when moving), else raise."""
        if filecmp.cmp(source, target, shallow=False):
            _logger.warning(
                f"Already stored in {self} with identical content: {atom}. "
                f"Kept the stored file; the source is not moved or removed: "
                f"{source}"
            )
            return AtomFile(target)
        raise AtomStoreError(
            f"Already stored in {self} with different content: {atom}. "
            f"Use overwrite=True to replace."
        )

    def get(
        self,
        atom: Atom | str,
        target: Folder | str,
        move: bool = False,
        multiple: bool = False,
    ) -> AtomFile | list[AtomFile]:
        """Copy (or with *move*, move) the file stored with *atom* into
        the folder *target*, keeping its name, and return the new file.
        Raises AtomStoreError if the atom is not stored, or if several
        files share it (different extensions) and *multiple* is False.
        With *multiple*, returns a list of all of them. Raises
        AtomStoreError if *target* is the store folder or inside it, and
        FileError if a file with the same name exists in *target*."""
        folder = Folder._from(target)
        if self._contains(folder):
            raise AtomStoreError(
                f"Target is inside the store {self}: {folder}. Get files "
                f"out to a folder outside the store."
            )
        files = self._stored(_as_atom(atom), multiple, "get")
        out = []
        for stored in files:
            new = folder.file(stored.name)
            if move:
                stored.move(new)
            else:
                stored.copy(new)
            out.append(AtomFile(new))
        if move:
            self._prune_folders(files[0].folder)
        _logger.debug(f"Got {atom} from {self}")
        return out if multiple else out[0]

    def remove(self, atom: Atom | str, multiple: bool = False) -> None:
        """Delete the file stored with *atom*, and any time or strand
        folders left empty. Raises AtomStoreError if the atom is not
        stored, or if several files share it (different extensions) and
        *multiple* is False. With *multiple*, deletes all of them."""
        atom = _as_atom(atom)
        files = self._stored(atom, multiple, "remove")
        for file in files:
            file.delete(missing_ok=True)
        self._prune_folders(files[0].folder)
        _logger.debug(f"Removed {atom} from {self}")

    # ------------------------------------------------------------------
    # Iteration

    def __iter__(self) -> Iterator[Atom]:
        """Iterate the stored atoms in time order (then way, then space).
        An atom stored with several extensions counts once. Anything
        that is not a stored file is skipped, not an error: hidden files
        and folders (temporary files are hidden), names that are not atoms, and atom
        files that are not where their atom puts them."""
        yield from self._walk(Folder(self._folder), 0)

    @staticmethod
    def _entries(folder: str) -> list[os.DirEntry]:
        try:
            with os.scandir(folder) as entries:
                return [e for e in entries if not e.name.startswith(".")]
        except (FileNotFoundError, NotADirectoryError):
            return []

    def _walk(self, folder: str, level: int) -> Iterator[Atom]:
        if level < self._config.levels:
            pattern = _LEVEL_PATTERNS[level]
            subs = sorted(
                e.name
                for e in self._entries(folder)
                if pattern.fullmatch(e.name) and e.is_dir()
            )
            for name in subs:
                yield from self._walk(os.path.join(folder, name), level + 1)
            return
        atoms: set[Atom] = set()
        self._collect(folder, folder, atoms)
        yield from sorted(atoms)

    def _collect(self, leaf: str, folder: str, atoms: set[Atom]) -> None:
        """Add the atoms of the files under the time *leaf* folder that sit
        where their atom puts them."""
        for entry in self._entries(folder):
            if entry.is_dir():
                self._collect(leaf, entry.path, atoms)
            elif entry.is_file() and AtomFile.matches(entry.name):
                atom = AtomFile(entry.path).atom
                if os.path.abspath(self._leaf(atom)) == os.path.abspath(folder):
                    atoms.add(atom)

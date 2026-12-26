# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Store: a file store keyed by atom, laid out by time and strands."""

import filecmp
import json
import logging
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from mjooln.core import Atom, StoreError, FileError
from mjooln.filesystem import AtomFile, AtomFolder, File, Folder

_logger = logging.getLogger(__name__)


def _as_atom(atom: Atom | str) -> Atom:
    """*atom* itself, or the atom a complete atom string is."""
    return atom if isinstance(atom, Atom) else Atom.parse(atom)


def _bound(value: Atom | str | datetime | None, name: str) -> str | None:
    """A range bound as text that compares with atom strings: the atom
    string itself, or for a datetime its time string, which sorts before
    every atom at that instant (it is their prefix)."""
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise StoreError(f"{name} must be timezone-aware: {value}")
        return Atom("a", time=value).timestr
    if isinstance(value, (Atom, str)):
        return str(_as_atom(value))
    raise TypeError(
        f"{name} must be an Atom, atom string or datetime, "
        f"not {type(value).__name__}"
    )


# Time depths, coarsest first, with where each level's folder name sits
# in the atom's time string (YYYYMMDDTHHMMSSuffffffZ) and the pattern a
# folder at that level must match.
_DEPTHS = ("year", "month", "day", "hour", "minute", "second")
_LEVEL_SLICES = ((0, 4), (4, 6), (6, 8), (9, 11), (11, 13), (13, 15))
# The earliest possible time string; a time folder's earliest atom time is
# its prefix followed by the rest of this.
_EARLIEST = "00000101T000000u000000Z"
_LEVEL_PATTERNS = tuple(
    re.compile(p)
    for p in (r"\d{4}", r"\d{2}", r"\d{2}", r"\d{2}", r"\d{2}", r"\d{2}")
)


@dataclass(frozen=True)
class StoreConfig:
    """Configuration of a Store. *depth* is the finest time folder
    level: ``year``, ``month``, ``day`` (default), ``hour``, ``minute``
    or ``second``. *version* is the config format version."""

    depth: str = "day"
    version: int = 1

    VERSION = 1

    def __post_init__(self) -> None:
        if self.depth not in _DEPTHS:
            raise StoreError(
                f"Invalid store depth: {self.depth!r}. Must be one of {_DEPTHS}."
            )
        if self.version != self.VERSION:
            raise StoreError(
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
    def from_file(cls, file: File) -> "StoreConfig":
        """Read a configuration from a JSON *file*. Raises StoreError
        if it is malformed, has missing or unknown keys or is invalid."""
        try:
            data = json.loads(file.read())
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise StoreError(f"Invalid store config {file}: {e}") from e
        if not isinstance(data, dict):
            raise StoreError(f"Store config {file} is not a JSON object")
        keys = {"version", "depth"}
        unknown = set(data) - keys
        if unknown:
            raise StoreError(
                f"Unknown keys in store config {file}: {sorted(unknown)}"
            )
        missing = keys - set(data)
        if missing:
            raise StoreError(
                f"Missing keys in store config {file}: {sorted(missing)}"
            )
        return cls(depth=data["depth"], version=data["version"])


class Store:
    """A file store: files are added and got by atom. The store's name is
    its way.

    Files live at
    ``<store>/<YYYY>/<MM>/<DD>[/<hh>[/<mm>[/<ss>]]]/<strand1>/.../<atom>[.<ext>...]``,
    with the time folders (UTC, from the atom's time) down to the
    configured depth. An atom may hold several files with different
    extensions; ``get`` and ``remove`` pick one with *extension*, or all
    with *multiple*. The extensions mean nothing else to the store.

    A store is not a path: it holds its folder rather than being one.
    ``store.folder`` is the explicit way out to the underlying
    AtomFolder.

    Example::

        store = Store.create("~/data/notes")
        stored = store.add("~/inbox/draft.md", Atom("notes__daily"))
        store.get(stored.atom, "~/outbox")
    """

    CONFIG_EXTENSION = "json"

    def __init__(self, folder: Folder | str):
        af = folder if isinstance(folder, AtomFolder) else AtomFolder(folder)
        config_file = af.config_file
        if config_file is None or config_file.extension != (
            self.CONFIG_EXTENSION
        ):
            raise StoreError(
                f"Not a store: {af}. It has no store configuration. "
                f"Use Store.create() on a new folder."
            )
        self._folder = af
        self._config = StoreConfig.from_file(config_file)

    def __repr__(self):
        return f"Store({self._folder.way!r})"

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
    def config(self) -> StoreConfig:
        """The store's configuration."""
        return self._config

    # ------------------------------------------------------------------
    # Making and finding stores

    @classmethod
    def create(
        cls,
        folder: Folder | str,
        way: str | None = None,
        depth: str = "day",
    ) -> "Store":
        """Turn *folder* into a store. *way* is the store's name,
        and defaults to the folder's name. *depth* is the finest time
        folder level (see StoreConfig). Raises StoreError on
        invalid configuration, and whatever AtomFolder.register() raises
        otherwise."""
        config = StoreConfig(depth)
        af = AtomFolder.register(folder, way)
        try:
            af.write_config(cls.CONFIG_EXTENSION, config.dumps())
        except BaseException:
            af.unregister()
            raise
        _logger.debug(f"Made store {af.way} at {af}")
        return cls(af)

    @classmethod
    def named(cls, way: str) -> "Store | None":
        """Resolve a store by way (its name) from anywhere. Returns
        None if nothing is registered under *way*, and raises
        StoreError if it is registered but is not a store."""
        af = AtomFolder.get(way)
        if af is None:
            return None
        return cls(af)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["Store"]:
        """Find all stores under *root* (default: home folder).
        Atom folders that are not stores are skipped."""
        stores = []
        for af in AtomFolder.search(root):
            try:
                stores.append(cls(af))
            except StoreError:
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

    def _selected(self, atom: Atom, extension: str | None) -> list[AtomFile]:
        """The stored files of *atom*; with *extension*, only the one whose
        whole extension part (after the atom) is *extension*. ``""``
        selects the file with no extension."""
        files = self._files(atom)
        if extension is None:
            return files
        name = f"{atom}.{extension}" if extension else str(atom)
        return [f for f in files if f.name == name]

    def _stored(
        self,
        atom: Atom,
        multiple: bool,
        action: str,
        extension: str | None = None,
    ) -> list[AtomFile]:
        """The selected files of *atom* (see ``_selected``). Raises
        StoreError if there are none, or several and *multiple* is
        False."""
        files = self._selected(atom, extension)
        if not files:
            what = f"{atom} with extension {extension!r}" if extension else atom
            raise StoreError(f"Not stored in {self}: {what}")
        if len(files) > 1 and not multiple:
            raise StoreError(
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

    def exists(self, atom: Atom | str, extension: str | None = None) -> bool:
        """True if a file with *atom* is stored (with *extension*, that
        file; see ``get``)."""
        return bool(self._selected(_as_atom(atom), extension))

    def add(
        self,
        file: File | str,
        atom: Atom | str | None = None,
        move: bool = False,
        overwrite: bool = False,
    ) -> AtomFile:
        """Copy (or with *move*, move) *file* into the store and return
        the stored file. The atom is *atom* if given (an Atom or a complete
        atom string), else the file's stub, which must then be an atom.
        The file's extensions are kept, and one atom may hold several
        files with different extensions (``<atom>.csv``,
        ``<atom>.json``). Raises
        StoreError if the file does not exist, is inside the store
        already, or there is no atom; AtomError if *atom* is a string
        that is not an atom. If the same file name is already stored and
        *overwrite* is False: identical content returns the stored file
        and logs a warning (a retry; the source is kept, also with
        *move*), different content raises StoreError. This holds for
        concurrent writers too: exactly one writes. *overwrite* replaces
        only the stored file with the same name. The file is written
        through a
        temporary file, so a crash never leaves a partial file under the
        atom's name."""
        source = File(str(file))
        if os.path.islink(source):
            raise StoreError(
                f"Will not add a symbolic link: {source}. Add the file it "
                f"points to instead."
            )
        if not source.is_file():
            raise StoreError(f"Not a file: {source}")
        if self._contains(source):
            raise StoreError(
                f"File is inside the store {self}: {source}. Add files "
                f"from outside the store."
            )
        if atom is None:
            if not AtomFile.matches(source.name):
                raise StoreError(
                    f"File stub is not an atom: {source.name}. Give an atom."
                )
            atom = AtomFile(source).atom
        atom = _as_atom(atom)
        target = File.new(self._leaf(atom), str(atom), *source.extensions)
        if os.path.lexists(target) and not overwrite:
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
        raise StoreError(
            f"Already stored in {self} with different content: {atom}. "
            f"Use overwrite=True to replace."
        )

    def path(
        self,
        atom: Atom | str,
        extension: str | None = None,
        multiple: bool = False,
    ) -> AtomFile | list[AtomFile]:
        """The stored file of *atom*, where it is in the store, without
        copying, moving or reading it. *extension* and *multiple* work as
        in ``get``: raises StoreError if nothing matches, or if several
        files match and *multiple* is False; with *multiple*, returns a
        list. Treat the file as read-only: change the store through
        ``add``, ``get`` and ``remove``."""
        files = self._stored(_as_atom(atom), multiple, "return", extension)
        return files if multiple else files[0]

    def get(
        self,
        atom: Atom | str,
        target: File | Folder | str | None = None,
        extension: str | None = None,
        move: bool = False,
        multiple: bool = False,
    ) -> File | list[File]:
        """Copy (or with *move*, move) the file stored with *atom* out
        of the store and return the new file.

        *target* is a folder (``Folder`` or str; default the current
        folder; created if missing), where the file keeps its stored
        name, or a ``File``: the exact path to write, which may rename
        it. *extension* picks one file by its whole extension part
        (``"csv"`` is ``<atom>.csv``, ``"1.csv"`` is ``<atom>.1.csv``,
        ``""`` no extension); ``None`` means any. Raises StoreError if
        nothing matches, or if several files match and *multiple* is
        False. With *multiple*, returns a list of all matches (a File
        target then raises). Raises StoreError if the target is the store
        folder or inside it, and FileError if the target file exists."""
        if isinstance(target, File):
            if multiple:
                raise StoreError(
                    f"A file target takes one file: {target}. Give a "
                    f"folder to get several."
                )
            folder = target.folder
        else:
            folder = Folder._from(os.getcwd() if target is None else target)
        if self._contains(folder):
            raise StoreError(
                f"Target is inside the store {self}: {folder}. Get files "
                f"out to a folder outside the store."
            )
        files = self._stored(_as_atom(atom), multiple, "get", extension)
        out = []
        for stored in files:
            new = (
                target if isinstance(target, File) else folder.file(stored.name)
            )
            if move:
                stored.move(new)
            else:
                stored.copy(new)
            out.append(
                AtomFile._from(new) if AtomFile.matches(new.name) else new
            )
        if move:
            self._prune_folders(files[0].folder)
        _logger.debug(f"Got {atom} from {self}")
        return out if multiple else out[0]

    def remove(
        self,
        atom: Atom | str,
        extension: str | None = None,
        multiple: bool = False,
    ) -> None:
        """Delete the file stored with *atom*, and any time or strand
        folders left empty. *extension* picks the file as in ``get``.
        Raises StoreError if nothing matches, or if several files match
        and *multiple* is False. With *multiple*, deletes all matches."""
        atom = _as_atom(atom)
        files = self._stored(atom, multiple, "remove", extension)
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
        yield from self._walk(Folder(self._folder), 0, "", None, None)

    def between(
        self,
        start: Atom | str | datetime | None = None,
        end: Atom | str | datetime | None = None,
    ) -> Iterator[Atom]:
        """Iterate the stored atoms with ``start <= atom < end``, in the
        same order as iterating the store. Either bound may be left out:
        ``between(start=t)`` is everything from *t*, ``between(end=t)``
        everything before *t*. A bound is an ``Atom``, a complete atom
        string, or a timezone-aware ``datetime``, which stands for the
        earliest possible atom at that instant (so ``between(day,
        next_day)`` is exactly one day). Time folders outside the range
        are skipped, not read. Raises StoreError for a naive datetime."""
        lo = _bound(start, "start")
        hi = _bound(end, "end")
        if lo is not None and hi is not None and lo >= hi:
            return
        yield from self._walk(Folder(self._folder), 0, "", lo, hi)

    @staticmethod
    def _entries(folder: str) -> list[os.DirEntry]:
        try:
            with os.scandir(folder) as entries:
                return [e for e in entries if not e.name.startswith(".")]
        except (FileNotFoundError, NotADirectoryError):
            return []

    def _walk(
        self,
        folder: str,
        level: int,
        prefix: str,
        lo: str | None,
        hi: str | None,
    ) -> Iterator[Atom]:
        """Walk the time folders in order. *prefix* is the start of the
        time string every atom below *folder* shares; folders whose atoms
        all fall outside ``lo <= atom < hi`` are skipped."""
        if level < self._config.levels:
            pattern = _LEVEL_PATTERNS[level]
            subs = sorted(
                e.name
                for e in self._entries(folder)
                if pattern.fullmatch(e.name) and e.is_dir()
            )
            for name in subs:
                sub = prefix + ("T" if level == 3 else "") + name
                if lo is not None and sub < lo[: len(sub)]:
                    continue  # every atom here is before start
                if hi is not None and sub + _EARLIEST[len(sub) :] >= hi:
                    break  # every atom here and after is at or past end
                yield from self._walk(
                    os.path.join(folder, name), level + 1, sub, lo, hi
                )
            return
        atoms: set[Atom] = set()
        self._collect(folder, folder, atoms)
        for atom in sorted(atoms):
            text = str(atom)
            if (lo is None or text >= lo) and (hi is None or text < hi):
                yield atom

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

# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomStore: an AtomFolder with a persistent configuration."""

import logging
import os
import re
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from mjooln.core import Atom, AtomStoreError, FileError, Toml
from mjooln.encryption import Cipher
from mjooln.filesystem import AtomFile, AtomFolder, Compressor, Folder

_logger = logging.getLogger(__name__)

# A data extension: strand grammar, and not a compression or encryption
# extension. Store policy until the store is reworked (see CHANGELOG).
_DATA_EXTENSION_RE = re.compile(r"[a-z](?:[a-z0-9]|_[a-z0-9])*")


def _is_data_extension(extension: str) -> bool:
    return (
        _DATA_EXTENSION_RE.fullmatch(extension) is not None
        and extension not in Compressor.COMPRESSIONS
        and extension != Cipher.EXTENSION
    )


# Extensions whose data is a dict, serialized by File; any other
# extension holds raw str/bytes.
_STRUCTURED_EXTENSIONS = ("json", "yaml")


@dataclass(frozen=True)
class AtomStoreConfig:
    """Configuration of an AtomStore. ``extension`` is the one data
    extension every file in the store has; ``compression`` is applied
    on top of it when writing."""

    extension: str
    compression: str | None = None

    def __post_init__(self) -> None:
        if not _is_data_extension(self.extension):
            raise AtomStoreError(f"Invalid store extension: {self.extension!r}")
        if (
            self.compression is not None
            and self.compression not in Compressor.COMPRESSIONS
        ):
            raise AtomStoreError(
                f"Invalid store compression: {self.compression!r}. "
                f"Must be one of {Compressor.COMPRESSIONS} or None."
            )

    def dumps(self) -> str:
        """The configuration as a TOML string."""
        data: dict[str, object] = {"extension": self.extension}
        if self.compression is not None:
            data["compression"] = self.compression
        return Toml.dumps(data)

    @classmethod
    def from_file(cls, file: AtomFile) -> "AtomStoreConfig":
        """Read a configuration from a TOML *file*. Raises AtomStoreError
        if it is malformed, has unknown keys or is invalid."""
        try:
            data = Toml.read(file)
        except tomllib.TOMLDecodeError as e:
            raise AtomStoreError(f"Invalid store config {file}: {e}") from e
        unknown = set(data) - {"extension", "compression"}
        if unknown:
            raise AtomStoreError(
                f"Unknown keys in store config {file}: {sorted(unknown)}"
            )
        if "extension" not in data:
            raise AtomStoreError(f"Store config {file} has no extension")
        return cls(data["extension"], data.get("compression"))


class AtomStore:
    """An AtomFolder that carries a configuration, kept as a TOML
    revision in its ``.atom`` registry. The store's name is its way.

    A store is not a path: it holds its folder rather than being one.
    ``store.folder`` is the explicit way out to the underlying
    AtomFolder.

    Example::

        store = AtomStore.make("~/data/sensor", extension="json")
        AtomStore.get("sensor").config.extension  # 'json'
    """

    CONFIG_EXTENSION = "toml"
    _WARN_FILE_COUNT = 10_000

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
        store's configuration."""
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
        """The store's current configuration."""
        return self._config

    @classmethod
    def make(
        cls,
        folder: Folder | str,
        extension: str,
        way: str | None = None,
        compression: str | None = None,
    ) -> "AtomStore":
        """Turn *folder* into an atom store with the given *extension* and
        optional *compression*. *way* is the store's name, and defaults
        to the folder's name. Raises AtomStoreError on invalid
        configuration, and whatever AtomFolder.make() raises otherwise."""
        config = AtomStoreConfig(extension, compression)
        af = AtomFolder.make(folder, way)
        try:
            af.write_config(cls.CONFIG_EXTENSION, config.dumps())
        except BaseException:
            af.unmake()
            raise
        _logger.debug(f"Made atom store {af.way} at {af}")
        return cls(af)

    @classmethod
    def get(cls, way: str) -> "AtomStore | None":
        """Resolve an atom store by way from anywhere. Returns None if
        nothing is registered under *way*, and raises AtomStoreError if
        it is registered but is a plain atom folder."""
        af = AtomFolder.get(way)
        if af is None:
            return None
        return cls(af)

    @classmethod
    def search(cls, root: Folder | str | None = None) -> list["AtomStore"]:
        """Find all atom stores under *root* (default: home folder).
        Plain atom folders are skipped."""
        stores = []
        for af in AtomFolder.search(root):
            config_file = af.config_file
            if config_file is not None and (
                config_file.extension == cls.CONFIG_EXTENSION
            ):
                stores.append(cls(af))
        return stores

    def _file(self, atom: Atom, compression: str | None) -> AtomFile:
        extensions = [self._config.extension]
        if compression is not None:
            extensions.append(compression)
        return AtomFile.new(self._folder, atom, *extensions)

    def _find(self, atom: Atom) -> AtomFile | None:
        """The stored file for *atom* under any compression, so files
        written before a config change stay reachable."""
        for compression in (None, *Compressor.COMPRESSIONS):
            file = self._file(atom, compression)
            if file.exists():
                return file
        return None

    def exists(self, atom: Atom) -> bool:
        """True if *atom* is stored."""
        return self._find(atom) is not None

    def __iter__(self) -> Iterator[Atom]:
        """Iterate the stored atoms in time order. Files that are not
        store data (other extensions, encrypted files, hidden files,
        subfolders, names that are not atoms) are skipped, not errors."""
        return iter(sorted(self._atoms()))

    def _atoms(self) -> set[Atom]:
        with os.scandir(self._folder) as entries:
            names = [
                e.name
                for e in entries
                if not e.name.startswith(".") and e.is_file()
            ]
        if len(names) > self._WARN_FILE_COUNT:
            _logger.warning(
                f"{self} folder has {len(names)} files. Listing it reads "
                f"and sorts them all."
            )
        atoms = set()
        for name in names:
            try:
                file = AtomFile(name)
            except FileError:
                continue
            exts = file.extensions
            if exts[:1] == [self._config.extension] and (
                len(exts) == 1
                or (len(exts) == 2 and exts[1] in Compressor.COMPRESSIONS)
            ):
                atoms.add(file.atom)
        return atoms

    def put(self, atom: Atom | str, data: Any) -> Atom:
        """Store *data* under *atom* and return the atom. A way string
        generates a new atom (time now, default space). For a ``json`` or
        ``yaml`` store, *data* is a dict; for any other extension it is
        str or bytes, written as is. Compression follows the store
        configuration. Raises AtomStoreError if the atom is already
        stored or *data* does not fit the extension."""
        atom = Atom(atom)
        ext = self._config.extension
        structured = ext in _STRUCTURED_EXTENSIONS
        if structured and not isinstance(data, dict):
            raise AtomStoreError(
                f"A {ext} store takes a dict, not {type(data).__name__}"
            )
        if not structured and not isinstance(data, (str, bytes)):
            raise AtomStoreError(
                f"A {ext} store takes str or bytes, not {type(data).__name__}"
            )
        if self.exists(atom):
            raise AtomStoreError(f"Already stored in {self}: {atom}")
        file = self._file(atom, self._config.compression)
        if ext == "json":
            file.write_json(data)
        elif ext == "yaml":
            file.write_yaml(data)
        elif isinstance(data, bytes):
            file.write(data, mode="wb")
        else:
            file.write(data)
        _logger.debug(f"Stored {atom} in {self}")
        return atom

    def fetch(self, atom: Atom, binary: bool = False) -> Any:
        """Return the data stored under *atom*, decompressed: a dict for
        a ``json`` or ``yaml`` store, otherwise str, or bytes if *binary*.
        Raises AtomStoreError if the atom is not stored."""
        file = self._find(atom)
        if file is None:
            raise AtomStoreError(f"Not stored in {self}: {atom}")
        ext = self._config.extension
        if ext in _STRUCTURED_EXTENSIONS:
            if binary:
                raise AtomStoreError(f"A {ext} store cannot be read as bytes")
            return file.read_json() if ext == "json" else file.read_yaml()
        return file.read(mode="rb" if binary else "r")

    def remove(self, atom: Atom) -> None:
        """Delete *atom* from the store. Raises AtomStoreError if it is
        not stored."""
        file = self._find(atom)
        if file is None:
            raise AtomStoreError(f"Not stored in {self}: {atom}")
        file.delete()
        _logger.debug(f"Removed {atom} from {self}")

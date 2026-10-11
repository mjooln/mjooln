# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomStore: an AtomFolder with a persistent configuration."""

import tomllib
from dataclasses import dataclass

from mjooln.core import Atom, AtomStoreError, Toml
from mjooln.filesystem import AtomFile, AtomFolder, Compressor, Folder


@dataclass(frozen=True)
class AtomStoreConfig:
    """Configuration of an AtomStore. ``extension`` is the one data
    extension every file in the store has; ``compression`` is applied
    on top of it when writing."""

    extension: str
    compression: str | None = None

    def __post_init__(self) -> None:
        if not AtomFile.is_data_extension(self.extension):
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
        data: dict[str, object] = {"extension": self.extension}
        if self.compression is not None:
            data["compression"] = self.compression
        return Toml.dumps(data)

    @classmethod
    def from_file(cls, file: AtomFile) -> "AtomStoreConfig":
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

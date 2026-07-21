# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import importlib.metadata as md

try:
    __version__: str = md.version("mjooln")
except md.PackageNotFoundError:
    __version__ = "N/A"


from mjooln.core.exception import (
    MjoolnException,
    CryptError,
    SpaceError,
    WordError,
    StrandError,
    WayError,
    TimeError,
    AtomError,
    PathError,
    FolderError,
    FileError,
    TrunkError,
)
from mjooln.primitives import Word, Strand, Way, Space, Time
from mjooln.core.atom import Atom
from mjooln.core.atoms import Atoms
from mjooln.molecule import Molecule, Molecules
from mjooln.encryption import Crypt
from mjooln.filesystem import Path, Folder, File, Serializer
from mjooln.trunk import Trunk


__all__ = [
    "Word",
    "Strand",
    "Way",
    "Space",
    "Time",
    "Crypt",
    "Path",
    "Folder",
    "File",
    "Serializer",
    "Atom",
    "Atoms",
    "Molecule",
    "Molecules",
    "Trunk",
    "Store",
    "MjoolnException",
    "CryptError",
    "SpaceError",
    "WordError",
    "StrandError",
    "WayError",
    "TimeError",
    "AtomError",
    "PathError",
    "FolderError",
    "FileError",
    "TrunkError",
]

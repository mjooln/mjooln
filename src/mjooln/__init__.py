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
    IdentityError,
    WordError,
    StrandError,
    WayError,
    ZuluError,
    AtomError,
    PathError,
    FolderError,
    FileError,
    TrunkError,
)
from mjooln.primitives import Word, Strand, Way, Identity, Zulu
from mjooln.atom import Atom, Atoms
from mjooln.encryption import Crypt
from mjooln.filesystem import Path, Folder, File, Serializer
from mjooln.trunk import Trunk


__all__ = [
    "Word",
    "Strand",
    "Way",
    "Identity",
    "Zulu",
    "Crypt",
    "Path",
    "Folder",
    "File",
    "Serializer",
    "Atom",
    "Atoms",
    "Trunk",
    "MjoolnException",
    "CryptError",
    "IdentityError",
    "WordError",
    "StrandError",
    "WayError",
    "ZuluError",
    "AtomError",
    "PathError",
    "FolderError",
    "FileError",
    "TrunkError",
]

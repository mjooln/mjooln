# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import importlib.metadata as md

try:
    __version__: str = md.version("mjooln")
except md.PackageNotFoundError:
    __version__ = "N/A"


from mjooln.core import (
    MjoolnException,
    CipherError,
    AtomError,
    PathError,
    FolderError,
    FileError,
    AtomFolderError,
    StoreError,
    Atom,
    Toml,
)
from mjooln.encryption import Cipher, MasterKey, KeyFile
from mjooln.filesystem import (
    Path,
    Folder,
    File,
    Serializer,
    AtomFile,
    AtomFolder,
    Compressor,
)
from mjooln.store import Store


__all__ = [
    "Cipher",
    "MasterKey",
    "KeyFile",
    "Path",
    "Folder",
    "File",
    "Serializer",
    "AtomFile",
    "AtomFolder",
    "Store",
    "Compressor",
    "Atom",
    "Toml",
    "MjoolnException",
    "CipherError",
    "AtomError",
    "PathError",
    "FolderError",
    "FileError",
    "AtomFolderError",
    "StoreError",
]

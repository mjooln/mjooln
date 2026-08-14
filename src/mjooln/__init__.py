# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import importlib.metadata as md

try:
    __version__: str = md.version("mjooln")
except md.PackageNotFoundError:
    __version__ = "N/A"


from mjooln.core import (
    MjoolnException,
    CryptError,
    CipherError,
    AtomError,
    PathError,
    FolderError,
    FileError,
    StoreError,
    Atom,
    Atoms,
    Toml,
)
from mjooln.encryption import Crypt, Cipher, MasterKey, KeyFile
from mjooln.filesystem import Path, Folder, File, Serializer, Store, Compressor


__all__ = [
    "Crypt",
    "Cipher",
    "MasterKey",
    "KeyFile",
    "Path",
    "Folder",
    "File",
    "Serializer",
    "Store",
    "Compressor",
    "Atom",
    "Atoms",
    "Toml",
    "MjoolnException",
    "CryptError",
    "CipherError",
    "AtomError",
    "PathError",
    "FolderError",
    "FileError",
    "StoreError",
]

# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Shared exception hierarchy. All custom exceptions inherit from
MjoolnException, and additionally from the closest-matching builtin
exception, so callers can catch either the mjooln hierarchy or the
idiomatic builtin."""


class MjoolnException(Exception):
    """Parent for all module-specific exceptions."""

    pass


class CipherError(MjoolnException, ValueError):
    """Raised by Cipher, MasterKey and KeyFile, mainly on invalid keys,
    passwords or ciphertext."""

    pass


class AtomError(MjoolnException, ValueError):
    """Raised by Atom."""

    pass


class PathError(MjoolnException, OSError):
    """Raised by Path."""

    pass


class FolderError(MjoolnException, OSError):
    """Raised by Folder."""

    pass


class FileError(MjoolnException, OSError):
    """Raised by File."""

    pass


class AtomFolderError(MjoolnException, OSError):
    """Raised by AtomFolder."""

    pass


class AtomStoreError(MjoolnException, OSError):
    """Raised by AtomStore."""

    pass

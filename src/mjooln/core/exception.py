# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Shared exception hierarchy. All custom exceptions inherit from
MjoolnException."""


class MjoolnException(Exception):
    """Parent for all module-specific exceptions."""

    pass


class CryptError(MjoolnException):
    """Raised by Crypt, mainly when a password or crypt_key is invalid."""

    pass


class CipherError(MjoolnException):
    """Raised by Cipher, MasterKey and KeyFile, mainly on invalid keys,
    passwords or ciphertext."""

    pass


class AtomError(MjoolnException):
    """Raised by Atom."""

    pass


class PathError(MjoolnException):
    """Raised by Path."""

    pass


class FolderError(MjoolnException):
    """Raised by Folder."""

    pass


class FileError(MjoolnException):
    """Raised by File."""

    pass


class StoreError(MjoolnException):
    """Raised by Store."""

    pass

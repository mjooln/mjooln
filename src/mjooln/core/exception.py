# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0


class MjoolnException(Exception):
    """
    Parent for all module specific exceptions
    """

    pass


class CryptError(MjoolnException):
    """
    Raised by :class:`.Crypt`, mainly when password or crypt_key is invalid
    """

    pass


class IdentityError(MjoolnException):
    """
    Raised by :class:`.Identity`
    """

    pass


class WordError(MjoolnException):
    """
    Raised by :class:`.Word`
    """

    pass


class StrandError(MjoolnException):
    """
    Raised by :class:`.Strand`
    """

    pass


class WayError(MjoolnException):
    """
    Raised by :class:`.Way`
    """

    pass


class ZuluError(MjoolnException):
    """
    Raised by :class:`.Zulu`
    """

    pass


class AtomError(MjoolnException):
    """
    Raised by :class:`.Atom`
    """

    pass


class PathError(MjoolnException):
    """
    Raised by :class:`.Path`
    """

    pass


class FolderError(MjoolnException):
    """
    Raised by :class:`.Folder`
    """

    pass


class FileError(MjoolnException):
    """
    Raised by :class:`.File`
    """

    pass


class TrunkError(MjoolnException):
    pass

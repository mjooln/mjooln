# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0


class MjoolnException(Exception):
    """
    Parent for all module specific exceptions
    """

    pass


class CryptError(MjoolnException):
    """
    Rased by :class:`.Crypt`, mainly when password or crypt_key is invalid
    """

    pass


class IdentityError(MjoolnException):
    """
    Raised by :class:`.Identity`
    """

    pass


class BadWord(MjoolnException):
    """
    Raised by :class:`.Word`
    """

    pass


class BadStrand(MjoolnException):
    """
    Raised by :class:`.Strand`
    """

    pass


class BadWay(MjoolnException):
    """
    Raised by :class:`.Strands`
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

# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""AtomFile: a File whose name is structurally an Atom, optionally
followed by a data extension, a compression extension, and an
encryption extension, in that strict order."""

import re

from mjooln.core import Atom, FileError
from mjooln.encryption import Cipher
from mjooln.filesystem.compressor import Compressor
from mjooln.filesystem.file import File
from mjooln.filesystem.folder import Folder

# A data extension follows the same grammar as an Atom strand: starts
# with a lowercase letter, then lowercase letters/digits optionally
# separated by single underscores. No leading/trailing/double
# underscores.
_DATA_EXTENSION_RE = re.compile(r"^[a-z](?:[a-z0-9]|_[a-z0-9])*$")


class AtomFile(File):
    """A File whose name is structurally an Atom, with an optional
    strictly-ordered chain of extensions.

    Canonical forms (each optionally prefixed with a leading dot, for a
    hidden file): ``<atom>``, ``<atom>.<data>``, ``<atom>.<data>.<comp>``,
    ``<atom>.<data>.mjc``, ``<atom>.<data>.<comp>.mjc`` -- where
    ``<comp>`` is one of ``gz``/``bz2``/``xz``.

    A bare ``<atom>`` (no extensions) is valid, but then it can carry
    neither compression nor encryption -- there is no data extension to
    anchor them to. By convention it also has no contents: an extension
    means there is content, and says how to read it. This is not enforced.

    Constructing an ``AtomFile`` from a name that doesn't match this
    grammar raises ``FileError``.
    """

    def __new__(cls, *args, **kwargs) -> "AtomFile":
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]  # type: ignore[return-value]
        self = super().__new__(cls, *args, **kwargs)
        cls._parse(self.name)  # validate, raises FileError if invalid
        return self  # type: ignore[return-value]

    @staticmethod
    def _strip_leading_dot(name: str) -> tuple[bool, str]:
        if name.startswith("."):
            return True, name[1:]
        return False, name

    @classmethod
    def _parse(
        cls, name: str
    ) -> tuple[Atom, str | None, str | None, str | None]:
        """Parse *name* into ``(atom, data_extension, compression,
        encryption)``. Raises FileError if *name* is not a valid
        AtomFile name."""
        _, body = cls._strip_leading_dot(name)
        parts = body.split(".")
        stem, exts = parts[0], parts[1:]

        if not Atom.matches(stem):
            raise FileError(
                f"Not a valid AtomFile name (bad atom stem): {name!r}"
            )
        atom = Atom(stem)

        remaining = list(exts)
        encryption: str | None = None
        compression: str | None = None

        if remaining and remaining[-1] == Cipher.EXTENSION:
            encryption = remaining.pop()
        if remaining and remaining[-1] in Compressor.COMPRESSIONS:
            compression = remaining.pop()

        data_extension: str | None = None
        if encryption is not None or compression is not None:
            if len(remaining) != 1:
                raise FileError(
                    f"Not a valid AtomFile name (compression/encryption "
                    f"requires exactly one data extension): {name!r}"
                )
            data_extension = remaining[0]
        elif len(remaining) == 1:
            data_extension = remaining[0]
        elif len(remaining) > 1:
            raise FileError(
                f"Not a valid AtomFile name (at most one data extension "
                f"allowed): {name!r}"
            )

        if data_extension is not None:
            if not cls.is_data_extension(data_extension):
                raise FileError(
                    f"Not a valid AtomFile name (invalid data extension "
                    f"{data_extension!r}): {name!r}"
                )

        return atom, data_extension, compression, encryption

    @classmethod
    def is_data_extension(cls, extension: str) -> bool:
        """True if *extension* is a valid data extension: strand grammar,
        and not a compression or encryption extension."""
        return (
            _DATA_EXTENSION_RE.fullmatch(extension) is not None
            and extension not in Compressor.COMPRESSIONS
            and extension != Cipher.EXTENSION
        )

    @classmethod
    def matches(cls, name: str) -> bool:
        """Return True if *name* is a valid AtomFile name, without
        constructing an instance."""
        try:
            cls._parse(name)
        except FileError:
            return False
        return True

    @classmethod
    def build(
        cls,
        folder: "Folder | str",
        atom: Atom,
        data_extension: str | None = None,
        compression: str | None = None,
        encrypted: bool = False,
    ) -> "AtomFile":
        """Build an AtomFile path for *atom* inside *folder*, with an
        optional data extension, compression extension, and encryption
        flag. Does not create the file on disk."""
        name = str(atom)
        if data_extension is not None:
            name += f".{data_extension}"
        if compression is not None:
            name += f".{compression}"
        if encrypted:
            name += f".{Cipher.EXTENSION}"
        return cls(Folder(folder).file(name))

    @property
    def atom(self) -> Atom:
        """The Atom this file's name is built from."""
        atom, _, _, _ = self._parse(self.name)
        return atom

    @property
    def extension(self) -> str | None:  # type: ignore[override]
        """The data extension, or None if this file is extensionless.
        Overrides File.extension, which would otherwise return the last
        extension regardless of whether it's compression/encryption."""
        _, data_extension, _, _ = self._parse(self.name)
        return data_extension

    @property
    def compression(self) -> str | None:
        """The compression extension (``gz``/``bz2``/``xz``), or None."""
        _, _, compression, _ = self._parse(self.name)
        return compression

    @property
    def encryption(self) -> str | None:
        """The encryption extension (``mjc``), or None."""
        _, _, _, encryption = self._parse(self.name)
        return encryption

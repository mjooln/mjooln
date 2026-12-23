# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Path: a str subclass wrapping a normalized, absolute path. Base class
for Folder and File."""

from datetime import datetime, timezone
from typing import Self

import glob
import os
import sys

from mjooln.core import PathError


class Path(str):
    """A ``str`` subclass wrapping a normalized, absolute path: ``~`` is
    expanded and relative paths are resolved, both at construction time.
    Constructing from an instance of the same class raises:
    ``Path(existing_path)`` is an error, ``Path(str(existing_path))``
    is not. An instance of another class converts, e.g.
    ``Path(folder)`` or ``File(atom_file)``."""

    _error: type[OSError] = PathError

    LINUX = "linux"
    WINDOWS = "windows"
    OSX = "osx"

    @classmethod
    def platform(cls):
        """Return the current platform: LINUX, WINDOWS, or OSX."""
        if os.name == "posix":
            return cls.LINUX if "linux" in sys.platform else cls.OSX
        return cls.WINDOWS

    @classmethod
    def _from(cls, value: "Self | str") -> Self:
        """*value* itself if it is already an instance (of this class or a
        subclass), else a new instance from it. For internal use, where a
        parameter takes an instance or a str."""
        return value if isinstance(value, cls) else cls(value)

    def __new__(cls, *args, **kwargs):
        if len(args) == 1 and type(args[0]) is cls:
            article = "an" if cls.__name__[0] in "AEIOU" else "a"
            raise cls._error(
                f"Already {article} {cls.__name__}: {args[0]!r}. Use it as is."
            )

        if None in args:
            raise ValueError("Invalid argument None")

        # Handle empty args
        if not args:
            joined = os.getcwd()
        else:
            joined = os.path.join(*[str(arg) for arg in args])

        # Expand ~ and make absolute
        path_str = cls._normalize(str(joined))

        # Create the Path instance
        return super().__new__(cls, path_str)

    @staticmethod
    def _normalize(path_str: str) -> str:
        """Expand ~ and resolve to an absolute path."""
        if path_str.startswith("~"):
            path_str = os.path.expanduser(path_str)
        if not os.path.isabs(path_str):
            path_str = os.path.abspath(path_str)
        return path_str

    def __repr__(self):
        return f"Path('{self}')"

    def __fspath__(self):
        return str(self)

    @classmethod
    def home(cls):
        """Return the current user's home folder as a Path."""
        return cls(os.path.expanduser("~"))

    @property
    def parent(self):
        """The parent path."""
        return Path(os.path.dirname(str(self)))

    @property
    def name(self) -> str:
        """The final path component (file or folder name)."""
        return os.path.basename(str(self))

    @property
    def suffix(self) -> str:
        """The last extension, including the leading dot (e.g. ``.gz``)."""
        name = self.name
        if not name or name in {".", ".."}:
            return ""
        if name.startswith(".") and name.count(".") == 1:
            return ""
        index = name.rfind(".")
        if index <= 0:
            return ""
        return name[index:]

    @property
    def suffixes(self) -> list[str]:
        """All extensions, in order (e.g. ``['.json', '.gz']``)."""
        name = self.name
        if not name or name in {".", ".."}:
            return []
        if name.startswith("."):
            name = name[1:]
        parts = name.split(".")
        if len(parts) <= 1:
            return []
        return [f".{part}" for part in parts[1:]]

    @property
    def stem(self) -> str:
        """The final path component without its last extension."""
        suffix = self.suffix
        if not suffix:
            return self.name
        return self.name[: -len(suffix)]

    def exists(self) -> bool:
        """True if the path exists on disk."""
        return os.path.exists(self)

    def is_file(self) -> bool:
        """True if the path exists and is a regular file."""
        return os.path.isfile(self)

    def is_dir(self) -> bool:
        """True if the path exists and is a directory."""
        return os.path.isdir(self)

    def mkdir(self, parents: bool = False, exist_ok: bool = False):
        """Create the directory at this path."""
        if parents:
            os.makedirs(self, exist_ok=exist_ok)
        else:
            os.mkdir(self)

    def touch(self, mode: int = 0o666, exist_ok: bool = True):
        """Create an empty file at this path if it doesn't already exist."""
        if not exist_ok and self.exists():
            raise FileExistsError(self)
        flags = os.O_CREAT | os.O_APPEND
        fd = os.open(self, flags, mode)
        os.close(fd)
        os.utime(self, None)

    def unlink(self, missing_ok: bool = False):
        """Delete the file at this path."""
        try:
            os.unlink(self)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def stat(self):
        """Return the ``os.stat_result`` for this path."""
        return os.stat(self)

    def joinpath(self, *other) -> "Path":
        """Join additional path segments onto this path."""
        return Path(self, *other)

    def glob(self, pattern: str):
        """Yield paths under this path matching *pattern*."""
        search = os.path.join(str(self), pattern)
        for p in glob.iglob(search, recursive=True):
            yield Path(p)

    def as_file(self):
        """Return a File with the same path."""
        from mjooln import File

        return File(self)

    def as_folder(self):
        """Return a Folder with the same path."""
        from mjooln import Folder

        return Folder(self)

    def modified(self) -> datetime:
        """Get last modification time as a UTC-aware datetime."""
        return datetime.fromtimestamp(self.stat().st_mtime, tz=timezone.utc)

    def created(self) -> datetime:
        """Get creation time as a UTC-aware datetime (ctime semantics by platform)."""
        return datetime.fromtimestamp(self.stat().st_ctime, tz=timezone.utc)

    def accessed(self) -> datetime:
        """Get last access time as a UTC-aware datetime."""
        return datetime.fromtimestamp(self.stat().st_atime, tz=timezone.utc)

    def size(self) -> int:
        """Get size in bytes."""
        return self.stat().st_size

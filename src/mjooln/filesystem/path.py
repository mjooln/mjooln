# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime, timezone

import glob
import os
import sys


class Path(str):
    """Extended path string with mjooln conventions"""

    LINUX = "linux"
    WINDOWS = "windows"
    OSX = "osx"

    @classmethod
    def platform(cls):
        """Get platform name"""
        if os.name == "posix":
            return cls.LINUX if "linux" in sys.platform else cls.OSX
        return cls.WINDOWS

    def __new__(cls, *args, **kwargs):
        # Handle Path instances (glass pattern)
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]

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
        return cls(os.path.expanduser("~"))

    @property
    def parent(self):
        return Path(os.path.dirname(str(self)))

    @property
    def name(self) -> str:
        return os.path.basename(str(self))

    @property
    def suffix(self) -> str:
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
        suffix = self.suffix
        if not suffix:
            return self.name
        return self.name[: -len(suffix)]

    def exists(self) -> bool:
        return os.path.exists(self)

    def is_file(self) -> bool:
        return os.path.isfile(self)

    def is_dir(self) -> bool:
        return os.path.isdir(self)

    def mkdir(self, parents: bool = False, exist_ok: bool = False):
        if parents:
            os.makedirs(self, exist_ok=exist_ok)
        else:
            os.mkdir(self)

    def touch(self, mode: int = 0o666, exist_ok: bool = True):
        if not exist_ok and self.exists():
            raise FileExistsError(self)
        flags = os.O_CREAT | os.O_APPEND
        fd = os.open(self, flags, mode)
        os.close(fd)
        os.utime(self, None)

    def unlink(self, missing_ok: bool = False):
        try:
            os.unlink(self)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def stat(self):
        return os.stat(self)

    def joinpath(self, *other) -> "Path":
        return Path(self, *other)

    def glob(self, pattern: str):
        search = os.path.join(str(self), pattern)
        for p in glob.iglob(search, recursive=True):
            yield Path(p)

    def as_file(self):
        """
        Create :class:`File` with same path

        :rtype: File
        """
        from mjooln import File

        return File(self)

    def as_folder(self):
        """
        Create :class:`Folder` with same path

        :rtype: Folder
        """
        from mjooln import Folder

        return Folder(self)

    def modified(self) -> datetime:
        """Get last modification time as a UTC-aware datetime"""
        return datetime.fromtimestamp(self.stat().st_mtime, tz=timezone.utc)

    def created(self) -> datetime:
        """Get creation time as a UTC-aware datetime (ctime semantics by platform)"""
        return datetime.fromtimestamp(self.stat().st_ctime, tz=timezone.utc)

    def accessed(self) -> datetime:
        """Get last access time as a UTC-aware datetime"""
        return datetime.fromtimestamp(self.stat().st_atime, tz=timezone.utc)

    def size(self) -> int:
        """Get size in bytes"""
        return self.stat().st_size

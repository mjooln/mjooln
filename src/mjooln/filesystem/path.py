# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from mjooln.primitives.zulu import Zulu

import os
import pathlib
import sys


class Path(str):
    """Extended pathlib.Path with mjooln conventions"""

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
        # Handle empty args
        if not args:
            joined = os.getcwd()
        else:
            joined = os.path.join(*[str(arg) for arg in args])

        # Handle Path instances (glass pattern)
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]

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
        return Path(str(pathlib.Path(str(self)).parent))

    @property
    def name(self) -> str:
        return pathlib.Path(str(self)).name

    @property
    def suffix(self) -> str:
        return pathlib.Path(str(self)).suffix

    @property
    def suffixes(self) -> list[str]:
        return pathlib.Path(str(self)).suffixes

    @property
    def stem(self) -> str:
        return pathlib.Path(str(self)).stem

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
        for p in pathlib.Path(str(self)).glob(pattern):
            yield Path(str(p))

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

    def modified(self) -> Zulu:
        """Get last modification time as Zulu"""
        return Zulu.from_epoch(self.stat().st_mtime)

    def created(self) -> Zulu:
        """Get creation time as Zulu (Windows only, metadata change time on Unix)"""
        return Zulu.from_epoch(self.stat().st_ctime)

    def accessed(self) -> Zulu:
        """Get last access time as Zulu"""
        return Zulu.from_epoch(self.stat().st_atime)

    def size(self) -> int:
        """Get size in bytes"""
        return self.stat().st_size

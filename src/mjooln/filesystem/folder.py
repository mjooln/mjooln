# Copyright (c) 2020 Vemund Halmø Aarstrand
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import os
import shutil
import logging
import tempfile

from mjooln.primitives.strand import Strand

from .path import Path
from mjooln.exception import FolderError, PathError, FileError
from mjooln.primitives import Way


class Folder(Path):
    _logger = logging.getLogger(f"{__name__}.Folder")

    @classmethod
    def home(cls):
        """Get path to user home folder

        :return: Home folder path
        :rtype: Folder
        """
        return Folder(os.path.expanduser("~"))

    @classmethod
    def current(cls):
        """Get current folder path

        Wrapper for ``os.getcwd()``

        :return: Path to current folder
        :rtype: Folder
        """
        return cls(os.getcwd())

    @classmethod
    def temp(cls, prefix: str = 'mjooln_', suffix: str = '') -> "Folder":
        """Create a temporary folder

        Note: Not automatically cleaned up. Use delete() when done.
        """
        tmpdir = tempfile.mkdtemp(prefix=prefix, suffix=suffix)
        return cls(tmpdir)

    @classmethod
    def temp_context(cls, prefix: str = 'mjooln_', suffix: str = ''):
        """Create a temporary folder with context manager (auto-cleanup)

        Usage:
            with Folder.temp_context() as tmp:
                # use tmp folder
                # automatically deleted after
        """
        import contextlib

        @contextlib.contextmanager
        def _ctx():
            tmpdir = tempfile.TemporaryDirectory(prefix=prefix, suffix=suffix)
            try:
                yield cls(tmpdir.name)
            finally:
                tmpdir.cleanup()

        return _ctx()

    def __repr__(self):
        return f"Folder('{self}')"

    def __truediv__(self, other):
        from mjooln import Word

        if isinstance(other, str) or isinstance(other, Word) or isinstance(other, Strand):
            return self.append(other)
        elif isinstance(other, Way):
            return self.append(other.with_separator("/"))
        return NotImplemented

    def __mul__(self, other):
        from mjooln.filesystem import File
        if isinstance(other, str) or isinstance(other, File):
            return self.file(other)
        return NotImplemented

    def __sub__(self, other):
        if isinstance(other, Folder):
            str_self = str(self)
            str_other = str(other)
            if str_self.startswith(str_other):
                new_str = str_self[len(str(other)):]
                if new_str.startswith("/"):
                    new_str = new_str[1:]
                return new_str
            else:
                raise FolderError(
                    f"Cannot subtract folder which is not part of other; "
                    f"This: {str_self};"
                    f"Other: {str_other}; "
                    f"This must start with Other"
                )
        return NotImplemented

    def create(self, exist_ok=True):
        self.mkdir(parents=True, exist_ok=exist_ok)

    def touch(self):  # type: ignore[override]
        """
        Create folder if it does not exist, ignore otherwise
        """
        self.create(exist_ok=True)

    def untouch(self):
        """
        Remove folder if it exists, ignore otherwise

        :raises OSError: If folder exists but is not empty
        """
        self.remove(error_if_not_exists=False)

    @property
    def parent(self):
        """Get parent folder"""
        return Folder(super().parent)

    @property
    def is_hidden(self):
        return self.name.startswith(".")

    def append(self, *args):
        """Append strings or list of strings to current folder"""
        if len(args) == 1:
            arg = args[0]
            if isinstance(arg, list):
                return Folder(self.joinpath(*[str(x) for x in arg]))
            elif isinstance(arg, Way):
                return Folder(self.joinpath(*[str(s) for s in arg.parts()]))
            else:
                return Folder(self.joinpath(str(arg)))
        else:
            return Folder(self.joinpath(*[str(x) for x in args]))

    @property
    def siblings(self):
        fos = self.parent.list_folders()
        return [x for x in fos if x != self]

    @property
    def children(self):
        return self.parent.list_folders()

    def file(self, name: str):
        """
        Create file path in this folder

        :param name: File name
        :type name: str
        :return: File path in this folder
        :rtype: File
        """
        from mjooln import File

        return File(str(self).removesuffix("/") + "/" + name)

    def is_empty(self):
        """Check if folder is empty

        :raise FolderError: If folder does not exist
        :return: True if empty, False if not
        :rtype: bool
        """
        if self.exists():
            return len(list(self.list())) == 0
        else:
            raise FolderError(f"Cannot check if non existent folder is empty: {self}")

    def empty(self):
        """
        Recursively deletes all files and subfolders

        Name of folder is required to verify deleting content

        .. warning:: Be careful. Will delete  all content recursively

        :param name: Folder name as given by :meth:`.Folder.name()`.
            Required to verify deleting all contents
        :type name: str
        :raises FolderError: If folder does not exist, or if ``name`` is not
            an exact match with folder name
        """
        if self.exists():
            for name in os.listdir(self):
                path = os.path.join(self, name)
                if os.path.isfile(path) or os.path.islink(path):
                    os.unlink(path)
                elif os.path.isdir(path):
                    shutil.rmtree(path)
        else:
            raise FolderError(f"Cannot empty a non existent folder: {self}")

    def remove(self, error_if_not_exists: bool = True):
        """
        Remove folder

        :raises OSError: If folder exists but is not empty
        :raises FolderError: If folder does not exist and
            ``error_if_not_exists=True``
        :param error_if_not_exists: If True, method will raise an
            error if the folder already exists
        :type error_if_not_exists: bool
        """
        if self.exists():
            os.rmdir(str(self))
        else:
            if error_if_not_exists:
                raise FolderError(f"Cannot remove a non existent folder: {self}")

    def remove_empty_folders(self):
        """
        Recursively remove empty subfolders
        """
        fo_str = str(self)
        for root, folders, files in os.walk(fo_str):
            if root != fo_str and not folders and not files:
                os.rmdir(root)

    def list(self, pattern: str = "*", recursive: bool = False, files: bool = True, folders: bool = True):
        """
        List folder contents

        Example patterns:

            - ``'*'`` (default) Returns all files and folders except hidden
            - ``'.*`` Returns all hidden files and folders
            - ``'*.txt'`` Return all files ending with 'txt'

        .. note:: For large amounts of files and folders, use the generator
            returned by :meth:`.Folder.walk()` and handle them individually

        :raises FolderError: If folder does not exist
        :param pattern: Pattern to search for
        :param recursive: If True search will include all subfolders and files
        :return: List of :class:`.File` and/or :class:`Folder`
        :rtype: list
        """
        from mjooln import File

        if not self.exists():
            raise FolderError(f"Cannot list non existent folder: {self}")

        if recursive:
            paths = self.glob(f"**/{pattern}")
        else:
            paths = self.glob(pattern)

        fifo_paths: list[File | Folder] = []
        for path in paths:
            try:
                if os.path.isfile(path):
                    if files:
                        fifo_paths.append(File(path))
                elif os.path.isdir(path):
                    if folders:
                        fifo_paths.append(Folder(path))
            except (FileError, PathError, FolderError) as e:
                # TODO: Handle links and other exceptions
                self._logger.warning(f"Skipping path {path} due to error: {e}")
        return fifo_paths

    def list_files(self, pattern="*", recursive=False):
        """
        List all files in this folder matching ``pattern``

        Uses :meth:`.Folder.list()` and then filters out all :class:`.File`
        objects and returns the result

        .. note:: For large amounts of files, use the generator
            returned by :meth:`.Folder.files()` and handle them individually

        :raises FolderError: If folder does not exist
        :param pattern: Pattern to search for
        :param recursive: If True search will include all subfolders and files
        :return: List of :class:`.File` objects
        :rtype: list
        """
        return self.list(pattern=pattern, recursive=recursive, folders=False)

    def list_folders(self, pattern="*", recursive=False):
        """
        List all folders in this folder matching ``pattern``

        Uses :meth:`.Folder.list()` and then filters out all :class:`.Folder`
        objects and returns the result

        .. note:: For large amounts of folders, use the generator
            returned by :meth:`.Folder.folders()` and handle them individually

        :raises FolderError: If folder does not exist
        :param pattern: Pattern to search for
        :param recursive: If True search will include all subfolders and files
        :return: List of :class:`.Folder` objects
        :rtype: list
        """
        return self.list(pattern=pattern, recursive=recursive, files=False)

    def walk(self, include_files: bool = True, include_folders: bool = True, include_hidden: bool = False):
        """
        Generator listing all files and folders in this folder recursively

        :return: Generator object returning :class:`File` or :class:`Folder`
            for each iteration
        :rtype: generator
        """
        from mjooln import File

        for root, fos, fis in os.walk(str(self)):
            if include_folders:
                for x in fos:
                    try:
                        fo = Folder(root, x)
                        if fo.is_hidden and include_hidden:
                            yield fo
                        elif not fo.is_hidden:
                            yield fo
                    except Exception as e:
                        self._logger.warning(f"Skipping folder {x}: {e}")
            if include_files:
                for x in fis:
                    try:
                        fi = File(root, x)
                        if fi.is_hidden and include_hidden:
                            yield fi
                        elif not fi.is_hidden:
                            yield fi
                    except Exception as e:
                        self._logger.warning(f"Skipping file {x}: {e}")

    def files(self, include_hidden: bool = False):
        """
        Generator listing all files in this folder recursively

        Print all files larger than 1 kB in home folder and all subfolders::

            fo = Folder.home()
            for fi in fo.files():
                if fi.size() > 1000:
                    print(fi)

        :return: Generator object returning :class:`File` for each iteration
        :rtype: generator
        """
        return self.walk(include_files=True, include_folders=False, include_hidden=include_hidden)

    def hidden_files(self):
        return (f for f in self.files(include_hidden=True) if f.is_hidden)

    def folders(self, include_hidden: bool = False):
        """
        Generator listing all folders in this folder recursively

        :return: Generator object returning :class:`Folder` for each iteration
        :rtype: generator
        """
        return self.walk(include_files=False, include_folders=True, include_hidden=include_hidden)

    def hidden_folders(self):
        return (f for f in self.folders(include_hidden=True) if f.is_hidden)

    def count(self, files: bool = True, folders: bool = True, include_hidden: bool = False):
        """
        Count number of files and/or folders recursively

        .. note:: Links will also be included

        :param files: Include files in count
        :type files: bool
        :param folders: Include folders in count
        :type folders: bool
        :return: Number of files and/or folders in folder
        :rtype: int
        """
        count = 0
        for root, fos, fis in os.walk(str(self)):
            if folders:
                if include_hidden:
                    count += len(fos)
                else:
                    count += sum(1 for f in fos if not f.startswith("."))
            if files:
                if include_hidden:
                    count += len(fis)
                else:
                    count += sum(1 for f in fis if not f.startswith("."))
        return count

    def count_files(self):
        """
        Count number of files recursively

        .. note:: Links will also be included

        :return: Number of files in folder
        :rtype: int
        """
        return self.count(files=True, folders=False)

    def count_folders(self):
        """
        Count number of folders recursively

        .. note:: Links will also be included

        :return: Number of folders in folder
        :rtype: int
        """
        return self.count(files=False, folders=True)

    def disk_usage(self, include_folders: bool = False, include_files: bool = True):
        """
        Recursively determines disk usage of all contents in folder

        :param include_folders: If True, all folder sizes will be included in
            total, but this is only the folder object and hence a small number.
            Default is therefore False
        :param include_files: If True, all file sizes are included in total.
            Default is obviously True
        :raises FolderError: If folder does not exist
        :return: Disk usage of folder content
        :rtype: int
        """
        if not self.exists():
            raise FolderError(
                f"Cannot determine disk usage of non existent folder: {self}"
            )
        size = 0
        for root, fos, fis in os.walk(str(self)):
            if include_folders:
                for fo in fos:
                    try:
                        size += os.stat(os.path.join(root, fo)).st_size
                    except FileNotFoundError:
                        pass
            if include_files:
                for fi in fis:
                    try:
                        size += os.stat(os.path.join(root, fi)).st_size
                    except FileNotFoundError:
                        pass
        return size

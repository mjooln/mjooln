# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Folder: directory operations built on top of Path."""

import os
import shutil
import logging
import tempfile
from typing import TYPE_CHECKING, List

from .path import Path
from mjooln.core import FolderError, PathError, FileError, Atom

if TYPE_CHECKING:
    from mjooln.filesystem.file import File


class Folder(Path):
    """A Path representing a directory, with creation, listing, and
    recursive operations."""

    _logger = logging.getLogger(f"{__name__}.Folder")
    _error: type[OSError] = FolderError

    @classmethod
    def temp(cls, prefix: str = "mjooln_", suffix: str = "") -> "Folder":
        """Create a temporary folder. Not cleaned up automatically --
        call remove() when done, or use temp_context() instead."""
        tmpdir = tempfile.mkdtemp(prefix=prefix, suffix=suffix)
        return cls(tmpdir)

    @classmethod
    def temp_context(cls, prefix: str = "mjooln_", suffix: str = ""):
        """Create a temporary folder as a context manager; it is deleted
        automatically on exit (``with Folder.temp_context() as tmp: ...``)."""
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
        """``folder / "name"`` appends a path segment, returning a Folder."""
        if isinstance(other, str):
            return self.append(other)
        elif isinstance(other, list):
            return self.append("/".join(str(item) for item in other))
        return NotImplemented

    def relative_to(self, other: "Folder | str") -> str:
        """Return this folder's path relative to *other*. Raises
        FolderError if this folder is not ``other`` or a descendant of
        it (a true path-boundary check, not a string prefix check)."""
        other = Folder._from(other)
        if self == other:
            return ""
        common = os.path.commonpath([str(self), str(other)])
        if common != str(other):
            raise FolderError(
                f"Cannot compute relative path: {self} is not under {other}"
            )
        return os.path.relpath(str(self), str(other))

    def create(self, exist_ok=True):
        """Create the folder, including any missing parent folders."""
        self.mkdir(parents=True, exist_ok=exist_ok)

    def touch(self):  # type: ignore[override]
        """Create the folder if it does not exist; no-op otherwise."""
        self.create(exist_ok=True)

    def untouch(self):
        """Remove the folder if it exists; no-op otherwise. Raises OSError
        if the folder exists but is not empty."""
        self.remove(error_if_not_exists=False)

    @property
    def parent(self):
        """The parent folder."""
        return Folder(super().parent)

    @property
    def is_hidden(self):
        """True if the folder's name starts with a dot."""
        return self.name.startswith(".")

    def append(self, *args):
        """Append one or more path segments (or a list of them) to this
        folder, returning a new Folder."""
        if len(args) == 1:
            arg = args[0]
            if isinstance(arg, list):
                return Folder(self.joinpath(*[str(x) for x in arg]))
            else:
                return Folder(self.joinpath(str(arg)))
        else:
            return Folder(self.joinpath(*[str(x) for x in args]))

    def siblings(self):
        """Return sibling folders (other subfolders of this folder's parent)."""
        fos = self.parent.list_folders()
        return [x for x in fos if x != self]

    def file(self, name: str):
        """Return a File for *name* inside this folder."""
        from mjooln import File

        return File(str(self).removesuffix("/") + "/" + name)

    def folder(self, name: str) -> "Folder":
        """Return a Folder for a single path segment *name* inside this
        folder."""
        return Folder(str(self).removesuffix("/") + "/" + name)

    def is_empty(self):
        """True if the folder has no files or folders (hidden included).
        Raises FolderError if the folder does not exist."""
        if self.exists():
            return len(os.listdir(str(self))) == 0
        else:
            raise FolderError(
                f"Cannot check if non existent folder is empty: {self}"
            )

    def empty(self):
        """Recursively delete all contents of this folder, including
        hidden files and subfolders. The folder itself is not removed.
        Raises FolderError if the folder does not exist.

        Warning: this deletes everything inside, with no confirmation and
        no distinction for hidden entries.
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
        """Remove this folder. Raises OSError if it exists but is not
        empty, and FolderError if it does not exist and
        ``error_if_not_exists`` is True."""
        if self.exists():
            os.rmdir(str(self))
        else:
            if error_if_not_exists:
                raise FolderError(
                    f"Cannot remove a non existent folder: {self}"
                )

    def remove_empty_folders(self):
        """Recursively remove empty subfolders."""
        fo_str = str(self)
        for root, folders, files in os.walk(fo_str):
            if root != fo_str and not folders and not files:
                os.rmdir(root)

    def list(
        self,
        pattern: str = "*",
        recursive: bool = False,
        files: bool = True,
        folders: bool = True,
    ):
        """List folder contents matching *pattern* (default ``"*"``,
        which excludes hidden entries; use ``".*"`` for hidden entries).
        If *recursive*, includes all subfolders and files. Raises
        FolderError if the folder does not exist.

        For large folders, prefer the generator returned by ``walk()``.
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
        """Like list(), but only files."""
        return self.list(pattern=pattern, recursive=recursive, folders=False)

    def list_folders(self, pattern="*", recursive=False):
        """Like list(), but only folders."""
        return self.list(pattern=pattern, recursive=recursive, files=False)

    def walk(
        self,
        include_files: bool = True,
        include_folders: bool = True,
        include_hidden: bool = False,
        include_visible: bool = True,
    ):
        """Generator yielding File/Folder for all contents of this folder,
        recursively."""
        from mjooln import File

        for root, fos, fis in os.walk(str(self)):
            if not include_hidden and include_visible:
                fos[:] = [x for x in fos if not x.startswith(".")]
            elif include_hidden and not include_visible:
                fos[:] = [x for x in fos if x.startswith(".")]
            if include_folders:
                for x in fos:
                    try:
                        fo = Folder(root, x)
                        if fo.is_hidden and include_hidden:
                            yield fo
                        elif not fo.is_hidden and include_visible:
                            yield fo
                    except Exception as e:
                        self._logger.warning(f"Skipping folder {x}: {e}")
            if include_files:
                for x in fis:
                    try:
                        fi = File(root, x)
                        if fi.is_hidden and include_hidden:
                            yield fi
                        elif not fi.is_hidden and include_visible:
                            yield fi
                    except Exception as e:
                        self._logger.warning(f"Skipping file {x}: {e}")

    def files(self, include_hidden: bool = False):
        """Generator yielding all files in this folder, recursively."""
        return self.walk(
            include_files=True,
            include_folders=False,
            include_hidden=include_hidden,
        )

    def folders(self, include_hidden: bool = False):
        """Generator yielding all subfolders of this folder, recursively."""
        return self.walk(
            include_files=False,
            include_folders=True,
            include_hidden=include_hidden,
        )

    def count(  # type: ignore[override]
        self,
        files: bool = True,
        folders: bool = True,
        include_hidden: bool = False,
    ):
        """Count files and/or folders recursively (links included)."""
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

    def disk_usage(
        self, include_folders: bool = False, include_files: bool = True
    ):
        """Recursively determine disk usage of this folder's contents, in
        bytes. Folder entries themselves are tiny and excluded by default
        (``include_folders=False``). Raises FolderError if the folder
        does not exist."""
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

    def atom_files(self, include_hidden: bool = False):
        """Generator yielding AtomFiles in this folder (files whose full
        name matches the AtomFile grammar)."""
        from mjooln.filesystem.atom_file import AtomFile

        for file in self.files(include_hidden=include_hidden):
            if AtomFile.matches(file.name):
                yield AtomFile(file)

    def atoms(self, include_hidden: bool = False):
        """Generator yielding the Atom for each atom file in this folder."""
        for file in self.atom_files(include_hidden=include_hidden):
            yield Atom.parse(file.stub)

    def encrypt(self, key) -> "List[File]":
        """Recursively encrypt every file in this folder to a ``.mjc``
        File (Cipher envelope), replacing the originals. Hidden files and
        folders (e.g. ``.git``, ``.atom``) are left untouched, as are
        already-encrypted files and symbolic links (logged), so an interrupted run can be restarted.
        *key* may be raw/base64 bytes or an unlocked MasterKey. Returns
        the list of new encrypted Files."""
        if not self.exists():
            raise FolderError(f"Cannot encrypt non-existent folder: {self}")
        self._logger.debug(f"Encrypt folder: {self}")
        files = []
        for fi in self.walk(include_hidden=False, include_folders=False):
            if not (not fi.is_encrypted):
                continue
            if os.path.islink(fi):
                self._logger.warning(f"Skipping symbolic link: {fi}")
                continue
            files.append(fi.encrypt(key, delete_original=True))
        return files

    def decrypt(self, key) -> "List[File]":
        """Reverse of encrypt(): recursively decrypt every encrypted file
        in this folder, replacing the encrypted versions. Hidden and
        unencrypted files and symbolic links (logged) are left untouched. Returns the list of new
        decrypted Files."""
        if not self.exists():
            raise FolderError(f"Cannot decrypt non-existent folder: {self}")
        self._logger.debug(f"Decrypt folder: {self}")
        files = []
        for fi in self.walk(include_hidden=False, include_folders=False):
            if not (fi.is_encrypted):
                continue
            if os.path.islink(fi):
                self._logger.warning(f"Skipping symbolic link: {fi}")
                continue
            files.append(fi.decrypt(key, delete_original=True))
        return files

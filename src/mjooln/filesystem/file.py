# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""File: read/write with optional compression and encryption, built on
top of Path."""

import contextlib
import errno
import hashlib
import logging
import os
import shutil
import tempfile
from collections.abc import Callable
from typing import BinaryIO

from mjooln.core.settings import FILESYSTEM__DEFAULT_COMPRESSION

from mjooln.core import FileError
from mjooln.encryption import Cipher, MasterKey
from mjooln.filesystem.compressor import Compressor

from mjooln.filesystem.serializer import Serializer
from mjooln.filesystem.path import Path
from mjooln.filesystem.folder import Folder


class File(Path):
    """A Path representing a file, with read/write, optional streaming
    compression (gz/bz2/xz), and optional AES encryption (requires
    ``pip install mjooln[encryption]``).

    Example::

        fi = File('my_file.txt')
        fi.write('Hello world')
        fi.read()
            'Hello world'

        fi = fi.compress()       # -> my_file.txt.gz (new File instance)
        fi.read()
            'Hello world'

        key = Cipher.generate_key()
        fi = fi.encrypt(key)     # -> my_file.txt.gz.mjc
        fi.read(key=key)
            'Hello world'

    Encryption uses Cipher (AES-256-GCM envelopes, ``.mjc``). *key* may
    be raw/base64 bytes or an unlocked MasterKey. A ``password`` may be
    used instead of a key -- a random per-encryption salt is stored in
    the envelope.
    """

    _logger = logging.getLogger(f"{__name__}.File")
    _error: type[OSError] = FileError

    @classmethod
    def at_home(cls, name: str):
        """Create a file path in the home folder."""
        return Folder.home().file(name)

    @staticmethod
    def _cipher_encrypt(
        data: bytes,
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
    ) -> bytes:
        """Encrypt *data* with a key, MasterKey or password (exactly one)."""
        if key is not None and password is not None:
            raise FileError("Use either key or password, not both.")
        if isinstance(key, MasterKey):
            return key.encrypt(data)
        if key is not None:
            return Cipher.encrypt(data, key)
        if password is not None:
            return Cipher.encrypt_with_password(data, password)
        raise FileError("key or password missing")

    @staticmethod
    def _cipher_decrypt(
        data: bytes,
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
    ) -> bytes:
        """Decrypt *data* with a key, MasterKey or password (exactly one)."""
        if key is not None and password is not None:
            raise FileError("Use either key or password, not both.")
        if isinstance(key, MasterKey):
            return key.decrypt(data)
        if key is not None:
            return Cipher.decrypt(data, key)
        if password is not None:
            return Cipher.decrypt_with_password(data, password)
        raise FileError("key or password missing")

    def __new__(cls, *args, **kwargs) -> "File":
        """Create a new File instance. Raises FileError if given an
        existing File."""
        # Handle empty args - not typical for File but for consistency
        if not args:
            raise FileError("File requires a name or path argument")

        # Let the parent Path class handle the rest
        self = super().__new__(cls, *args, **kwargs)
        return self  # type: ignore[return-value]

    def __repr__(self):
        return f"File('{self}')"

    @property
    def is_hidden(self):
        """True if the file's name starts with a dot."""
        return self.name.startswith(".")

    @property
    def extensions(self) -> list[str]:
        """All extensions, without the leading dot (e.g. ``['json', 'gz']``)."""
        return [x.removeprefix(".") for x in self.suffixes]

    @property
    def extension(self) -> str | None:
        """The last extension, without the leading dot, or None if there isn't one."""
        if self.suffix:
            return self.extensions[-1]
        else:
            return None

    @property
    def is_encrypted(self):
        """True if the file name ends with the Cipher envelope extension
        (``.mjc``)."""
        return self.extension == Cipher.EXTENSION

    @property
    def is_compressed(self):
        """True if the file name ends with a known compression extension."""
        for ext in self.extensions:
            if ext in Compressor.COMPRESSIONS:
                return True
        return False

    @property
    def stub(self) -> str:
        """Base filename without any extensions (or leading dot if hidden)."""
        # For .hidden_file.json.gz.mjc -> hidden_file
        # For my_file.json.gz.mjc -> my_file
        name = self.name
        if self.is_hidden:
            name = name[1:]  # Remove leading dot
        return name.split(".")[0]

    def touch(self):  # type: ignore[override]
        """Create an empty file (and parent folder) if it doesn't already exist."""
        self.folder.touch()
        super().touch(exist_ok=True)

    def untouch(self, ignore_if_not_empty=False):
        """Delete the file if it exists and is empty. Raises FileError if
        it is not empty, unless ``ignore_if_not_empty`` is True."""
        if self.exists():
            if self.size() == 0:
                self.delete()
            else:
                if not ignore_if_not_empty:
                    raise FileError(
                        f"Cannot untouch file "
                        f"that is not empty: {self}; "
                        f"Use delete() to delete a non-empty file"
                    )

    def checksum(self, algorithm: str = "sha256") -> str:
        """Return the hex digest of the file's contents using *algorithm*
        (e.g. ``sha256``, ``sha512``, ``blake2b``, ``md5``)."""
        if not self.exists():
            raise FileError(
                f"Cannot make checksum if file does not exist: {self}"
            )

        hash_obj = hashlib.new(algorithm)
        with open(self, "rb") as file:
            for chunk in iter(lambda: file.read(4096), b""):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()

    # Convenience properties/methods for common algorithms
    @property
    def sha256(self) -> str:
        """SHA-256 checksum of the file's contents."""
        return self.checksum("sha256")

    @property
    def sha512(self) -> str:
        """SHA-512 checksum of the file's contents."""
        return self.checksum("sha512")

    def siblings(self):
        """Yield other files in the same folder."""
        for fi in self.folder.list_files():
            if fi != self:
                yield fi

    def new_sibling(self, name):
        """Return a File for *name* in the same folder as this file."""
        return self.folder.file(name)

    def delete(self, missing_ok: bool = False):
        """Delete the file. Raises FileError if it does not exist, unless
        ``missing_ok`` is True."""
        if self.exists():
            self._logger.debug(f"Delete file: {self}")
            self.unlink()
        elif not missing_ok:
            raise FileError(f"Tried to delete file that doesn't exist: {self}")

    def write(
        self,
        data,
        mode="w",
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
        **kwargs,
    ):
        """Write *data* to the file. For encryption (file name has the
        ``.mjc`` extension), pass either ``key`` (raw/base64 bytes or a
        MasterKey) or ``password`` (not both); raises FileError
        otherwise. *mode* ``"a"`` appends, also to a compressed file;
        appending to an encrypted file raises FileError."""
        if self.is_encrypted and "a" in mode:
            raise FileError(
                f"Cannot append to an encrypted file: {self}. Read it, "
                f"add to the content and write it again."
            )
        self.folder.touch()
        if self.is_encrypted:
            if not isinstance(data, bytes):
                data = data.encode()
            if self.is_compressed:
                tool = Compressor.tool_for_path(self)
                assert tool is not None  # guaranteed by is_compressed above
                data = Compressor.compress_bytes(data, tool=tool)
            self._write(
                self._cipher_encrypt(data, key=key, password=password),
                mode="wb",
            )
        elif self.is_compressed:
            self._write_compressed(data, mode=mode)
        else:
            self._write(data, mode=mode)

    def write_json(
        self,
        data: dict,
        human: bool = False,
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
        **kwargs,
    ):
        """Serialize *data* to JSON and write it (see write() for the
        key/password rules). If *human*, format for readability."""
        data = Serializer.json_dumps(data, human=human)
        self.write(data, mode="w", key=key, password=password)

    def write_yaml(
        self,
        data: dict,
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
        **kwargs,
    ):
        """Serialize *data* to YAML and write it (see write() for the
        key/password rules). Requires ``pip install mjooln[yaml]``."""
        yaml_str = Serializer.yaml_dumps(data)
        self.write(yaml_str, mode="w", key=key, password=password)

    def _write(self, data, mode="w"):
        with open(self, mode=mode) as f:
            f.write(data)

    # TODO: Implement new compression methods, with memory limit not implemented
    def _write_compressed(self, content, mode="w"):
        if not isinstance(content, bytes):
            content = content.encode()
        tool = Compressor.tool_for_path(self)
        assert tool is not None  # guaranteed by is_compressed above
        # Appending adds a new compressed stream; gzip, bz2 and lzma all
        # read concatenated streams as one.
        binary = mode.replace("b", "").replace("t", "") + "b"
        with Compressor.COMPRESSION_TOOL[tool].open(self, mode=binary) as f:
            f.write(content)

    @staticmethod
    def _is_binary(mode):
        return "b" in mode

    def read(
        self,
        mode="r",
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
        *args,
        **kwargs,
    ):
        """Read and return the file's contents (str, or bytes if *mode*
        is binary). For an encrypted file, pass either ``key`` (raw/
        base64 bytes or a MasterKey) or ``password`` (not both); raises
        FileError otherwise, or if the file does not exist."""
        if not self.exists():
            raise FileError(
                f"Cannot read from file that does not exist: {self}"
            )
        if self.is_encrypted:
            decrypted = self._cipher_decrypt(
                self._read(mode="rb"), key=key, password=password
            )
            if self.is_compressed:
                tool = Compressor.tool_for_path(self)
                assert tool is not None  # guaranteed by is_compressed above
                decrypted = Compressor.decompress_bytes(decrypted, tool=tool)
            if "b" not in mode:
                return decrypted.decode()
            return decrypted

        if self.is_compressed:
            data = self._read_compressed(mode=mode)
            if "b" not in mode:
                data = data.decode()
        else:
            data = self._read(mode=mode)

        return data

    def read_json(
        self,
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
        **kwargs,
    ):
        """Read the file and parse it as JSON, returning a dict (see
        read() for the key/password rules)."""
        data = self.read(mode="r", key=key, password=password)
        return Serializer.json_loads(data)

    def read_yaml(
        self,
        key: "bytes | MasterKey | None" = None,
        password: str | None = None,
        **kwargs,
    ):
        """Read the file and parse it as YAML, returning a dict (see
        read() for the key/password rules). Requires
        ``pip install mjooln[yaml]``."""
        data = self.read(mode="r", key=key, password=password)
        return Serializer.yaml_loads(data)

    def _read(self, mode="r"):
        with open(self, mode=mode) as f:
            return f.read()

    def read_lines(self, num_lines: int | None = None, strip: bool = True):
        """Yield lines from the file, up to *num_lines* if given."""
        count = 0
        with open(self) as f:
            for ln in f:
                if strip:
                    ln = ln.strip()
                yield ln
                count += 1
                if num_lines is not None and count >= num_lines:
                    break

    def _read_compressed(self, mode="rb"):
        tool = Compressor.tool_for_path(self)
        assert tool is not None  # guaranteed by is_compressed above
        with Compressor.COMPRESSION_TOOL[tool].open(self, mode=mode) as f:
            return f.read()

    @property
    def folder(self) -> Folder:
        """The Folder containing this file."""
        return Folder(self.parent)

    @staticmethod
    def _check_part(kind: str, part: str) -> None:
        if not part or "." in part or "/" in part or os.sep in part:
            raise FileError(
                f"Invalid {kind} {part!r}: must be non-empty, without "
                f"periods or path separators"
            )

    @classmethod
    def new(
        cls,
        folder: "Folder | str",
        stub: str,
        *extensions: str,
        hidden: bool = False,
    ) -> "File":
        """Return the file ``[.]<stub>[.<ext>...]`` in *folder*. The stub
        and each extension must be non-empty and contain no periods or
        path separators. Only builds the path; nothing is created on
        disk (use ``touch()`` or ``write()`` for that)."""
        stub = str(stub)
        cls._check_part("stub", stub)
        for ext in extensions:
            cls._check_part("extension", ext)
        name = ".".join([stub, *extensions])
        if hidden:
            name = "." + name
        return cls(str(Folder._from(folder).file(name)))

    def _with_parts(
        self,
        target: "File | str | None",
        folder: "Folder | str | None",
        stub: str | None,
        extensions: "list[str] | tuple[str, ...] | None",
        hidden: bool | None,
    ) -> "File":
        """Resolve the target of a move or copy: start from *target* (a
        full path) or this file, then replace the parts given."""
        base = File(str(target)) if target is not None else File(str(self))
        if base.is_dir():
            raise FileError(
                f"Target is a folder, not a file path: {base}. Give the "
                f"full file path, or use folder="
            )
        new_folder = Folder._from(folder) if folder is not None else base.folder
        new_stub = str(stub) if stub is not None else base.stub
        new_exts = (
            list(extensions) if extensions is not None else base.extensions
        )
        new_hidden = hidden if hidden is not None else base.is_hidden
        return File.new(new_folder, new_stub, *new_exts, hidden=new_hidden)

    def _same_kind(self, path: "File") -> "File":
        """Wrap a move/copy result. Subclasses keep their own type when
        the new name allows it."""
        return path

    def _prepare_target(self, new_file: "File", overwrite: bool) -> None:
        if not self.exists():
            raise FileError(f"File does not exist: {self}")
        if new_file == self:
            raise FileError(f"Target is the same file: {self}")
        if new_file.exists() and not overwrite:
            raise FileError(
                f"Target file exists: {new_file}. Use overwrite=True to "
                f"allow overwrite"
            )
        new_file.folder.touch()

    def _replace_with(
        self,
        write: Callable[[BinaryIO], object],
        mode_source: "File | None" = None,
        exclusive: bool = False,
    ) -> None:
        """Replace this file with what *write* writes to a binary stream.
        The content goes to a new temporary file next to this one, with
        a random name, created exclusively and readable by the owner
        only. It is synced and then renamed into place, so this file
        never holds partial content, and a symlink at this path or at
        the temporary path is never followed. The result gets the
        permissions of *mode_source* if given, else stays owner-only.
        With *exclusive*, this file must not exist: if it does, or another
        writer creates it first, FileError is raised and nothing is
        replaced (see ``_place_exclusive``)."""
        self.folder.touch()
        fd, tmp = tempfile.mkstemp(
            dir=str(self.folder), prefix=f".{self.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "wb") as f:
                write(f)
                f.flush()
                os.fsync(f.fileno())
            if mode_source is not None:
                shutil.copymode(mode_source, tmp)
            if exclusive:
                self._place_exclusive(tmp)
            else:
                os.replace(tmp, self)
        except BaseException:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
            raise

    # Errors from os.link meaning the file system has no hard links here
    _NO_HARD_LINKS = {errno.EPERM, errno.EACCES, errno.EMLINK, errno.EXDEV}
    _NO_HARD_LINKS |= {getattr(errno, n) for n in ("ENOTSUP", "EOPNOTSUPP")}

    def _exists_error(self) -> FileError:
        return FileError(
            f"Target file exists: {self}. Use overwrite=True to allow overwrite"
        )

    def _refuse_existing(self, overwrite: bool) -> None:
        """Raise FileError early if this file (or a link here) exists and
        *overwrite* is False. The write itself is exclusive as well, so
        this only saves work; it is not the guard."""
        if not overwrite and os.path.lexists(self):
            raise self._exists_error()

    def _place_exclusive(self, source: str) -> None:
        """Give the file *source* this file's name, only if the name is
        free, then remove *source*. A hard link does both checks in one
        system call, so of two writers exactly one succeeds; the other
        gets FileError and this file is left as the winner wrote it. An
        existing symbolic link at this path counts as taken. Where hard
        links are not supported, the name is reserved by creating an
        empty file exclusively and then replaced; a reader may then see
        the empty file briefly."""
        try:
            os.link(source, self)
        except FileExistsError:
            raise self._exists_error() from None
        except OSError as e:
            if e.errno not in self._NO_HARD_LINKS:
                raise
            self._reserve()
            os.replace(source, self)
        else:
            os.unlink(source)

    def _reserve(self) -> None:
        """Create this file empty, failing if the name is taken."""
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            os.close(os.open(self, flags, 0o600))
        except FileExistsError:
            raise self._exists_error() from None

    def _refuse_link(self, action: str) -> None:
        """Raise FileError if this file is a symbolic link."""
        if os.path.islink(self):
            raise FileError(f"Will not {action} a symbolic link: {self}")

    def _open_source(self, action: str) -> BinaryIO:
        """Open this file for binary reading without following a symbolic
        link: the check and the open are one system call where the
        platform has ``O_NOFOLLOW``, so the file cannot be swapped for a
        link in between. Raises FileError if it is a link."""
        self._refuse_link(action)
        nofollow = getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self, os.O_RDONLY | nofollow)
        except OSError as e:
            if e.errno == errno.ELOOP:
                raise FileError(
                    f"Will not {action} a symbolic link: {self}"
                ) from e
            raise
        return os.fdopen(fd, "rb")

    def _copy_via_temp(self, new_file: "File", exclusive: bool = False) -> None:
        """Copy to *new_file* through a temporary file (see
        ``_replace_with``), keeping this file's permissions."""

        def write(out: BinaryIO) -> None:
            with self._open_source("copy") as src:
                shutil.copyfileobj(src, out)

        new_file._replace_with(write, mode_source=self, exclusive=exclusive)

    def move(
        self,
        target: "File | str | None" = None,
        *,
        folder: "Folder | str | None" = None,
        stub: str | None = None,
        extensions: "list[str] | tuple[str, ...] | None" = None,
        hidden: bool | None = None,
        overwrite: bool = False,
    ) -> "File":
        """Move (or rename) the file and return the new File.

        *target* is the full new path (str or File). The keywords replace
        single parts of the name, on top of *target* or, without it, of
        this file: *folder*, *stub*, *extensions* (replaces all of them;
        ``[]`` removes them) and *hidden*. For example
        ``fi.move(stub="new")`` renames in place, and
        ``fi.move(hidden=True)`` hides the file. Missing folders are
        created. Raises FileError if the file does not exist, the target
        is this file, or the target exists and *overwrite* is False.
        Without *overwrite* the target is created exclusively: if another
        writer creates it first, FileError is raised and this file stays."""
        self._refuse_link("move")
        new_file = self._with_parts(target, folder, stub, extensions, hidden)
        self._prepare_target(new_file, overwrite)
        if overwrite:
            self._move_replacing(new_file)
        else:
            self._move_exclusive(new_file)
        self._logger.debug(f"Moved {self} to {new_file}")
        return self._same_kind(new_file)

    def _move_replacing(self, new_file: "File") -> None:
        try:
            os.replace(self, new_file)
        except OSError as e:
            if e.errno != errno.EXDEV:
                raise
            # Different file system: copy safely, then remove the source
            self._copy_via_temp(new_file)
            self.unlink()

    def _move_exclusive(self, new_file: "File") -> None:
        try:
            os.link(self, new_file)
        except FileExistsError:
            raise new_file._exists_error() from None
        except OSError as e:
            if e.errno not in self._NO_HARD_LINKS:
                raise
            # Other file system or no hard links: copy, then remove
            self._copy_via_temp(new_file, exclusive=True)
        self.unlink()

    def copy(
        self,
        target: "File | str | None" = None,
        *,
        folder: "Folder | str | None" = None,
        stub: str | None = None,
        extensions: "list[str] | tuple[str, ...] | None" = None,
        hidden: bool | None = None,
        overwrite: bool = False,
    ) -> "File":
        """Copy the file and return the copy. Arguments as for
        ``move()``. The copy is written to a temporary file in the target
        folder first and then renamed, so the target never holds a
        partial copy. Without *overwrite* the target is created
        exclusively, as for ``move()``."""
        self._refuse_link("copy")
        new_file = self._with_parts(target, folder, stub, extensions, hidden)
        self._prepare_target(new_file, overwrite)
        self._copy_via_temp(new_file, exclusive=not overwrite)
        self._logger.debug(f"Copied {self} to {new_file}")
        return self._same_kind(new_file)

    def compress(
        self,
        tool: str = FILESYSTEM__DEFAULT_COMPRESSION,
        delete_original: bool = False,
        overwrite: bool = False,
    ):
        """Compress the file to a new File ``<name>.<tool>`` using *tool*
        (``gz``/``bz2``/``xz``, default from settings). The original is
        kept unless *delete_original*; it is deleted only after the new
        file is complete. Raises FileError if already compressed or
        encrypted, or if the new file exists and *overwrite* is False."""
        if self.is_compressed:
            raise FileError(f"File already compressed: {self}")
        if self.is_encrypted:
            raise FileError(
                f"Cannot compress encrypted file: {self}. Decrypt file first"
            )
        self._refuse_link("compress")
        self._logger.debug(f"Compress file: {self}")
        new_file = File(f"{self}.{tool}")
        new_file._refuse_existing(overwrite)

        def write(out: BinaryIO) -> None:
            with self._open_source("compress") as src:
                with Compressor.COMPRESSION_TOOL[tool].open(out, "wb") as dst:
                    shutil.copyfileobj(src, dst)

        new_file._replace_with(write, mode_source=self, exclusive=not overwrite)
        if delete_original:
            self.delete()
        return new_file

    def decompress(
        self, delete_original: bool = False, overwrite: bool = False
    ):
        """Decompress the file to a new File, its name without the
        compression extension. The original is kept unless
        *delete_original*; it is deleted only after the new file is
        complete. Raises FileError if not compressed, if encrypted, or if
        the new file exists and *overwrite* is False."""
        if not self.is_compressed:
            raise FileError(f"File is not compressed: {self}")
        if self.is_encrypted:
            raise FileError(
                f"Cannot decompress encrypted file: {self}. Decrypt file first."
            )
        self._refuse_link("decompress")
        self._logger.debug(f"Decompress file: {self}")
        # The compression extension must be the last extension on a
        # non-encrypted file.
        comp_ext = self.extension
        assert comp_ext is not None  # guaranteed by is_compressed above
        new_file = File(str(self).removesuffix(f".{comp_ext}"))
        new_file._refuse_existing(overwrite)

        def write(out: BinaryIO) -> None:
            with self._open_source("decompress") as raw:
                with Compressor.COMPRESSION_TOOL[comp_ext].open(
                    raw, "rb"
                ) as src:
                    shutil.copyfileobj(src, out)

        new_file._replace_with(write, mode_source=self, exclusive=not overwrite)
        if delete_original:
            self.delete()
        return new_file

    def encrypt(
        self,
        key: "bytes | MasterKey | None" = None,
        delete_original: bool = False,
        overwrite: bool = False,
    ):
        """Encrypt the file to a new ``.mjc`` File (Cipher envelope).
        The original is kept unless *delete_original*; it is deleted only
        after the new file is complete. Raises FileError if the new file
        exists and *overwrite* is False. *key* may be raw/base64 bytes
        or an unlocked MasterKey. The new file is written through a
        temporary file and keeps this file's permissions. Raises
        FileError if already encrypted, or if this file is a symbolic
        link."""
        if key is None:
            raise FileError("key missing, cannot encrypt")
        if self.is_encrypted:
            raise FileError(f"File is already encrypted: {self}")
        self._refuse_link("encrypt")
        self._logger.debug(f"Encrypt file: {self}")
        encrypted_file = File(f"{self}.{Cipher.EXTENSION}")
        encrypted_file._refuse_existing(overwrite)
        with self._open_source("encrypt") as src:
            encrypted = self._cipher_encrypt(src.read(), key=key)
        encrypted_file._replace_with(
            lambda out: out.write(encrypted),
            mode_source=self,
            exclusive=not overwrite,
        )
        if delete_original:
            self.delete()
        return encrypted_file

    def decrypt(
        self,
        key: "bytes | MasterKey | None" = None,
        delete_original: bool = False,
        overwrite: bool = False,
    ):
        """Decrypt the file to a new File. The encrypted original is
        kept unless *delete_original*; it is deleted only after the new
        file is complete, and the new file must not exist unless
        *overwrite*. The new file is this file's name without
        the trailing ``.mjc``, in the same folder, written through a
        temporary file with this file's permissions. Raises FileError if
        not encrypted, or if this file is a symbolic link."""
        if key is None:
            raise FileError("key missing, cannot decrypt")
        if not self.is_encrypted:
            raise FileError(f"File is not encrypted: {self}")

        self._refuse_link("decrypt")
        self._logger.debug(f"Decrypt file: {self}")
        decrypted_file = self.folder.file(
            self.name.removesuffix("." + Cipher.EXTENSION)
        )
        decrypted_file._refuse_existing(overwrite)
        with self._open_source("decrypt") as src:
            decrypted = self._cipher_decrypt(src.read(), key=key)
        decrypted_file._replace_with(
            lambda out: out.write(decrypted),
            mode_source=self,
            exclusive=not overwrite,
        )
        if delete_original:
            self.delete()
        return decrypted_file

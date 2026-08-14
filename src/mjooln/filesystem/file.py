# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""File: read/write with optional compression and encryption, built on
top of Path."""

import gzip
import hashlib
import logging
import os
import shutil
import warnings

from mjooln.core.settings import (
    ENCRYPTION__SALT,
    ENCRYPTION__DEFAULT,
    ENCRYPTION__CIPHER,
)

from mjooln.core import FileError
from mjooln.encryption import Cipher, Crypt, MasterKey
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
    the envelope. Legacy ``.aes`` files (Crypt/Fernet) can still be read
    and decrypted, with a DeprecationWarning.
    """

    _salt = ENCRYPTION__SALT

    _logger = logging.getLogger(f"{__name__}.File")

    @classmethod
    def at_home(cls, name: str):
        """Create a file path in the home folder."""
        return Folder.home().file(name)

    @classmethod
    def _crypt_key(
        cls,
        crypt_key: "bytes | MasterKey | None" = None,
        password: str | None = None,
    ):
        """Resolve a legacy crypt_key from either a crypt_key or a
        password (not both)."""
        if crypt_key is None and password is None:
            raise FileError("key or password missing")
        elif crypt_key is not None and password is not None:
            raise FileError("Use either key or password, not both.")
        if crypt_key is not None:
            if isinstance(crypt_key, MasterKey):
                raise FileError(
                    f"MasterKey requires the new encryption format "
                    f"(.{ENCRYPTION__CIPHER}), not legacy "
                    f".{ENCRYPTION__DEFAULT}"
                )
            return crypt_key
        elif password is not None:
            return Crypt.key_from_password(cls._salt, password)
        else:
            raise FileError("FATAL: This should be unreachable")

    @staticmethod
    def _resolve_key(key, crypt_key):
        """Resolve *key* from key or the deprecated crypt_key alias."""
        if crypt_key is not None:
            warnings.warn(
                "The 'crypt_key' argument is deprecated; use 'key'",
                DeprecationWarning,
                stacklevel=3,
            )
            if key is not None:
                raise FileError(
                    "Use either key or crypt_key (deprecated), not both"
                )
            return crypt_key
        return key

    def _warn_legacy(self):
        """Emit the legacy .aes format deprecation warning."""
        warnings.warn(
            f"The '{ENCRYPTION__DEFAULT}' encryption format is "
            f"deprecated; new encryption uses "
            f"'{ENCRYPTION__CIPHER}' (Cipher envelopes)",
            DeprecationWarning,
            stacklevel=3,
        )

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
        """Create a new File instance (glass pattern: an existing File is
        returned unchanged)."""
        # Handle empty args - not typical for File but for consistency
        if not args:
            raise FileError("File requires a name or path argument")

        # Glass pattern - if already a File instance, return it
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]  # type: ignore[return-value]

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
        """True if the file name has an encryption extension
        (``.mjc``, or legacy ``.aes``)."""
        return (
            ENCRYPTION__CIPHER in self.extensions
            or ENCRYPTION__DEFAULT in self.extensions
        )

    @property
    def _is_cipher(self):
        """True if the file name has the Cipher envelope extension."""
        return ENCRYPTION__CIPHER in self.extensions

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
        # For .hidden_file.json.gz.aes -> hidden_file
        # For my_file.json.gz.aes -> my_file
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
        crypt_key: bytes | None = None,
        password: str | None = None,
        **kwargs,
    ):
        """Write *data* to the file. For encryption (file name has the
        ``.mjc`` or legacy ``.aes`` extension), pass either ``key`` (raw/
        base64 bytes or a MasterKey) or ``password`` (not both); raises
        FileError otherwise. ``crypt_key`` is a deprecated alias for
        ``key``."""
        key = self._resolve_key(key, crypt_key)
        self.folder.touch()
        if self._is_cipher:
            if not isinstance(data, bytes):
                data = data.encode()
            if self.is_compressed:
                data = gzip.compress(data)
            self._write(
                self._cipher_encrypt(data, key=key, password=password),
                mode="wb",
            )
        elif self.is_encrypted:
            self._warn_legacy()
            legacy_key = self._crypt_key(crypt_key=key, password=password)
            if self.is_compressed:
                self._write_compressed_and_encrypted(data, crypt_key=legacy_key)
            else:
                self._write_encrypted(data, crypt_key=legacy_key)
        elif self.is_compressed:
            self._write_compressed(data)
        else:
            self._write(data, mode=mode)

    def write_json(
        self,
        data: dict,
        human: bool = False,
        key: "bytes | MasterKey | None" = None,
        crypt_key: bytes | None = None,
        password: str | None = None,
        **kwargs,
    ):
        """Serialize *data* to JSON and write it (see write() for the
        key/password rules). If *human*, format for readability."""
        data = Serializer.json_dumps(data, human=human)
        self.write(
            data, mode="w", key=key, crypt_key=crypt_key, password=password
        )

    def write_yaml(
        self,
        data: dict,
        key: "bytes | MasterKey | None" = None,
        crypt_key: bytes | None = None,
        password: str | None = None,
        **kwargs,
    ):
        """Serialize *data* to YAML and write it (see write() for the
        key/password rules). Requires ``pip install mjooln[yaml]``."""
        yaml_str = Serializer.yaml_dumps(data)
        self.write(
            yaml_str,
            mode="w",
            key=key,
            crypt_key=crypt_key,
            password=password,
        )

    def _write(self, data, mode="w"):
        with open(self, mode=mode) as f:
            f.write(data)

    # TODO: Implement new compression methods, with memory limit not implemented
    def _write_compressed(self, content):
        if not isinstance(content, bytes):
            content = content.encode()
        with gzip.open(self, mode="wb") as f:
            f.write(content)

    def _write_encrypted(self, content, crypt_key=None):
        if not isinstance(content, bytes):
            content = content.encode()
        with open(self, mode="wb") as f:
            f.write(Crypt.encrypt(content, crypt_key))

    def _write_compressed_and_encrypted(self, content, crypt_key=None):
        if not isinstance(content, bytes):
            content = content.encode()
        with gzip.open(self, mode="wb") as f:
            f.write(Crypt.encrypt(content, crypt_key))

    @staticmethod
    def _is_binary(mode):
        return "b" in mode

    def read(
        self,
        mode="r",
        key: "bytes | MasterKey | None" = None,
        crypt_key: bytes | None = None,
        password: str | None = None,
        *args,
        **kwargs,
    ):
        """Read and return the file's contents (str, or bytes if *mode*
        is binary). For an encrypted file, pass either ``key`` (raw/
        base64 bytes or a MasterKey) or ``password`` (not both); raises
        FileError otherwise, or if the file does not exist. ``crypt_key``
        is a deprecated alias for ``key``."""
        key = self._resolve_key(key, crypt_key)
        if not self.exists():
            raise FileError(
                f"Cannot read from file that does not exist: {self}"
            )
        if self._is_cipher:
            decrypted = self._cipher_decrypt(
                self._read(mode="rb"), key=key, password=password
            )
            if self.is_compressed:
                decrypted = gzip.decompress(decrypted)
            if "b" not in mode:
                return decrypted.decode()
            return decrypted

        if self.is_encrypted:
            self._warn_legacy()
            legacy_key = self._crypt_key(crypt_key=key, password=password)
            if self.is_compressed:
                data = self._read_compressed_and_encrypted(legacy_key)
            else:
                data = self._read_encrypted(crypt_key=legacy_key)
            if "b" not in mode:
                data = data.decode()
        elif self.is_compressed:
            data = self._read_compressed(mode=mode)
            if "b" not in mode:
                data = data.decode()
        else:
            data = self._read(mode=mode)

        return data

    def read_json(
        self,
        key: "bytes | MasterKey | None" = None,
        crypt_key: bytes | None = None,
        password: str | None = None,
        **kwargs,
    ):
        """Read the file and parse it as JSON, returning a dict (see
        read() for the key/password rules)."""
        data = self.read(
            mode="r", key=key, crypt_key=crypt_key, password=password
        )
        return Serializer.json_loads(data)

    def read_yaml(
        self,
        key: "bytes | MasterKey | None" = None,
        crypt_key: bytes | None = None,
        password: str | None = None,
        **kwargs,
    ):
        """Read the file and parse it as YAML, returning a dict (see
        read() for the key/password rules). Requires
        ``pip install mjooln[yaml]``."""
        data = self.read(
            mode="r", key=key, crypt_key=crypt_key, password=password
        )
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
        with gzip.open(self, mode=mode) as f:
            return f.read()

    def _read_encrypted(self, crypt_key):
        data = self._read(mode="rb")
        decrypted = Crypt.decrypt(data, crypt_key)
        return decrypted

    def _read_compressed_and_encrypted(self, crypt_key):
        with gzip.open(self, mode="rb") as f:
            data = f.read()
        decrypted = Crypt.decrypt(data, crypt_key)
        return decrypted

    def rename(self, new_name: str) -> "File":
        """Rename the file on disk (in place) to *new_name* and return
        the new File."""
        if "/" in new_name:
            new_path = File(new_name)
        else:
            new_path = self.folder * new_name
        os.rename(self, new_path)
        return new_path

    @property
    def folder(self) -> Folder:
        """The Folder containing this file."""
        return Folder(self.parent)

    def move(self, new_folder: Folder, new_name=None, overwrite: bool = False):
        """Move the file to *new_folder*, optionally renaming it. Raises
        FileError if the file does not exist, or if the target already
        exists and ``overwrite`` is False."""
        if not self.exists():
            raise FileError(f"Cannot move non existent file: {self}")
        new_folder.touch()
        if new_name:
            new_file = new_folder * new_name
        else:
            new_file = new_folder * self.name
        if not overwrite and new_file.exists():
            raise FileError(
                "Target file already exists. Use overwrite=True to allow overwrite"
            )
        shutil.move(self, new_file)
        return new_file

    def copy(
        self,
        new_folder: str | Folder,
        new_name: str | None = None,
        overwrite: bool = False,
    ):
        """Copy the file to *new_folder*, optionally under *new_name*.
        Raises FileError if copying to the same folder under the same
        name, or if the target exists and ``overwrite`` is False."""
        new_folder = Folder(new_folder)
        if self.folder == new_folder and new_name is None:
            raise FileError(
                f"Cannot copy a file to the same folder: {new_folder}"
            )
        new_folder.touch()
        if new_name:
            new_file = new_folder * new_name
        else:
            new_file = new_folder * self.name
        if not overwrite and new_file.exists():
            raise FileError(
                f"Target file exists: {new_file}; Use overwrite=True to allow overwrite"
            )
        shutil.copyfile(self, new_file)
        return new_file

    def compress(self, delete_original: bool = True):
        """Compress the file to a new ``.gz`` File, deleting the original
        by default. Raises FileError if already compressed or encrypted."""
        if self.is_compressed:
            raise FileError(f"File already compressed: {self}")
        if self.is_encrypted:
            raise FileError(
                f"Cannot compress encrypted file: {self}. Decrypt file first"
            )
        self._logger.debug(f"Compress file: {self}")
        new_file = File(f"{self}.gz")
        if new_file.exists():
            self._logger.warning(f"Overwrite existing gz-file: {new_file}")
        Compressor.compress_file(self, new_file)
        if delete_original:
            self.delete()
        return new_file

    def decompress(
        self, delete_original: bool = True, replace_if_exists: bool = True
    ):
        """Decompress the file to a new File, deleting the compressed
        original by default. Raises FileError if not compressed, if
        encrypted, or if the target exists and ``replace_if_exists`` is
        False."""
        if not self.is_compressed:
            raise FileError(f"File is not compressed: {self}")
        if self.is_encrypted:
            raise FileError(
                f"Cannot decompress encrypted file: {self}. Decrypt file first."
            )
        self._logger.debug(f"Decompress file: {self}")
        # Remove the actual compression extension from the filename
        comp_ext = None
        for ext in Compressor.COMPRESSIONS:
            if ext in self.extensions:
                comp_ext = ext
                break
        new_file = File(str(self).replace("." + (comp_ext or ""), ""))
        if new_file.exists():
            if replace_if_exists:
                self._logger.debug(f"Overwrite existing file: {new_file}")
            else:
                raise FileError(
                    f"File already exists: '{new_file}'. "
                    f"Use replace_if_exists=True to ignore."
                )
        Compressor.decompress_file(self, new_file)
        if delete_original:
            self.delete()
        return File(new_file)

    def encrypt(
        self,
        key: "bytes | MasterKey | None" = None,
        delete_original: bool = True,
        crypt_key: bytes | None = None,
    ):
        """Encrypt the file to a new ``.mjc`` File (Cipher envelope),
        deleting the original by default. *key* may be raw/base64 bytes
        or an unlocked MasterKey. Raises FileError if already encrypted.
        ``crypt_key`` is a deprecated alias for ``key``."""
        key = self._resolve_key(key, crypt_key)
        if key is None:
            raise FileError("key missing, cannot encrypt")
        if self.is_encrypted:
            raise FileError(f"File is already encrypted: {self}")
        self._logger.debug(f"Encrypt file: {self}")
        encrypted_file = File(f"{self}.{ENCRYPTION__CIPHER}")
        data = self._read(mode="rb")
        encrypted_file._write(self._cipher_encrypt(data, key=key), mode="wb")
        if delete_original:
            self.delete()
        return encrypted_file

    def decrypt(
        self,
        key: "bytes | MasterKey | None" = None,
        delete_original: bool = True,
        crypt_key: bytes | None = None,
    ):
        """Decrypt the file to a new File, deleting the encrypted original
        by default. Handles ``.mjc`` (Cipher) and legacy ``.aes`` (Crypt,
        with a DeprecationWarning). Raises FileError if not encrypted.
        ``crypt_key`` is a deprecated alias for ``key``."""
        key = self._resolve_key(key, crypt_key)
        if key is None:
            raise FileError("key missing, cannot decrypt")
        if not self.is_encrypted:
            raise FileError(f"File is not encrypted: {self}")

        self._logger.debug(f"Decrypt file: {self}")
        if self._is_cipher:
            decrypted_file = File(
                str(self).replace("." + ENCRYPTION__CIPHER, "")
            )
            decrypted = self._cipher_decrypt(self._read(mode="rb"), key=key)
        else:
            self._warn_legacy()
            if isinstance(key, MasterKey):
                raise FileError(
                    f"MasterKey requires the new encryption format "
                    f"(.{ENCRYPTION__CIPHER}), not legacy "
                    f".{ENCRYPTION__DEFAULT}"
                )
            decrypted_file = File(
                str(self).replace("." + ENCRYPTION__DEFAULT, "")
            )
            decrypted = Crypt.decrypt(self._read(mode="rb"), key)
        decrypted_file._write(decrypted, mode="wb")
        if delete_original:
            self.delete()
        return decrypted_file

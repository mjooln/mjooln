# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Compressor: streaming compression/decompression for gz, bz2, xz."""

import gzip
import lzma
import bz2
import shutil
from pathlib import PurePath

from mjooln.core.settings import FILESYSTEM__DEFAULT_COMPRESSION


class Compressor:
    """Compression/decompression, used internally by File. Streaming
    methods are memory-efficient for large files; the byte methods are
    for small in-memory data."""

    GZ = "gz"
    BZ2 = "bz2"
    XZ = "xz"

    COMPRESSIONS = [GZ, BZ2, XZ]

    #: Cipher envelope extension (see mjooln.encryption.Cipher). Part of
    #: the envelope format, not user configuration.
    ENCRYPTION_EXTENSION = "mjc"

    COMPRESSION_TOOL = {
        GZ: gzip,  # Fastest, Low
        BZ2: bz2,  # Medium, Medium
        XZ: lzma,  # Slow, High
    }

    @classmethod
    def tool_for_path(cls, path) -> "str | None":
        """Return the compression tool (``gz``/``bz2``/``xz``) for the
        trailing compression extension of *path*, looking past a
        trailing encryption extension (``.mjc``) if present. None if
        there isn't one. This is the single source of truth for which
        tool to use when reading/decompressing a path."""
        suffixes = [s.removeprefix(".") for s in PurePath(str(path)).suffixes]
        if suffixes and suffixes[-1] == cls.ENCRYPTION_EXTENSION:
            suffixes = suffixes[:-1]
        if suffixes and suffixes[-1] in cls.COMPRESSIONS:
            return suffixes[-1]
        return None

    @classmethod
    def compress_file(
        cls,
        input_path,
        output_path,
        tool: str = FILESYSTEM__DEFAULT_COMPRESSION,
        chunk_size: int = 8192,
    ):
        """Compress file using streaming (memory efficient)"""
        tool_ = cls.COMPRESSION_TOOL[tool]

        with open(input_path, "rb") as f_in:
            with tool_.open(output_path, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out, length=chunk_size)

    @classmethod
    def decompress_file(
        cls,
        input_path,
        output_path,
        tool: str = FILESYSTEM__DEFAULT_COMPRESSION,
        chunk_size: int = 8192,
    ):
        """Decompress file using streaming"""
        tool_ = cls.COMPRESSION_TOOL[tool]

        with tool_.open(input_path, "rb") as f_in:
            with open(output_path, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out, length=chunk_size)

    # Keep in-memory methods for small data
    @classmethod
    def compress_bytes(
        cls, data: bytes, tool: str = FILESYSTEM__DEFAULT_COMPRESSION
    ) -> bytes:
        """Compress bytes in memory (for small data)"""
        tool_ = cls.COMPRESSION_TOOL[tool]
        return tool_.compress(data)

    @classmethod
    def decompress_bytes(
        cls, data: bytes, tool: str = FILESYSTEM__DEFAULT_COMPRESSION
    ) -> bytes:
        """Decompress bytes in memory (for small data)"""
        tool_ = cls.COMPRESSION_TOOL[tool]
        return tool_.decompress(data)

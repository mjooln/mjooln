import os
import gzip, lzma, bz2
import shutil

from .folder import Folder
from .file import File

class Compressor:
    """Handle compression with streaming support"""

    DEFAULT_MEMORY_THRESHOLD = 100 * 1024 * 1024  # 100 MB
    DEFAULT_TOOL = os.environ.get('MJOOLN__COMPRESSOR__DEFAULT_TOOL', 'gz')
    MEMORY_THRESHOLD = int(os.environ.get("MJOOLN__COMPRESSOR__MEMORY_THRESHOLD", str(DEFAULT_MEMORY_THRESHOLD)))

    GZ = "gz"
    BZ2 = "bz2"
    XZ = "xz"

    COMPRESSION_TOOL = {
        GZ: gzip,  # Fastest, Low
        BZ2: bz2,  # Medium, Medium
        XZ: lzma,  # Slow, High
    }


    @staticmethod
    def compress_file(input_path, output_path, tool: str = 'gz', chunk_size: int = 8192):
        """Compress file using streaming (memory efficient)"""
        open_func = {
            'gz': gzip.open,
            'bz2': bz2.open,
            'xz': lzma.open
        }[tool]

        with open(input_path, 'rb') as f_in:
            with open_func(output_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out, length=chunk_size)

    @staticmethod
    def decompress_file(input_path, output_path, tool: str = 'gz', chunk_size: int = 8192):
        """Decompress file using streaming"""
        open_func = {
            'gz': gzip.open,
            'bz2': bz2.open,
            'xz': lzma.open
        }[tool]

        with open_func(input_path, 'rb') as f_in:
            with open(output_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out, length=chunk_size)

    # Keep in-memory methods for small data
    @staticmethod
    def compress_bytes(data: bytes, format: str = 'gz') -> bytes:
        """Compress bytes in memory (for small data)"""
        if format == 'gz':
            return gzip.compress(data)
        # ... etc

    @staticmethod
    def decompress_bytes(data: bytes, format: str = 'gz') -> bytes:
        """Decompress bytes in memory (for small data)"""
        if format == 'gz':
            return gzip.decompress(data)
        # ... etc
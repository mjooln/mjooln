import gzip, lzma, bz2
import shutil

from mjooln.environment import COMPRESSOR__DEFAULT_COMPRESSION

class Compressor:
    """Handle compression with streaming support"""

    GZ = "gz"
    BZ2 = "bz2"
    XZ = "xz"

    COMPRESSION_TOOL = {
        GZ: gzip,  # Fastest, Low
        BZ2: bz2,  # Medium, Medium
        XZ: lzma,  # Slow, High
    }


    @staticmethod
    def compress_file(input_path, output_path, tool: str = COMPRESSOR__DEFAULT_COMPRESSION, chunk_size: int = 8192):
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
    def decompress_file(input_path, output_path, tool: str = COMPRESSOR__DEFAULT_COMPRESSION, chunk_size: int = 8192):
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
    def compress_bytes(data: bytes, tool: str = COMPRESSOR__DEFAULT_COMPRESSION) -> bytes:
        """Compress bytes in memory (for small data)"""
        compress_func = {
            'gz': gzip.compress,
            'bz2': bz2.compress,
            'xz': lzma.compress,
        }[tool]
        return compress_func(data)

    @staticmethod
    def decompress_bytes(data: bytes, tool: str = COMPRESSOR__DEFAULT_COMPRESSION) -> bytes:
        """Decompress bytes in memory (for small data)"""
        decompress_func = {
            'gz': gzip.decompress,
            'bz2': bz2.decompress,
            'xz': lzma.decompress,
        }[tool]
        return decompress_func(data)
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

from .settings import (
    HOME,
    PRIMITIVES__STRICT_OPERATORS,
    PRIMITIVES__MINIMUM_WORD_LENGTH,
    PRIMITIVES__WORD_SEPARATOR,
    PRIMITIVES__STRAND_SEPARATOR,
    PRIMITIVES__CLASS_SEPARATOR,
    FILESYSTEM__DEFAULT_COMPRESSION,
    FILESYSTEM__COMPRESSOR_MEMORY_LIMIT,
    FILESYSTEM__JSON_EXTENSION,
    FILESYSTEM__YAML_EXTENSION,
    ENCRYPTION__DEFAULT,
    ENCRYPTION__MEMORY_LIMIT,
    ENCRYPTION__SALT,
    create_default_env_file,
    create_default_config_file,
)


from .exception import (
    MjoolnException,
    CryptError,
    IdentityError,
    BadWord,
    BadStrand,
    BadWay,
    ZuluError,
    AtomError,
    PathError,
    FolderError,
    FileError,
    TrunkError,
)

from .toml import Toml

__all__ = [
    "HOME",
    "PRIMITIVES__STRICT_OPERATORS",
    "PRIMITIVES__MINIMUM_WORD_LENGTH",
    "PRIMITIVES__WORD_SEPARATOR",
    "PRIMITIVES__STRAND_SEPARATOR",
    "PRIMITIVES__CLASS_SEPARATOR",
    "FILESYSTEM__DEFAULT_COMPRESSION",
    "FILESYSTEM__YAML_EXTENSION",
    "FILESYSTEM__JSON_EXTENSION",
    "FILESYSTEM__COMPRESSOR_MEMORY_LIMIT",
    "ENCRYPTION__SALT",
    "ENCRYPTION__DEFAULT",
    "ENCRYPTION__MEMORY_LIMIT",
    "create_default_env_file",
    "create_default_config_file",
    "MjoolnException",
    "CryptError",
    "IdentityError",
    "BadWord",
    "BadStrand",
    "BadWay",
    "ZuluError",
    "AtomError",
    "PathError",
    "FolderError",
    "FileError",
    "TrunkError",
    "Toml",
]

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

from mjooln.core.settings import (
    HOME,
    PRIMITIVES__STRICT_OPERATORS,
    WORD__MINIMUM_LENGTH,
    STRAND__MINIMUM_LENGTH,
    STRAND__WORD_SEPARATOR,
    STRAND__STRAND_SEPARATOR,
    ATOM__CLASS_SEPARATOR,
    COMPRESSOR__DEFAULT_COMPRESSION,
    CRYPT__SALT,
    CRYPT__DEFAULT_ENCRYPTION,
    FILE__JSON_EXTENSION,
    FILE__YAML_EXTENSION,
    FILE__CRYPT_MEMORY_LIMIT,
    FILE__COMPRESSOR_MEMORY_LIMIT,
    create_default_env_file,
    create_default_config_file,
)

__all__ = [
    "HOME",
    "PRIMITIVES__STRICT_OPERATORS",
    "WORD__MINIMUM_LENGTH",
    "STRAND__MINIMUM_LENGTH",
    "STRAND__WORD_SEPARATOR",
    "STRAND__STRAND_SEPARATOR",
    "ATOM__CLASS_SEPARATOR",
    "COMPRESSOR__DEFAULT_COMPRESSION",
    "CRYPT__SALT",
    "CRYPT__DEFAULT_ENCRYPTION",
    "FILE__COMPRESSOR_MEMORY_LIMIT",
    "FILE__CRYPT_MEMORY_LIMIT",
    "FILE__JSON_EXTENSION",
    "FILE__YAML_EXTENSION",
    "create_default_env_file",
    "create_default_config_file",
]

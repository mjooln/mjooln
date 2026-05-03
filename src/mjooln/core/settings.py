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
import tomllib
import logging

_logger = logging.getLogger(__name__)

#: Home folder. Default is '~/.mjooln'. Override by setting environment variable MJOOLN__HOME
HOME = os.getenv("MJOOLN__HOME", "~/.mjooln").replace("\\", "/")
_logger.debug(f"Home folder set to: {HOME}; Override by setting env var MJOOLN__HOME")

_CONFIG_FILE = os.path.join(HOME, "config.toml")

_DEFAULT_SALT = b"O89ogfFYLGUts3BM1dat4vcQ"

_DEFAULT = {
    "primitives": {
        "strict_operators": False,
    },
    "word": {
        "minimum_length": 0,
    },
    "strand": {
        "minimum_length": 0,
        "word_separator": "_",
        "strand_separator": "__",
    },
    "atom": {
        "class_separator": "___",
    },
    "compressor": {
        "default_compression": "gz",
    },
    "crypt": {
        "salt": _DEFAULT_SALT,
        "default_encryption": "aes",
    },
    "file": {
        # TODO: Add list of extensions, with possibility for semicolon separated in env vars
        "json_extension": "json",
        "yaml_extension": "yaml",
        "compressor_memory_limit": 100 * 1024 * 1024,  # 100 MB
        "crypt_memory_limit": 100 * 1024 * 1024, # 100 MB
    },
}

_config = None
if os.path.exists(_CONFIG_FILE):
    with open(_CONFIG_FILE, "r") as f:
        _config = tomllib.loads(f.read())

def _get_value(group: str, name: str) -> str:
    value = _DEFAULT[group][name]
    env_var = os.getenv(f"MJOOLN__{group}__{name}")
    if env_var is not None:
        _logger.debug(f"Setting {group}/{name} from environment variable: {env_var}")
        return env_var
    elif _config is not None and group in _config and name in _config.get(group):
        return _config.get(group).get(name)
    else:
        return value

########################################################################################
# [primitives]
########################################################################################

#: Strict operator mode. Default is False (lenient)
PRIMITIVES__STRICT_OPERATORS: bool = _get_value("primitives", "strict_operators") in [True, "True", "true", "1", 1]

########################################################################################
# [word]
########################################################################################

#: Minimum word length. Default is 1
WORD__MINIMUM_LENGTH: int = int(_get_value("word", "minimum_length"))

########################################################################################
# [strand]
########################################################################################

STRAND__MINIMUM_LENGTH: int = int(_get_value("strand", "minimum_length"))

#: Word separator. Default is underscore
STRAND__WORD_SEPARATOR: str = _get_value("strand", "word_separator")

STRAND__STRAND_SEPARATOR: str = "__"

########################################################################################
# [atom]
########################################################################################

#: Class separator. Default is triple underscore
ATOM__CLASS_SEPARATOR: str = _get_value("atom", "class_separator")

########################################################################################
# [compressor]
########################################################################################

COMPRESSOR__DEFAULT_COMPRESSION: str = _get_value("compressor", "default_compression")

########################################################################################
# [crypt]
########################################################################################

_salt: bytes|str = _get_value("crypt", "salt")
CRYPT__SALT: bytes = _salt if isinstance(_salt, bytes) else _salt.encode()
CRYPT__DEFAULT_ENCRYPTION: str = _get_value("crypt", "default_encryption")

########################################################################################
# [file]
########################################################################################

FILE__COMPRESSOR_MEMORY_LIMIT: int = int(_get_value("file", "compressor_memory_limit"))
FILE__CRYPT_MEMORY_LIMIT: int = int(_get_value("file", "crypt_memory_limit"))
FILE__JSON_EXTENSION: str = _get_value("file", "json_extension")
FILE__YAML_EXTENSION: str = _get_value("file", "yaml_extension")

# TODO: Make test on all defaults being variables and vice versa
# TODO: Make tests for create default config and env files

def create_default_config_file(overwrite:bool=False) -> None:
    if not overwrite and os.path.exists(_CONFIG_FILE):
        raise FileExistsError(f"Configuration file already exists: {_CONFIG_FILE}; "
                              f"Delete it or set overwrite=True")
    with open(_CONFIG_FILE, "w") as f:
        for group in _DEFAULT:
            f.write(f"[{group}]\n")
            for name in _DEFAULT.get(group):
                value = globals()[f"{group}__{name}".upper()]
                f.write(f"{name} = {value}\n")
            f.write("\n")

def create_default_env_file(folder:str, overwrite:bool=False) -> None:
    if not os.path.exists(folder):
        raise FileNotFoundError(f"Folder {folder} does not exist")
    path = os.path.join(folder, ".env")
    if not overwrite and os.path.exists(path):
        raise FileExistsError(f".env file already exists: {path}; "
                              f"Delete it or set overwrite=True")
    with open(path, "w") as f:
        for group in _DEFAULT:
            f.write(f"#[{group}]\n")
            for name in _DEFAULT.get(group):
                varname = f"{group}__{name}".upper()
                envname = f"MJOOLN__{varname}"
                value = globals()[varname].upper()
                f.write(f"{envname}={value}\n")
            f.write("\n")



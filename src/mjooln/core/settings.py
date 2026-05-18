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
if os.getenv("MJOOLN__HOME") is not None:
    HOME = os.getenv("MJOOLN__HOME").replace("\\", "/")
    _logger.debug(
        f"Home folder set to: {HOME} from environment variable MJOOLN__HOME"
    )
else:
    HOME = os.path.expanduser("~/.mjooln")
    _logger.debug(
        f"Home folder set to default: {HOME}; Override by setting env var MJOOLN__HOME"
    )

if not os.path.exists(HOME):
    os.makedirs(HOME)
    _logger.debug(f"Created home folder: {HOME}")
else:
    if not os.path.isdir(HOME):
        raise NotADirectoryError(
            f"Home path exists but is not a directory: {HOME}"
        )


_CONFIG_FILE = os.path.join(HOME, "config.toml")

_DEFAULT_SALT = b"O89ogfFYLGUts3BM1dat4vcQ"

_DEFAULT = {
    "primitives": {
        "strict_operators": False,
        "minimum_word_length": 1,
        "minimum_strand_length": 1,
        "word_separator": "_",
        "strand_separator": "__",
        "class_separator": "___",
    },
    "filesystem": {
        "json_extension": "json",
        "yaml_extension": "yaml",
        "default_compression": "gz",
        "compressor_memory_limit": 100 * 1024 * 1024,  # 100 MB
    },
    "encryption": {
        "salt": _DEFAULT_SALT,
        "default": "aes",
        "memory_limit": 100 * 1024 * 1024,  # 100 MB
    },
}

_config = None
if os.path.exists(_CONFIG_FILE):
    _logger.debug(f"Loading settings from file: {_CONFIG_FILE}")
    with open(_CONFIG_FILE, "r") as f:
        _config = tomllib.loads(f.read())


def _get_value(group: str, name: str) -> str:
    value = _DEFAULT[group][name]
    env_var = os.getenv(f"MJOOLN__{group}__{name}")
    if env_var is not None:
        _logger.debug(
            f"Setting {group}/{name} from environment variable: {env_var}"
        )
        return env_var
    elif (
        _config is not None and group in _config and name in _config.get(group)
    ):
        return _config.get(group).get(name)
    else:
        return value


########################################################################################
# [primitives]
########################################################################################

#: Strict operator mode. Default is False (lenient)
PRIMITIVES__STRICT_OPERATORS: bool = _get_value(
    "primitives", "strict_operators"
) in [True, "True", "true", "1", 1]

########################################################################################
# [primitives]
########################################################################################

#: Minimum word length. Default is 1
PRIMITIVES__MINIMUM_WORD_LENGTH: int = int(
    _get_value("primitives", "minimum_word_length")
)

#: Word separator. Default is underscore
PRIMITIVES__WORD_SEPARATOR: str = _get_value("primitives", "word_separator")

PRIMITIVES__STRAND_SEPARATOR: str = _get_value("primitives", "strand_separator")

PRIMITIVES__CLASS_SEPARATOR: str = _get_value("primitives", "class_separator")

########################################################################################
# [filesystem]
########################################################################################

FILESYSTEM__DEFAULT_COMPRESSION: str = _get_value(
    "filesystem", "default_compression"
)

FILESYSTEM__COMPRESSOR_MEMORY_LIMIT: int = int(
    _get_value("filesystem", "compressor_memory_limit")
)
FILESYSTEM__JSON_EXTENSION: str = _get_value("filesystem", "json_extension")
FILESYSTEM__YAML_EXTENSION: str = _get_value("filesystem", "yaml_extension")

########################################################################################
# [encryption]
########################################################################################

_salt: bytes | str = _get_value("encryption", "salt")
ENCRYPTION__SALT: bytes = _salt if isinstance(_salt, bytes) else _salt.encode()
ENCRYPTION__DEFAULT: str = _get_value("encryption", "default")
ENCRYPTION__MEMORY_LIMIT: int = int(_get_value("encryption", "memory_limit"))

# TODO: Make test on all defaults being variables and vice versa
# TODO: Make tests for create default config and env files


def _toml_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    elif isinstance(value, bytes):
        return f'"{value.decode()}"'
    elif isinstance(value, str):
        return f'"{value}"'
    else:
        return str(value)


def create_default_config_file(overwrite: bool = False) -> None:
    if not overwrite and os.path.exists(_CONFIG_FILE):
        raise FileExistsError(
            f"Configuration file already exists: {_CONFIG_FILE}; "
            f"Delete it or set overwrite=True"
        )
    with open(_CONFIG_FILE, "w") as f:
        for group in _DEFAULT:
            f.write(f"[{group}]\n")
            for name, value in _DEFAULT[group].items():
                f.write(f"{name} = {_toml_value(value)}\n")
            f.write("\n")
    _logger.debug(f"Created default config file: {_CONFIG_FILE}")


def create_default_env_file(
    path: str = ".env.example", overwrite: bool = False
) -> None:
    path = os.path.abspath(path)
    if not os.path.exists(os.path.dirname(path)):
        raise FileNotFoundError(
            f"Folder {os.path.dirname(path)} does not exist"
        )
    if not overwrite and os.path.exists(path):
        raise FileExistsError(
            f"Env file already exists: {path}; Delete it or set overwrite=True"
        )
    with open(path, "w") as f:
        for group in _DEFAULT:
            f.write(f"#[{group}]\n")
            for name, value in _DEFAULT[group].items():
                envname = f"MJOOLN__{group}__{name}".upper()
                f.write(f"export {envname}={_toml_value(value)}\n")
            f.write("\n")
    _logger.debug(f"Created default env file: {path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    import mjooln as mj
    from mjooln.core import create_default_config_file, create_default_env_file

    if os.path.exists(_CONFIG_FILE):
        os.remove(_CONFIG_FILE)
    create_default_config_file()
    if os.path.exists(".env.example"):
        os.remove(".env.example")
    create_default_env_file(".env.example")

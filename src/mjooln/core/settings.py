# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Settings: configuration constants resolved from environment variables,
~/.mjooln/config.toml, then built-in defaults. Merely importing this
module never creates the home folder on disk -- it is created lazily,
at first actual use (e.g. an AtomFolder registry write or
create_default_config_file())."""

import os
import tomllib
import logging

from mjooln.core.toml import Toml

_logger = logging.getLogger(__name__)

# Home folder. Default is '~/.mjooln'. Override by setting environment variable MJOOLN__HOME
home_env = os.getenv("MJOOLN__HOME")
if home_env is not None:
    HOME = home_env.replace("\\", "/")
    _logger.debug(
        f"Home folder set to: {HOME} from environment variable MJOOLN__HOME"
    )
else:
    HOME = os.path.expanduser("~/.mjooln")
    _logger.debug(
        f"Home folder set to default: {HOME}; Override by setting env var MJOOLN__HOME"
    )

_CONFIG_FILE = os.path.join(HOME, "config.toml")

# Everything not listed here is either hardcoded as a class constant
# (Atom's word/strand/way separators, the .mjc cipher extension) because
# it defines the on-disk persistence format, or has been removed as dead
# weight (see docs/CLEANUP.md).
_DEFAULT = {
    "filesystem": {
        "default_compression": "gz",
    },
}

_config = None
if os.path.exists(_CONFIG_FILE):
    _logger.debug(f"Loading settings from file: {_CONFIG_FILE}")
    with open(_CONFIG_FILE, "r") as f:
        _config = tomllib.loads(f.read())

if _config is not None:
    for _group, _entries in _config.items():
        if _group not in _DEFAULT:
            _logger.warning(
                f"Unknown config group '[{_group}]' in {_CONFIG_FILE}; ignored"
            )
            continue
        if not isinstance(_entries, dict):
            continue
        for _key in _entries:
            if _key not in _DEFAULT[_group]:
                _logger.warning(
                    f"Unknown config key '{_key}' in group '[{_group}]' "
                    f"of {_CONFIG_FILE}; ignored"
                )


def _get_value(group: str, name: str) -> str:
    value = _DEFAULT[group][name]
    env_var = os.getenv(f"MJOOLN__{group}__{name}")
    if env_var is not None:
        _logger.debug(
            f"Setting {group}/{name} from environment variable: {env_var}"
        )
        return env_var
    elif (
        _config is not None
        and group in _config
        and _config.get(group) is not None
        and name in _config[group]  # type: ignore[operator]
    ):
        return str(_config[group].get(name))  # type: ignore[index]
    else:
        return str(value)


########################################################################################
# [filesystem]
########################################################################################

FILESYSTEM__DEFAULT_COMPRESSION: str = _get_value(
    "filesystem", "default_compression"
)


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
    """Write the default configuration to the config file. Raises
    FileExistsError if it exists, unless *overwrite*."""
    if not overwrite and os.path.exists(_CONFIG_FILE):
        raise FileExistsError(
            f"Configuration file already exists: {_CONFIG_FILE}; "
            f"Delete it or set overwrite=True"
        )
    os.makedirs(HOME, exist_ok=True)
    Toml.write(_CONFIG_FILE, _DEFAULT)
    _logger.debug(f"Created default config file: {_CONFIG_FILE}")


def create_default_env_file(
    path: str = ".env.example", overwrite: bool = False
) -> None:
    """Write the default settings as environment variable exports to
    *path*. Raises FileExistsError if it exists, unless *overwrite*."""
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

    if os.path.exists(_CONFIG_FILE):
        os.remove(_CONFIG_FILE)
    create_default_config_file()
    if os.path.exists(".env.example"):
        os.remove(".env.example")
    create_default_env_file(".env.example")

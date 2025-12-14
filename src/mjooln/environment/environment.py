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

#: Home folder. Default is '~/.mjooln'. Override by setting environment variable MJOOLN__HOME
HOME = os.getenv("MJOOLN__HOME", "~/.mjooln").replace("\\", "/")
CONFIG_FILE = os.path.join(HOME,  "config.toml")

_DEFAULT = {
    "word": {
        "minimum_length": 1,
        "token_separator": "_",
    },
    "key": {
        "word_separator": "__",
    },
    "atom": {
        "class_separator": "___",
    },
    "file": {
        "default_encryption": "aes",
        "default_compression": "gz",
    },
}

_config = None
if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r") as f:
        _config = tomllib.loads(f.read())

def _get_value(group: str, name: str) -> str:
    value = _DEFAULT[group][name]
    env_var = os.getenv(f"MJOOLN__{group}__{name}")
    if env_var is not None:
        return env_var
    elif _config is not None and group in _config and name in _config.get(group):
        return _config.get(group).get(name)
    else:
        return value

########################################################################################
# [word]
########################################################################################

#: Minimum word length. Default is 1
WORD__MINIMUM_LENGTH: int = int(_get_value("word", "minimum_length"))

#: Word separator. Default is double underscore
WORD__TOKEN_SEPARATOR: str = _get_value("word", "token_separator")

########################################################################################
# [key]
########################################################################################

KEY__WORD_SEPARATOR: str = _get_value("key", "word_separator")

########################################################################################
# [atom]
########################################################################################

#: Class separator. Default is triple underscore
ATOM__CLASS_SEPARATOR: str = _get_value("CLASS_SEPARATOR")

########################################################################################
# [file]
########################################################################################

#: Compressed (reserved) extension. Default is '.gz'
FILE__DEFAULT_COMPRESSION: str = _get_value("file", "default_compression")

#: Encrypted (reserved) extension. Default is '.aes'
FILE__DEFAULT_ENCRYPTION: str = _get_value("file", "default_encryption")


def create_default_config_file(overwrite:bool=False) -> None:
    if not overwrite and os.path.exists(CONFIG_FILE):
        raise FileExistsError(f"Configuration file already exists: {CONFIG_FILE}; "
                              f"Delete it or set overwrite=True")
    with open(CONFIG_FILE, "w") as f:
        for group in _DEFAULT:
            f.write(f"[{group}]\n")
            default_group = _DEFAULT.get(group)
            for name in default_group:
                value = default_group.get(name)
                f.write(f"{name} = {value}\n")
            f.write("\n")

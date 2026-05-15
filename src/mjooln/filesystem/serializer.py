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

import json
from typing import Any, Dict

import yaml  # type: ignore[import-untyped]

from mjooln.core import PRIMITIVES__STRAND_SEPARATOR


def to_flat(data: Dict[str, Any], sep: str = PRIMITIVES__STRAND_SEPARATOR) -> Dict[str, Any]:
    """
    Flatten a nested dictionary, joining keys with `sep`.

    Example::

        to_flat({"a": {"b": 1}, "c": 2})
            {"a__b": 1, "c": 2}
    """
    def _flatten(prefix: str, value: Any, out: Dict[str, Any]) -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                new_key = f"{prefix}{sep}{k}" if prefix else k
                _flatten(new_key, v, out)
        else:
            out[prefix] = value

    flat: Dict[str, Any] = {}
    for key, val in data.items():
        _flatten(key, val, flat)
    return flat


def from_flat(data: Dict[str, Any], sep: str = PRIMITIVES__STRAND_SEPARATOR) -> Dict[str, Any]:
    """
    Unflatten a dictionary, splitting keys by `sep`.

    Example::

        from_flat({"a__b": 1, "c": 2})
            {"a": {"b": 1}, "c": 2}
    """
    nested: Dict[str, Any] = {}
    for flat_key, value in data.items():
        parts = flat_key.split(sep)
        current = nested
        for part in parts[:-1]:
            if part not in current or not isinstance(current[part], dict):
                current[part] = {}
            current = current[part]  # type: ignore[assignment]
        current[parts[-1]] = value
    return nested


class Serializer:
    @classmethod
    def json_dumps(cls, di, human=True, sort_keys=False, indent=4 * " ", **kwargs):
        if human:
            return json.dumps(di, sort_keys=sort_keys, indent=indent, **kwargs)
        else:
            return json.dumps(di, **kwargs)

    @classmethod
    def json_loads(cls, json_string, **kwargs):
        return json.loads(json_string, **kwargs)

    @classmethod
    def json_to_yaml(cls, json_string):
        di = cls.json_loads(json_string)
        return cls.yaml_dumps(di)

    @classmethod
    def yaml_dumps(cls, di: dict):
        """
        Convert dictionary to YAML string

        :param di: Input dictionary
        :type di: dict
        :return: YAML string
        :rtype: str
        """
        return yaml.safe_dump(di)

    @classmethod
    def yaml_loads(cls, yaml_str):
        """
        Convert YAML string to dictionary

        :param yaml_str: Input YAML string
        :type yaml_str: str
        :return: Dictionary
        :rtype: dict
        """
        return yaml.safe_load(yaml_str)

    @classmethod
    def yaml_to_json(cls, yaml_str, human=False):
        di = cls.yaml_loads(yaml_str)
        return cls.json_dumps(di, human=human)

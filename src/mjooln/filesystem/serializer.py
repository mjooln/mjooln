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

from mjooln.core import PRIMITIVES__STRAND_SEPARATOR


class Serializer:
    SEP = PRIMITIVES__STRAND_SEPARATOR

    @classmethod
    def to_flat(cls, data: Dict[str, Any], sep: str = SEP) -> Dict[str, Any]:
        """Flatten a nested dict, joining keys with ``sep`` (default ``__``).

        Example::

            Serializer.to_flat({"a": {"b": 1}, "c": 2})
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

    @classmethod
    def from_flat(cls, data: Dict[str, Any], sep: str = SEP) -> Dict[str, Any]:
        """Unflatten a dict by splitting keys on ``sep`` (default ``__``).

        Example::

            Serializer.from_flat({"a__b": 1, "c": 2})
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

    @classmethod
    def dumps(
        cls,
        di: Dict[str, Any],
        flat: bool = False,
        human: bool = True,
        sort_keys: bool = False,
        indent: str = "    ",
        **kwargs,
    ) -> str:
        """Serialize a dict to a JSON string.

        :param flat: If True, flatten the dict before serializing.
        :param human: If True, pretty-print with indentation.
        :param sort_keys: If True, sort keys alphabetically.
        """
        if flat:
            di = cls.to_flat(di)
        if human:
            return json.dumps(di, sort_keys=sort_keys, indent=indent, **kwargs)
        return json.dumps(di, **kwargs)

    @classmethod
    def loads(
        cls, json_string: str, flat: bool = False, **kwargs
    ) -> Dict[str, Any]:
        """Deserialize a JSON string to a dict.

        :param flat: If True, unflatten the dict after deserializing.
        """
        di = json.loads(json_string, **kwargs)
        if flat:
            di = cls.from_flat(di)
        return di

    # --- backward-compat aliases ---

    @classmethod
    def json_dumps(
        cls, di, human=True, sort_keys=False, indent="    ", **kwargs
    ):
        return cls.dumps(
            di, human=human, sort_keys=sort_keys, indent=indent, **kwargs
        )

    @classmethod
    def json_loads(cls, json_string, **kwargs):
        return cls.loads(json_string, **kwargs)

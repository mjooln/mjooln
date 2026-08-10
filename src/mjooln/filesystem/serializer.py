# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Serializer: JSON/YAML (de)serialization helpers used by File."""

import json
from typing import Any, Dict

from mjooln.core.settings import PRIMITIVES__STRAND_SEPARATOR

try:
    import yaml as _yaml  # type: ignore[import-untyped]

    _YAML_AVAILABLE = True
except ImportError:
    _YAML_AVAILABLE = False


def _require_yaml():
    """Raise ImportError with an install hint if pyyaml isn't available."""
    if not _YAML_AVAILABLE:
        raise ImportError(
            "The 'pyyaml' package is required for YAML support. "
            "Install it with: pip install mjooln[yaml]"
        )


class Serializer:
    """JSON/YAML (de)serialization helpers, used internally by File."""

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
        """Serialize a dict to a JSON string. If *flat*, flatten the dict
        first; if *human*, pretty-print with indentation; if *sort_keys*,
        sort keys alphabetically."""
        if flat:
            di = cls.to_flat(di)
        if human:
            return json.dumps(di, sort_keys=sort_keys, indent=indent, **kwargs)
        return json.dumps(di, **kwargs)

    @classmethod
    def loads(
        cls, json_string: str, flat: bool = False, **kwargs
    ) -> Dict[str, Any]:
        """Deserialize a JSON string to a dict. If *flat*, unflatten the
        dict after deserializing."""
        di = json.loads(json_string, **kwargs)
        if flat:
            di = cls.from_flat(di)
        return di

    # --- backward-compat aliases ---

    @classmethod
    def json_dumps(
        cls, di, human=True, sort_keys=False, indent="    ", **kwargs
    ):
        """Alias for dumps()."""
        return cls.dumps(
            di, human=human, sort_keys=sort_keys, indent=indent, **kwargs
        )

    @classmethod
    def json_loads(cls, json_string, **kwargs):
        """Alias for loads()."""
        return cls.loads(json_string, **kwargs)

    @classmethod
    def yaml_dumps(cls, di: Dict[str, Any], **kwargs) -> str:
        """Serialize a dict to a YAML string. Requires pyyaml."""
        _require_yaml()
        return _yaml.dump(di, allow_unicode=True, **kwargs)

    @classmethod
    def yaml_loads(cls, yaml_string: str, **kwargs) -> Dict[str, Any]:
        """Deserialize a YAML string to a dict. Requires pyyaml."""
        _require_yaml()
        return _yaml.safe_load(yaml_string, **kwargs)

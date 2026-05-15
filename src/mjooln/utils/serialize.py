from typing import Dict, Any
from mjooln.core import PRIMITIVES__STRAND_SEPARATOR


def to_flat(data: Dict[str, Any], sep: str = PRIMITIVES__STRAND_SEPARATOR) -> Dict[str, Any]:
    """
    Flatten a nested dictionary, joining keys with `sep`.

    Example:
        {"a": {"b": 1}, "c": 2} -> {"a__b": 1, "c": 2}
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

    Example:
        {"a__b": 1, "c": 2} -> {"a": {"b": 1}, "c": 2}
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

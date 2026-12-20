# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Toml: minimal TOML read/write, with no third-party dependency."""

import re
import tomllib
from pathlib import Path
from typing import Any

_BARE_KEY_RE = re.compile(r"[A-Za-z0-9_-]+")
_ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
}


def _quote(text: str) -> str:
    """*text* as a TOML basic string, with every control character
    escaped."""
    out = []
    for ch in text:
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            out.append(f"\\u{ord(ch):04X}")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


class Toml:
    """Minimal TOML read/write wrapper. Reading uses the stdlib
    ``tomllib``; writing uses a small built-in serializer, since
    ``tomllib`` is read-only."""

    @staticmethod
    def read(path: str | Path) -> dict[str, Any]:
        """Read a TOML file and return its contents as a dict."""
        with open(path, "rb") as f:
            return tomllib.load(f)

    @staticmethod
    def dumps(data: dict[str, Any]) -> str:
        """Serialize a dict to a TOML string. Nested dicts become tables."""
        return Toml._dumps(data)

    @staticmethod
    def write(path: str | Path, data: dict[str, Any]) -> None:
        """Write a dict to *path* as TOML. Nested dicts become tables."""
        with open(path, "w", encoding="utf-8") as f:
            f.write(Toml.dumps(data))

    @staticmethod
    def _format_value(value: Any) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        elif isinstance(value, int):
            return str(value)
        elif isinstance(value, float):
            return repr(value)
        elif isinstance(value, str):
            return _quote(value)
        elif isinstance(value, list):
            items = ", ".join(Toml._format_value(v) for v in value)
            return f"[{items}]"
        else:
            raise TypeError(
                f"Unsupported TOML value type: {type(value).__name__}"
            )

    @staticmethod
    def _format_key(key: str) -> str:
        """*key* bare if TOML allows it, else quoted."""
        if not isinstance(key, str):
            raise TypeError(f"TOML keys must be str, not {type(key).__name__}")
        return key if _BARE_KEY_RE.fullmatch(key) else _quote(key)

    @staticmethod
    def _dumps(data: dict[str, Any], prefix: str = "") -> str:
        scalars: list[str] = []
        tables: list[tuple[str, dict[str, Any]]] = []

        for key, value in data.items():
            key = Toml._format_key(key)
            if isinstance(value, dict):
                tables.append((key, value))
            else:
                scalars.append(f"{key} = {Toml._format_value(value)}\n")

        result = "".join(scalars)

        for key, sub in tables:
            section = f"{prefix}.{key}" if prefix else key
            result += f"\n[{section}]\n"
            result += Toml._dumps(sub, section)

        return result

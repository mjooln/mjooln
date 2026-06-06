# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from mjooln.core.atom import Atom
from mjooln.core import AtomError
from mjooln.primitives import Way, Space, Time


class Molecule(Atom):
    """Rich atom with typed Way, Time and Space components.

    Inherits all construction and validation logic from
    :class:`~mjooln.core.atom.Atom`. The key must be a valid
    :class:`~mjooln.primitives.Way` and the id a valid
    :class:`~mjooln.primitives.Space`. The utc instant is accessible
    as a :class:`~mjooln.primitives.Time`.

    Construction is identical to Atom -- positional args in any order::

        Molecule("sensor__temperature")            # generated time + space
        Molecule("sensor__temperature", "AB12")    # with explicit space
        Molecule("20200512TZ___sensor___AB12")      # from serialized string

    Typed properties::

        m.way    → Way("sensor__temperature")
        m.time   → Time(2020, 5, 12)
        m.space  → Space("AB12_...")

    Errors are raised as :class:`~mjooln.core.exception.AtomError`.
    """

    __slots__ = ()

    _ERROR = AtomError

    # ------------------------------------------------------------------
    # Coercion hooks

    @classmethod
    def _coerce_key(cls, key: str) -> Way:
        """Wrap the matched key string in a :class:`Way`."""
        return Way(key)

    @classmethod
    def _coerce_id(cls, id_str: str) -> Space:
        """Wrap the matched id string in a :class:`Space`."""
        return Space(id_str)

    # ------------------------------------------------------------------
    # Typed properties

    @property
    def way(self) -> Way:
        """The key as a :class:`~mjooln.primitives.Way`."""
        return Way(self._key)

    @property
    def time(self) -> Time:
        """The utc instant as a :class:`~mjooln.primitives.Time`."""
        return Time(self._utc)

    @property
    def space(self) -> Space:
        """The id as a :class:`~mjooln.primitives.Space`."""
        return Space(self._id)

    # ------------------------------------------------------------------
    # Serialization

    def to_dict(self) -> dict:
        """Serialize to a plain dict with ``way``, ``time`` and ``space`` keys."""
        return {
            "way": str(self._key),
            "time": self._utc.isoformat(),
            "space": str(self._id),
        }

    @classmethod
    def from_dict(cls, di: dict) -> "Molecule":
        """Deserialize from a dict produced by :meth:`to_dict`."""
        return cls(di["way"], Time.from_iso(di["time"]), di["space"])

# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from mjooln.core.atoms import Atoms
from mjooln.primitives import Way


class Molecules(Atoms):
    """Ordered collection of :class:`~mjooln.molecule.Molecule` instances.

    Extends :class:`~mjooln.core.atoms.Atoms` with way-based filtering and
    key extraction.
    """

    def filter(self, strands: Way | str | None = None) -> "Molecules":
        """Return a new collection keeping only molecules whose way matches *strands*."""
        res = list(self)
        if strands is not None:
            if isinstance(strands, str):
                strands = Way(strands)
            res = [x for x in res if x.way == strands]
        return Molecules(res)

    def keys(self) -> list[Way]:
        """Return the way of each molecule as a list."""
        return [x.way for x in self]

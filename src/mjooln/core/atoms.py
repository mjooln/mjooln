# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from mjooln.core.atom import Atom


class Atoms:
    """Generic ordered collection of :class:`~mjooln.core.atom.Atom` instances.

    Accepts any subclass of :class:`Atom`. Use :class:`~mjooln.molecule.Molecules`
    for a collection that adds way-based filtering.
    """

    def __init__(self, atoms: list[Atom]):
        self._atoms = list(atoms)
        for a in self._atoms:
            if not isinstance(a, Atom):
                raise TypeError(f"Not an Atom: {a!r}")

    def __str__(self):
        return "[" + ", ".join(str(a) for a in self._atoms) + "]"

    def __repr__(self):
        return "[" + ", ".join(repr(a) for a in self._atoms) + "]"

    def __len__(self):
        return len(self._atoms)

    def __getitem__(self, key: int | slice):
        return self._atoms[key]

    def __iter__(self):
        return iter(self._atoms)

    def __contains__(self, item):
        return item in self._atoms

    def __iadd__(self, other: Atom):
        self.append(other)
        return self

    def append(self, atom: Atom) -> None:
        if not isinstance(atom, Atom):
            raise TypeError(f"Not an Atom: {atom!r}")
        self._atoms.append(atom)

    def unique(self) -> "Atoms":
        """Return a new collection with duplicates removed (order not preserved)."""
        return type(self)(list(set(self._atoms)))

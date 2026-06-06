# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import re
import uuid

from mjooln.core import SpaceError


class Space(str):
    """Identifier string with the same openness as an Atom id

    Inherits str, and is therefore an immutable string. Valid characters are
    uppercase letters, digits and single underscores, with no leading or
    trailing underscore and no double underscores (the double underscore is
    reserved as a separator elsewhere).

    Examples::

        Space()  # use Space.generate() for a random one
        Space.generate()
            'BD8E446D_3EB9_4396_8173_FA1CF146203C'

        Space.seed_in('Has BD8E446D_3EB9_4396_8173_FA1CF146203C within')
            True

        Space.find_seed('Has BD8E446D_3EB9_4396_8173_FA1CF146203C within')
            'BD8E446D_3EB9_4396_8173_FA1CF146203C'

    """

    REGEX = r"(?!.*__)[A-Z0-9](?:[A-Z0-9_]*[A-Z0-9])?"

    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, str_: str) -> bool:
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return cls._REGEX.search(text) is not None

    @classmethod
    def find_seeds(cls, text: str) -> list["Space"]:
        return [cls(m) for m in cls._REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> "Space":
        matches = cls._REGEX.findall(text)
        if len(matches) == 1:
            return cls(matches[0])
        if not matches:
            raise SpaceError(f"No Space found in: {text!r}")
        raise SpaceError(
            f"Found {len(matches)} Spaces in: {text!r}; use find_seeds() instead"
        )

    @classmethod
    def from_seed(cls, seed: str) -> "Space":
        """
        Create Space from seed string

        :rtype: Space
        """
        return cls(seed)

    @classmethod
    def generate(cls) -> "Space":
        """Generate a new random Space."""
        space = str(uuid.uuid4()).replace("-", "_").upper()
        return super(Space, cls).__new__(cls, space)

    def __new__(cls, space: str):
        if isinstance(space, cls):
            return space
        if cls.is_seed(space):
            return super().__new__(cls, space)
        raise SpaceError(f"String is not valid Space: {space}")

    def __repr__(self):
        return f"Space('{self}')"

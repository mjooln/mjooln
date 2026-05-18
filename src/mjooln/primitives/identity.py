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

import re
import uuid

from mjooln.exception import IdentityError


class Identity(str):
    """UUID string generator with convenience functions

    Inherits str, and is therefore an immutable string, with a fixed format
    as illustrated below.

    Examples::

        Identity()
            'BD8E446D_3EB9_4396_8173_FA1CF146203C'

        Identity.is_in('Has BD8E446D_3EB9_4396_8173_FA1CF146203C within')
            True

        Identity.find_one('Has BD8E446D_3EB9_4396_8173_FA1CF146203C within')
            'BD8E446D_3EB9_4396_8173_FA1CF146203C'

    """

    REGEX = (
        r"[0-9A-F]{8}\_[0-9A-F]{4}\_[0-9A-F]{4}\_[0-9A-F]{4}" r"\_[0-9A-F]{12}"
    )

    REGEX_CLASSIC = (
        r"[0-9a-f]{8}\-[0-9a-f]{4}\-[0-9a-f]{4}\-[0-9a-f]{4}" r"\-[0-9a-f]{12}"
    )
    REGEX_COMPACT = r"[0-9a-f]{32}"

    _REGEX = re.compile(REGEX)
    _REGEX_CLASSIC = re.compile(REGEX_CLASSIC)
    _REGEX_COMPACT = re.compile(REGEX_COMPACT)

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def seed_in(cls, text: str) -> bool:
        return cls._REGEX.search(text) is not None

    @classmethod
    def find_seeds(cls, text: str) -> list["Identity"]:
        return [cls(m) for m in cls._REGEX.findall(text)]

    @classmethod
    def find_seed(cls, text: str) -> "Identity":
        matches = cls._REGEX.findall(text)
        if len(matches) == 1:
            return cls(matches[0])
        if not matches:
            raise IdentityError(f"No Identity found in: {text!r}")
        raise IdentityError(
            f"Found {len(matches)} Identities in: {text!r}; use find_seeds() instead"
        )

    @classmethod
    def from_seed(cls, seed: str):
        """
        Create Identity from seed string

        :rtype: Identity
        """
        return cls(seed)

    @classmethod
    def is_classic(cls, classic: str):
        """
        Check if string is uuid on classic format

        :rtype: bool
        """
        return cls._REGEX_CLASSIC.fullmatch(classic) is not None

    @classmethod
    def from_classic(cls, classic: str):
        """
        Create Identity from classic format uuid

        :rtype: Identity
        """
        classic = classic.replace("-", "_").upper()
        return cls(classic)

    @classmethod
    def is_compact(cls, compact: str):
        """
        Check if string is compact format uuid

        :rtype: bool
        """
        return cls._REGEX_COMPACT.fullmatch(compact) is not None

    @classmethod
    def from_compact(cls, compact: str):
        """
        Create identity from compact format uuid

        :rtype: Identity
        """
        compact = "_".join(
            [
                compact[:8],
                compact[8:12],
                compact[12:16],
                compact[16:20],
                compact[20:],
            ]
        ).upper()
        return cls(compact)

    def __new__(cls, identity: str):
        if isinstance(identity, cls):
            return identity
        elif cls.is_seed(identity):
            return super().__new__(cls, identity)
        elif cls.is_compact(identity):
            return cls.from_compact(identity)
        elif cls.is_classic(identity):
            return cls.from_classic(identity)
        else:
            raise IdentityError(f"String is not valid identity: {identity}")

    @classmethod
    def generate(cls) -> "Identity":
        """Generate a new random Identity."""
        identity = str(uuid.uuid4()).replace("-", "_").upper()
        return super(Identity, cls).__new__(cls, identity)

    def __repr__(self):
        return f"Identity('{self}')"

    @property
    def classic(self):
        """
        Return uuid string on classic format::

            Identity().classic
                '18a9e538-3b5e-4442-b2b9-f728fbe8f240'

        :rtype: str
        """
        return self.replace("_", "-").lower()

    @property
    def compact(self):
        """
        Return uuid string on compact format::

            Identity().compact
                '18a9e5383b5e4442b2b9f728fbe8f240'

        :rtype: str
        """
        return self.replace("_", "").lower()

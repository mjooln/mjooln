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
from typing import  Self
import re

from mjooln.environment import ATOM__CLASS_SEPARATOR, KEY__WORD_SEPARATOR
from mjooln.core import Seed, Glass, Serializable
from mjooln.exception import AtomError

from mjooln.primitives.key import Key
from mjooln.primitives.identity import Identity
from mjooln.primitives.words import Words
from mjooln.primitives.zulu import Zulu


# TODO: Refactor Dic/Doc to Serializer and More generic Doc class (handles serialization)


# TODO: Add DocAtom class, which includes atom conversion to dictionary both ways (or seed, if set)
class Atom:
    """
    Triplet identifier intended for objects and data sets alike

    Format: ``<zulu>___<key>___<identity>``

    :class:`.Zulu` represents t0 or creation time

    :class:`.Key` defines grouping of the contents

    :class:`.Identity` is a unique identifier for the contents

    Constructor initializes a valid atom, and will raise an ``AtomError``
    if a valid atom cannot be created based on input parameters.

    The constructor must as minimum have :class:`.Key` as input, although
    string version (seed) of key is allowed::

        atom = Atom('zaphod__ship_33__inventory')
        atom.key()
            'zaphod__ship_33__inventory'
        atom.zulu()
            Zulu(2020, 5, 22, 13, 13, 18, 179169, tzinfo=<UTC>)
        atom.identity()
            '060AFBD5_D865_4974_8E37_FDD5C55E7CD8'

    Output methods::

        atom = Atom('zaphod__ship_33__inventory',
                    zulu=Zulu(2020, 5, 22, 13, 13, 18, 179169),
                    identity=Identity('060AFBD5_D865_4974_8E37_FDD5C55E7CD8'))

        str(atom)
            '20200522T131318u179169Z___zaphod__ship_33__inventory___060AFBD5_D865_4974_8E37_FDD5C55E7CD8'

        atom.seed()
            '20200522T131318u179169Z___zaphod__ship_33__inventory___060AFBD5_D865_4974_8E37_FDD5C55E7CD8'

        atom.to_dict()
            {
                'zulu': Zulu(2020, 5, 22, 13, 13, 18, 179169),
                'key': Key('zaphod__ship_33__inventory'),
                'identity': Identity('060AFBD5_D865_4974_8E37_FDD5C55E7CD8')
            }

    Atom inherits :class:`.Doc` and therefore has a ``to_doc()`` method::

        atom.to_doc()
            {
                'zulu': '2020-05-22T13:13:18.179169+00:00',
                'key': 'zaphod__ship_33__inventory',
                'identity': '060AFBD5_D865_4974_8E37_FDD5C55E7CD8'
            }

    The ``to_doc()`` is used for output to the equivalent ``to_json()`` and
    ``to_yaml()``, with equivalent methods for creating an instance from
    ``dict``, doc or a JSON or YAML file.

    When storing an atom as part of another dictionary,
    the most compact method would however be ``seed``, unless readability
    is of importance.

    """

    REGEX = (
        r"\d{8}T\d{6}u\d{6}Z\_\_\_[a-z][a-z_0-9]*[a-z0-9]\_\_\_"
        r"[0-9A-F]{8}\_[0-9A-F]{4}\_[0-9A-F]{4}\_[0-9A-F]{4}\_[0-9A-F]{12}"
    )
    _REGEX = re.compile(REGEX)

    @classmethod
    def from_seed(cls, seed: str):
        """Creates an Atom from a seed string

        :param seed: A valid atom seed string
        :rtype: Atom
        """
        if not cls.is_seed(seed):
            raise AtomError(f"Invalid atom seed: {seed}")
        zulu, key, identity = seed.split(ATOM__CLASS_SEPARATOR)
        return cls(key=Key(key), zulu=Zulu.from_seed(zulu), identity=Identity(identity))

    @classmethod
    def from_dict(cls, di: dict):
        """
        Create :class:`Atom` from input dictionary

        :param di: Input dictionary
        :rtype: Atom
        """
        return cls(
            key=Key(di["key"]),
            zulu=Zulu(di["zulu"]),
            identity=Identity(di["identity"]),
        )

    def __init__(self, key: Key | str | Words, zulu: Zulu | None = None, identity: Identity | None = None):
        """Atom constructor

        :param key: Valid Key
        :param zulu: Valid Zulu or None
        :param identity: Valid Identity or None
        :raise AtomError: If key is missing or any arguments are invalid
        :rtype: Atom
        """
        self._key = Key(key)
        self._zulu = Zulu(zulu)
        self._identity = Identity(identity)

    def __eq__(self, other):
        if isinstance(other, self.__class__):
            return self.__dict__ == other.__dict__
        else:
            return False

    def __ne__(self, other):
        return not self.__eq__(other)

    def __str__(self):
        return CLASS_SEPARATOR.join(
            [str(self.__zulu), str(self.__key), str(self.__identity)]
        )

    def __repr__(self):
        return (
            f"Atom('{self.key}', "
            f"zulu={self.zulu.__repr__()}, "
            f"identity={self.identity.__repr__()})"
        )

    def __hash__(self):
        return hash((self.zulu, self.key, self.identity))

    def __lt__(self, other):
        return (self.zulu, self.key, self.identity) < (
            other.zulu,
            other.key,
            other.identity,
        )

    def __gt__(self, other):
        return (self.zulu, self.key, self.identity) > (
            other.zulu,
            other.key,
            other.identity,
        )

    @property
    def key(self):
        return self._key

    @property
    def zulu(self):
        return self._zulu

    @property
    def identity(self):
        return self._identity

    def to_dict(self):
        """Get Atom dict

        Example from class documentantion::

            atom.to_dict()
                {
                    'zulu': Zulu(2020, 5, 22, 13, 13, 18, 179169),
                    'key': Key('zaphod__ship_33__inventory'),
                    'identity': Identity('060AFBD5_D865_4974_8E37_FDD5C55E7CD8')
                }

        :param ignore_private: Ignore private attributes (not relevant)
        :param recursive: Recursive dicts (not relevant)
        :rtype: dict

        """
        return {
            "zulu": self.zulu.iso(),
            "key": str(self.key),
            "identity": str(self.identity),
        }

    def parts(self,
              key_parts:int|slice|None=None,
              date_parts:int|slice|None=None,
              time_parts:int|slice|None=None,
              join:bool = False,
              dates_before_times: bool=True,
              keys_before_datetimes: bool=True,
              ):
        zuluparts = self.zulu.parts(dates=date_parts,
                                    times=time_parts,
                                    dates_before_times=dates_before_times,
                                    join=join)
        keyparts = self.key.parts(parts=key_parts,
                                  join=join)
        if keys_before_datetimes:
            parts = keyparts + zuluparts
        else:
            parts = zuluparts + keyparts

        return parts

if __name__ == '__main__':
    atom = Atom("test__me")
    print(3)

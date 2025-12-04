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

import logging
import re
import string

from mjooln.exception import (
    BadWord,
    NotAnInteger,
    PixieInPipeline,
    AngryElf,
)
from mjooln.environment import (
    PIXIE,
    MINIMUM_WORD_LENGTH,
    WORD_SEPARATOR,
    CLASS_SEPARATOR,
)
from mjooln.core import Seed, Glass
from mjooln.utils import Text


class Word(str):
    """
    Defines a short string with limitations

    - Minimum length is set in Environment with default 1
    - Empty word is ``n_o_n_e``
    - Allowed characters are

        - Lower case ascii ``a-z``
        - Digits ``0-9``
        - Underscore ``_``

    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - Can not contain double underscore since it acts as separator for words
      in :class:`.Key`

    Sample words::

        "simple"

        "with_longer_name"
        "digit1"
        "longer_digit2"

    """

    logger = logging.getLogger(__name__)

    REGEX = r"(?!.*__.*)[a-z0-9][a-z_0-9]*[a-z0-9]"
    _REGEX = re.compile(REGEX)

    #: Allowed characters
    ALLOWED_CHARACTERS = string.ascii_lowercase + string.digits + "_"

    #: Allowed first characters
    ALLOWED_STARTSWITH = string.ascii_lowercase + string.digits

    #: Allowed last characters
    ALLOWED_ENDSWITH = string.ascii_lowercase + string.digits

    NONE = "n_o_n_e"

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def none(cls):
        """
        Return Word repesentation of ``None``

        :return: ``n_o_n_e``
        :rtype: Word
        """
        return cls(cls.NONE)

    def __new__(cls, word: str):
        if not cls.is_seed(word):
            raise BadWord(f"Invalid word: '{word}'; "
                          f"A word can only have lowercase ascii letters, digits and underscores. "
                          f"It can not start or end with underscores.")
        return super().__new__(cls, word)

    def __repr__(self):
        return f"Word('{self}')"

    def __add__(self, other):
        if isinstance(other, str):
            return Word(f"{self}_{other}")
        elif isinstance(other, Word):
            from mjooln import Key

            return Key.from_words([self, other])
        return NotImplemented

    def __radd__(self, other):
        if isinstance(other, str):
            return Word(f"{other}_{self}")

    def is_none(self):
        """
        Check if word is ``n_o_n_e``, i.e. word representation of ``None``

        :rtype: bool
        """
        return self == self.NONE


if __name__ == '__main__':
    w = Word("simp le")
    print(w)

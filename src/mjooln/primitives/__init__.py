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

from .tok import Tok
from .word import Word
from .key import Key
from .keys import Keys
from .identity import Identity
from .zulu import Zulu
from .atom import Atom
from .atoms import Atoms

__all__ = [
    "Tok",
    "Word",
    "Key",
    "Keys",
    "Identity",
    "Zulu",
    "Atom",
    "Atoms",
]

# PLAN
# 1. Slice for rotation, and also separate method
# 2. Plus adds, minus takes away last. Also levels up. If not level up, look at last element if first are same
# 3. / takes away last, but also inside. // takes all
# 4. * adds to last. But on lower level. ???
# 5. ~ inverts
# 6. List operators, in and len?
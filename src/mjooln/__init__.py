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

import importlib.metadata as md

try:
    __version__: str = md.version("mjooln")
except md.PackageNotFoundError:
    __version__ = "N/A"


from mjooln.core import HOME

from mjooln.utils import Math, Text, Tic, Waiter, to_flat, from_flat
from mjooln.primitives import Word, Strand, Strands, Identity, Zulu, Atom, Atoms
from mjooln.encryption import Crypt
from mjooln.filesystem import Path, Folder, File, Serializer
from mjooln.trunk import Trunk
from mjooln.trunk.trunk import Part

HOME = Folder(HOME)

__all__ = [
    "HOME",
    "Math",
    "Text",
    "Tic",
    "Waiter",
    "to_flat",
    "from_flat",
    "Word",
    "Strand",
    "Strands",
    "Identity",
    "Zulu",
    "Crypt",
    "Path",
    "Folder",
    "File",
    "Serializer",
    "Atom",
    "Atoms",
    "Trunk",
    "Part",
]

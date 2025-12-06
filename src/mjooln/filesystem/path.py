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

from mjooln.primitives.zulu import Zulu

import os
import sys
from pathlib import PurePath

# In Python 3.11, we need to subclass the concrete path class, not Path
if os.name == 'nt':
    from pathlib import WindowsPath as _PathBase
else:
    from pathlib import PosixPath as _PathBase


class Path(_PathBase):
    """Extended pathlib.Path with mjooln conventions"""

    FOLDER_SEPARATOR = "/"
    PATH_CHARACTER_LIMIT = 256

    LINUX = "linux"
    WINDOWS = "windows"
    OSX = "osx"

    @classmethod
    def platform(cls):
        """Get platform name"""
        if os.name == 'posix':
            return cls.LINUX if 'linux' in sys.platform else cls.OSX
        return cls.WINDOWS

    def __new__(cls, *args, **kwargs):
        # Handle empty args
        if not args:
            args = (os.getcwd(),)
        
        # Handle Path instances (glass pattern)
        if len(args) == 1 and isinstance(args[0], cls):
            return args[0]

        # Expand ~ and make absolute
        path_str = str(args[0])
        if path_str.startswith("~"):
            path_str = os.path.expanduser(path_str)
        if not os.path.isabs(path_str):
            path_str = os.path.abspath(path_str)

        # Create the Path instance
        return super().__new__(cls, path_str)

    def __repr__(self):
        return f"Path('{self}')"

    def as_file(self):
        """
        Create :class:`File` with same path

        :rtype: File
        """
        from mjooln import File

        return File(self)

    def as_folder(self):
        """
        Create :class:`Folder` with same path

        :rtype: Folder
        """
        from mjooln import Folder

        return Folder(self)

    def modified(self) -> Zulu:
        """Get last modification time as Zulu"""
        return Zulu.from_epoch(self.stat().st_mtime)

    def created(self) -> Zulu:
        """Get creation time as Zulu (Windows only, metadata change time on Unix)"""
        return Zulu.from_epoch(self.stat().st_ctime)

    def accessed(self) -> Zulu:
        """Get last access time as Zulu"""
        return Zulu.from_epoch(self.stat().st_atime)

    def size(self) -> int:
        """Get size in bytes"""
        return self.stat().st_size


if __name__ == '__main__':
    p = Path()
    print(p)
    # print(p.as_file())
    # print(p.as_folder())
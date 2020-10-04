import os
import glob
import logging
import socket
import psutil
from sys import platform

from mjooln.atom.zulu import Zulu
from mjooln.core.folder import Folder
from mjooln.core.file import File

logger = logging.getLogger(__name__)


class FileSystem:
    # TODO: Move factoryish methods in here from other path classes
    # TODO: Add convenience methods for Tree
    # TODO: Make separate folder for filesystem. Core has crypt and dicdoc

    @classmethod
    def walk(cls,
             folder: Folder,
             folders: bool = True,
             files: bool = True):
        for root, fos, fis in os.walk(folder):
            if folders:
                for fo in [Folder(x) for x in fos]:
                    yield fo
            if files:
                for fi in [File(x) for x in fis]:
                    yield fi

    @classmethod
    def files(cls,
              folder: Folder):
        return cls.walk(folder,
                        files=True,
                        folders=False)

    @classmethod
    def folders(cls,
                folder: Folder):
        return cls.walk(folder,
                        files=False,
                        folders=True)

    @classmethod
    def home(cls):
        return Folder.home()


if __name__ == '__main__':
    folder = Folder.home().append('dev/code/mjooln')
    for fo in FileSystem.files(folder):
        print(fo)

import os
import glob
import logging

from mjooln.filesystem.folder import Folder, FolderError
from mjooln.filesystem.file import File, FileError
from mjooln.filesystem.path import Path

logger = logging.getLogger(__name__)


class FileSystemError(Exception):
    pass


class FileSystem:
    # TODO: Move factoryish methods in here from other path classes
    # TODO: Add convenience methods for Tree
    # TODO: Make separate folder for filesystem. Core has crypt and dicdoc

    @classmethod
    def folder(cls, *args):
        return Folder.join(*args)

    @classmethod
    def file(cls, *args):
        return File.join(*args)

    @classmethod
    def _walk(cls,
             folder: Folder,
             folder_handler=None,
             file_handler=None):
        for root, fos, fis in os.walk(folder):
            if folder_handler:
                for fo in (cls.folder(root, x) for x in fos):
                    folder_handler(fo)
            if file_handler:
                for fi in (cls.file(root, x) for x in fis):
                    file_handler(fi)
    @classmethod
    def walk(cls,
             folder: Folder,
             include_folders: bool = True,
             include_files: bool = True):
        for root, fos, fis in os.walk(folder):
            if include_folders:
                for fo in (cls.folder(root, x) for x in fos):
                    yield fo
            if include_files:
                for fi in (cls.file(root, x) for x in fis):
                    yield fi

    @classmethod
    def files(cls,
              folder: Folder):
        return cls.walk(folder,
                        include_files=True,
                        include_folders=False)

    @classmethod
    def list_files(cls,
                   folder: Folder):
        return list(cls.files(folder=folder))

    @classmethod
    def folders(cls,
                folder: Folder):
        return cls.walk(folder,
                        include_files=False,
                        include_folders=True)

    @classmethod
    def list_folders(cls,
                     folder: Folder):
        return cls.folders(folder=folder)

    @classmethod
    def home(cls):
        return Folder.home()

    @classmethod
    def current(cls):
        return Folder.current()

    @classmethod
    def human_size(cls, size):
        # 2**10 = 1024
        power = 2 ** 10
        n = 0
        power_labels = {0: '', 1: 'k', 2: 'M', 3: 'G', 4: 'T'}
        while size > power:
            size /= power
            n += 1
        return size, power_labels[n] + 'B'

    @classmethod
    def disk_usage(cls,
                   folder: Folder,
                   include_folders: bool = False,
                   include_files: bool = True):
        """
        Recursively determines disk usage of all contents in folder

        :param folder:
        :param include_folders:
        :param include_files:
        :raise FileSystemError: If folder does not exist
        :return: Disk usage of folder and subfolders
        :rtype: int
        """
        if not folder.exists():
            raise FileSystemError(f'Cannot determine disk usage of '
                                  f'non existent folder: {folder}')
        size = 0
        for root, fos, fis in os.walk(folder):
            if include_folders:
                for fo in [cls.folder(root, x) for x in fos]:
                    size += fo.size()
            if include_files:
                for fi in [cls.file(root, x) for x in fis]:
                    size += fi.size()
        return size

    @classmethod
    def list(cls,
             folder: Folder,
             pattern: str = '*',
             recursive: bool = False,
             include_files: bool = True,
             include_folders: bool = True):
        """ Filter paths in folder with given pattern

        Wrapper for ``glob.glob``, with conversion to File and Folder
        objects.

        :raises PathError: If path does not exist, or if path is not a folder
            (cannot list a file)
        :param pattern: Search pattern
        :param recursive: Recursive flag (when True, all subfolders will be
            searched)
        :type recursive: bool
        :returns: Generator of files and folders in folder
        :rtype: generator
        """
        if not folder.exists():
            raise FileSystemError(f'Cannot glob/list a non existent '
                                  f'folder: {folder}')
        if recursive:
            paths = glob.glob(folder.append('**', pattern),
                              recursive=recursive)
        else:
            paths = glob.glob(folder.append(pattern))
        res = []
        for path in paths:
            if include_files and Path(path).is_file():
                res.append(File(path))
            if include_folders and Path(path).is_folder():
                res.append(Folder(path))
        return res

    @classmethod
    # TODO: MOve to filesystem
    def dev_print_tree(cls, startpath):
        for root, dirs, files in os.walk(startpath):
            level = root.replace(startpath, '').count(os.sep)
            indent = ' ' * 4 * (level)
            print('{}{}/'.format(indent, os.path.basename(root)))
            subindent = ' ' * 4 * (level + 1)
            for f in files:
                print('{}{}'.format(subindent, f))
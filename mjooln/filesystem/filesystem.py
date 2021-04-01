# import os
# import glob
# import logging
#
# from mjooln.filesystem import Folder, FolderError
# from mjooln.filesystem import File, FileError
# from mjooln.filesystem import Path, PathError
#
# logger = logging.getLogger(__name__)
#
#
# class FileSystemError(Exception):
#     pass
#
#
# class FileSystem:
#     # TODO: Move factoryish methods in here from other path classes
#     # TODO: Add convenience methods for Tree
#     # TODO: Make separate folder for filesystem. Core has crypt and dicdoc
#     # TODO: Allow none as input to liste etc, so that a default can be used (current dir for ex)
#     # TODO: Change all to staticmethod
#
#     @classmethod
#     def folder(cls, *args):
#         return Folder.join(*args)
#
#     @classmethod
#     def file(cls, *args):
#         return File.join(*args)
#
#     # @classmethod
#     # def _walk(cls,
#     #          folder: Folder,
#     #          folder_handler=None,
#     #          file_handler=None):
#     #     for root, fos, fis in os.walk(folder):
#     #         if folder_handler:
#     #             for fo in (cls.folder(root, x) for x in fos):
#     #                 folder_handler(fo)
#     #         if file_handler:
#     #             for fi in (cls.file(root, x) for x in fis):
#     #                 file_handler(fi)
#
#
#
#
#
#
#
#
#     @classmethod

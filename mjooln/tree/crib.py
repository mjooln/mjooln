import logging
from functools import lru_cache

from mjooln.core import Settings
from mjooln.core.doc import Doc
from mjooln.atom.zulu import Zulu
from mjooln.atom.key import Key
from mjooln.atom.atom import Atom
from mjooln.filesystem.file import FileName, File
from mjooln.tree.ground import Ground

logger = logging.getLogger(__name__)


class CribError(Exception):
    pass


class Crib:
    # TODO: Should this inherit tree? Make regular version first

    LOG = Settings.get_key('CRIB', 'LOG')
    LOG_DAYS = Settings.get_key('CRIB', 'LOG_DAYS')
    LOG_COUNT = Settings.get_key('CRIB', 'LOG_COUNT')

    _last_cleanup = Zulu().add(days=-1)

    # Check that both do not have a value, causing conflict
    if sum([LOG_DAYS is None, LOG_COUNT is None]) > 1:
        raise CribError(f'Invalid settings. Need either LOG_DAYS or LOG_COUNT, '
                        f'or none of them. Currently both have a value')
    FOLDER = Ground.crib()

    @classmethod
    # TODO: Use lrucache to remember (check how it works with inputs)
    def folder(cls, key):
        key = Key.glass(key)
        return cls.FOLDER.append(key.elements())

    @classmethod
    def new(cls, key, extension='yaml'):
        key = Key.glass(key)
        atom = Atom(key)
        name = FileName.make(atom.seed(),
                             extension=extension)
        if not cls.LOG:
            # Remove existing files if any
            cls.folder(key).empty()
        return File.join(cls.folder(key), name)

    @classmethod
    def _cleanup_log(cls, folder):
        if cls._last_cleanup > Zulu().add(days=-1):
            return
        if cls.LOG_COUNT:
            paths = folder.list()
            if len(paths) > cls.LOG_COUNT:
                paths.sort()
                for path in paths[:-cls.LOG_COUNT]:
                    File(path).delete()
        elif cls.LOG_DAYS:
            paths = folder.list()
            files = [File(x) for x in paths]
            zulus = [Zulu.from_seed(x.stub())
                     for x in files]
            min_zulu = Zulu().add(days=-cls.LOG_DAYS)
            for zulu, file in zip(zulus, files):
                if zulu < min_zulu:
                    file.delete()

    @classmethod
    def get(cls, key):
        key = Key.glass(key)
        files = cls.folder(key).list()
        if len(files) > 0:
            files.sort()
            return File.glass(files[-1])
        else:
            return cls.new(key)

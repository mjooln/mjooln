"""
TODO
Add proper list and walk functions, which all ignore .trunk
Add fast versions with strings and slow versions with the proper classes.

Alternatively, update filesystem with these methods, and then override to
ignore .trunk. For example, use the fast version to ignore trunk, and then
add the proper class.

"""
import logging
from mjooln.exception import RootError, PixieInPipeline
from mjooln.core.config import Config
from mjooln.core.doc import Doc
from mjooln.core.dic import Dic
from mjooln.atom.key import Key
from mjooln.atom.atom import Atom
from mjooln.filesystem import Path, File, Folder


class NoRoot(Exception):
    pass


class DuplicateRoot(Exception):
    pass


class RootConfig:
    __path = File(Config.ROOT_PATH)

    _default = {
        'scan': True,
        'scan_folders': Path.mountpoints(),
    }

    roots = dict()

    if __path.exists():
        roots = __path.read()

    @classmethod
    def add(cls, atom, folder):
        key = atom.key()
        if key.seed() in cls.roots:
            raise DuplicateRoot(f'Key {key} already exists. Try again')
        cls.roots[key.seed()] = {
            'atom': atom.to_doc(),
            'folder': str(folder),
        }
        cls.__path.write(cls.roots)

    @classmethod
    def root_folder(cls, key):
        key = Key.glass(key)
        if not key.seed() in cls.roots:
            raise NoRoot(f'No root called {key}')
        return Folder(cls.roots[key.seed()]['folder'])
    # self.scan = scan or True
    # self.scan_folders = scan_folders or Path.mountpoints()

    # def roots(self):


# class Trunk(Doc):


class Root(Doc):
    __pixie = Config.PIXIE_IN_PIPELINE
    __species = 'root'

    logger = logging.getLogger(__name__)
    TRUNK = 'trunk'
    TRUNKFOLDER = f'.{TRUNK}'
    TRUNKFILE = f'.{TRUNK}.yaml'
    HOME = Key('home')

    @classmethod
    def is_trunk(cls, folder):
        folder = Folder.glass(folder)
        return folder.name() == cls.TRUNKFOLDER

    @classmethod
    def is_trunkfile(cls, file):
        file = File.glass(file)
        return file.name() == cls.TRUNKFILE and \
               file.folder().name() == cls.TRUNKFOLDER

    @classmethod
    def folder_to_trunk(cls, folder):
        if cls.is_trunk(folder):
            if cls.__pixie:
                raise PixieInPipeline(f'Folder is already trunk: {folder}')
            return folder
        else:
            return folder.append(cls.TRUNKFOLDER)

    @classmethod
    def trunk_to_folder(cls, trunk):
        trunk = Folder.glass(trunk)
        if not cls.is_trunk(trunk):
            if cls.__pixie:
                raise PixieInPipeline(f'Folder is not trunk: {trunk}')
            return trunk
        else:
            return trunk.parent()

    @classmethod
    def _plant_at_home(cls):
        return cls.plant(Folder.home(), cls.HOME)

    @classmethod
    def plant(cls,
              folder,
              key,
              **kwargs):
        """
        Create a new root in folder, with given key and kwargs

        :param folder: Folder where the root will be created
        :type folder: Folder
        :param key: Root key, following :class:`.Key` limitations
        :type key: Key
        :param kwargs: Attributes to add to root
        :return: Created root
        :rtype: Root
        """

        # TODO: Require Ground to plant Root?
        folder = Folder.glass(folder)
        if cls.__pixie:
            if cls.TRUNKFOLDER in folder:
                raise PixieInPipeline(f'Cannot create root within root: '
                                      f'{folder}')
        folder.touch()
        key = Key.glass(key)
        trunk_folder = folder.append(cls.TRUNKFOLDER)
        if trunk_folder.exists():
            raise RootError(f'Cannot plant root in folder which is already'
                            f'root: {folder}')
        atom = Atom(key)
        root = Doc(atom=atom.to_doc(),
                   species=cls.__species,
                   lock=None).to_doc()
        file = trunk_folder.file(cls.TRUNKFILE)
        file.write(root)
        trunk = trunk_folder.append(cls.TRUNK)
        trunk.touch()
        RootConfig.add(atom, folder)
        return Root(key)

    @classmethod
    def from_doc(cls, doc: dict):
        root = cls(doc['atom']['key'])
        if cls.__pixie:
            if root.atom.identity() != doc['atom']['identity']:
                raise PixieInPipeline(f'Identity mismatch between ')

    @classmethod
    def home(cls):
        try:
            return cls(cls.HOME)
        except NoRoot:
            cls.logger.info('Create home root')
            return cls._plant_at_home()

    @classmethod
    def trunk_in_folder(cls, folder):
        return cls.TRUNKFOLDER in Folder.listdir(folder)

    @classmethod
    def get(cls, folder):
        folder = Folder.glass(folder)
        if cls.is_trunk(folder):
            return cls.from_trunk_folder(folder)
        elif cls.trunk_in_folder(folder):
            return cls.from_folder(folder)
        else:
            return cls.from_parents(folder)

    @classmethod
    def from_parents(cls, folder):
        folder = Folder.glass(folder)
        while folder != folder.parent():
            folder = folder.parent()
            if cls.trunk_in_folder(folder):
                return cls.from_folder(folder)
        raise NoRoot(f'No root found in parents: {folder}')

    @classmethod
    def from_folder(cls, folder):
        folder = Folder.glass(folder)
        return cls.from_trunk_folder(
            folder.append(cls.TRUNKFOLDER))

    @classmethod
    def from_trunk_folder(cls, folder):
        folder = Folder.glass(folder)
        return cls.from_trunk_file(
            folder.file(cls.TRUNKFILE))

    @classmethod
    def from_trunk_file(cls, trunk_file):
        trunk_file = File.glass(trunk_file)
        doc = trunk_file.read()
        atom = Atom.from_doc(doc['atom'])
        return cls(atom.key())

    def __init__(self, key):
        super().__init__()
        self.folder = RootConfig.root_folder(key)
        self.__trunk_folder = self.folder.append(self.TRUNKFOLDER)
        self.__trunk_file = self.__trunk_folder.file(self.TRUNKFILE)
        self.trunk = self.__trunk_folder.append(self.TRUNK)
        self.trunk.touch()
        doc = self.__trunk_file.read()
        self.atom = Atom.from_doc(doc['atom'])
        if self.__pixie:
            species_asleep = doc['species']
            if species_asleep != self.__species:
                raise PixieInPipeline(f'Species mismatch. '
                                      f'Species asleep: {species_asleep};'
                                      f'Species awake: {self.__species}')


if __name__ == '__main__':
    # f = Folder.home().append('test_root_again')
    # r = Root.plant(f, 'test_me')
    logging.basicConfig(level=logging.DEBUG)
    r = Root.get('/Users/vemund/test_root_again')
    r.print()

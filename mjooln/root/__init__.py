"""
TODO
Add proper list and walk functions, which all ignore .trunk
Add fast versions with strings and slow versions with the proper classes.

Alternatively, update filesystem with these methods, and then override to
ignore .trunk. For example, use the fast version to ignore trunk, and then
add the proper class.

"""
import logging
from mjooln.exception import RootError, PixieInPipeline, NoRoot, DuplicateRoot, \
    GroundProblem, ImaginaryTrunk, AtomError
from mjooln.core.config import Config
from mjooln.core.doc import Doc
from mjooln.core.name import Name
from mjooln.core.dic import Dic
from mjooln.atom.key import Key
from mjooln.atom.atom import Atom
from mjooln.filesystem import Path, File, Folder


class Trunk(Folder, Doc):
    __pixie = Config.PIXIE_IN_PIPELINE
    __NAME = 'trunk'
    __EXTENSION = Config.TRUNK_EXTENSION
    __FOLDER = f'.{__NAME}'
    __FILE = f'.{__NAME}.{__EXTENSION}'
    __HOME = 'home'

    __GROUND = Key('ground')
    __TREE = Key('tree')
    __ORIGIN = Key(__NAME)
    __ORIGINS = [__ORIGIN, __GROUND, __TREE]

    @classmethod
    def _paths(cls, folder):
        folder = Folder.glass(folder)
        trunk_folder = folder.append(cls.__FOLDER)
        trunk_file = trunk_folder.file(cls.__FILE)
        return folder, trunk_folder, trunk_file

    @classmethod
    def is_valid(cls, folder):
        folder, trunk_folder, trunk_file = cls._paths(folder)
        if not folder.exists():
            raise ImaginaryTrunk(f'Containing folder does not exist: '
                                 f'{folder}')
        if not trunk_folder.exists():
            raise ImaginaryTrunk(f'Trunk folder does not exist: '
                                 f'{trunk_folder}')
        if not trunk_file.exists():
            raise ImaginaryTrunk(f'Trunk file does not exist: '
                                 f'{trunk_file}')
        if trunk_file.size() == 0:
            raise ImaginaryTrunk(f'Trunk file is empty: '
                                 f'{trunk_file}')
        try:
            doc = trunk_file.read()
        except Exception as e:
            raise ImaginaryTrunk(f'Cannot read trunk file: '
                                 f'{trunk_file}; '
                                 f'Exception: {e}') from e

        if not 'atom' in doc:
            raise ImaginaryTrunk(f'No \'atom\' in trunk file: '
                                 f'{trunk_file}; '
                                 f'Keys found: {doc.keys()}')
        try:
            _ = Atom.from_doc(doc['atom'])
        except Exception as e:
            atom_entry = doc['atom']
            raise ImaginaryTrunk(f'Could not parse atom: '
                                 f'{atom_entry}; '
                                 f'Exception: {e}') from e
        if not 'origin' in doc:
            raise ImaginaryTrunk(f'No \'origin\' in trunk file: '
                                 f'{trunk_file}; '
                                 f'Keys found: {doc.keys()}')
        if not doc['origin'] in cls.__ORIGINS:
            origin = doc['origin']
            raise ImaginaryTrunk(f'Invalid \'origin\' in trunk file: '
                                 f'{origin}; '
                                 f'Allowed origins:: {cls.__ORIGINS}')
        if doc['folder'] != folder:
            fo = doc['folder']
            raise ImaginaryTrunk(f'Invalid folder in trunk file: {fo}')

    @classmethod
    def is_in(cls, folder):
        try:
            cls.is_valid(folder)
            return True
        except ImaginaryTrunk:
            return False

    # @classmethod
    # def list_seeds(cls, folder):
    #     paths = cls.folder_to_trunk(folder).list('.*')
    #     seeds = []
    #     for path in paths:
    #         try:
    #
    #     return [Atom.find_seeds(x) for x in seeds
    #             if Atom.is_seed(x)]

    #
    #     @classmethod
    #     def is_trunkfile(cls, file):
    #         file = File.glass(file)
    #         return file.name() == cls.__TRUNKFILE and \
    #                file.folder().name() == cls.__TRUNKFOLDER
    #
    # @classmethod
    # def folder_to_trunk(cls, folder):
    #     if cls.is_trunk(folder):
    #         if cls.__pixie:
    #             raise PixieInPipeline(f'Folder is already trunk: {folder}')
    #         return folder
    #     else:
    #         return folder.append(cls.__FOLDER)

    #
    #     @classmethod
    #     def trunk_to_folder(cls, trunk):
    #         trunk = Folder.glass(trunk)
    #         if not cls.is_trunk(trunk):
    #             if cls.__pixie:
    #                 raise PixieInPipeline(f'Folder is not trunk: {trunk}')
    #             return trunk
    #         else:
    #             return trunk.parent()

    @classmethod
    def make(cls, folder, atom, **kwargs):
        folder = Folder.glass(folder)
        atom = Atom.glass(atom)
        trunk = cls(folder, atom, **kwargs)
        trunk.create()
        return trunk

    @classmethod
    def from_doc(cls, doc: dict):
        folder = Folder.glass(doc.pop('folder'))
        atom = Atom.from_doc(doc.pop('atom'))
        origin = Key.glass(doc.pop('origin'))
        if cls.__pixie:
            if origin not in cls.__ORIGINS:
                raise PixieInPipeline(f'Invalid origin: {origin}; '
                                      f'Allowed origins: {cls.__ORIGINS}')
        return cls(folder, atom, **doc)

    #
    # @classmethod
    # def home(cls):
    #     trunk = cls(Folder.home(), Atom(cls.__HOME))
    #     trunk.touch()
    #     return trunk

    def __new__(cls, folder, atom, **kwargs):
        folder, trunk_folder, trunk_file = cls._paths(folder)
        self = Folder.__new__(cls, trunk_folder)
        self.origin = cls.__ORIGIN
        self.folder = folder
        self.atom = atom
        self.__file = trunk_file
        return self

    def __init__(self, folder, atom, **kwargs):
        # folder and atom are handled in __new__
        if self.__pixie:
            if 'origin' in kwargs:
                raise PixieInPipeline('Cannot insert \'origin\' in '
                                      'constructor')
            # try:
            #     self.is_valid(folder)
            # except ImaginaryTrunk as it:
            #     raise PixieInPipeline(f'Invalid trunk: {it}') from it
        Doc.__init__(self, **kwargs)

    def to_doc(self,
               ignore_private: bool = True):
        doc = super().to_doc(ignore_private=ignore_private)
        doc['origin'] = str(doc['origin'])
        doc['folder'] = str(doc['folder'])
        doc['atom'] = doc['atom'].to_doc()
        return doc

    def __str__(self):
        return str(f'{self.folder} [{self.atom.key()}]')

    def __repr__(self):
        return f'Trunk(\'{self.folder}\', Atom(\'{self.atom.key()}\'))'

    # def verify(self):
    #     if not self.__file.exists():
    #         raise ImaginaryTrunk(f'No trunk file: {self.__file}')
    #     if not self.exists():
    #         raise ImaginaryTrunk(f'No trunk: {self}')
    #     doc = self.__file.read()
    #     atom = Atom.from_doc(doc)
    #     if atom != self.atom:
    #         raise ImaginaryTrunk(f'Atom mismatch')

    def create(self, error_if_exists=True):
        self.folder.create(error_if_exists=error_if_exists)
        super().create(error_if_exists=error_if_exists)
        self._create_file(force=not error_if_exists)

    def _cast(self):
        self.folder = Folder(self.folder)
        self.origin = Key(self.origin)
        self.atom = Atom.from_doc(self.atom)

    def _create_file(self, force=True):
        if self.__file.exists() and self.__file.size() > 0:
            if not force:
                raise ImaginaryTrunk(f'Trunk file exists: {self.__file}; '
                                     f'Use touch()')
            atom = self.atom
            origin = self.origin
            doc = self.__file.read()
            self.add(doc)
            self._cast()
            if self.__pixie:
                if origin != self.origin:
                    raise ImaginaryTrunk(f'Origin mismatch: '
                                         f'In object: {origin}; '
                                         f'In file: {self.origin}')
                if atom.key() != self.atom.key():
                    raise PixieInPipeline(f'Key mismatch. '
                                          f'In object: {atom.key()}; '
                                          f'In file: {self.atom.key()}')
                if origin != self.__ORIGIN:
                    raise ImaginaryTrunk(f'Invalid origin: {origin}; '
                                         f'Valid origins are: {self.__ORIGINS}')
        else:
            self.__file.write(self.to_doc())

    def touch(self):
        self.create(error_if_exists=False)


if __name__ == '__main__':
    # f = Folder.home().append('test_root_again')
    # r = Root.plant(f, 'test_me')
    logging.basicConfig(level=logging.DEBUG)
    # print(Trunk.is_trunk(Folder.home()))
    t = Trunk(Folder.home(), Atom('test'))
    t.print()
    print(t)
    print(t.__repr__())
    # t = Trunk(Folder.home(), Atom('test'))
    # t.print()

#
# class RootConfig:
#     __path = File(Config.ROOT_PATH)
#
#     _default = {
#         'scan': True,
#         'scan_folders': Path.mountpoints(),
#     }
#
#     roots = dict()
#
#     if __path.exists():
#         roots = __path.read()
#
#     @classmethod
#     def add(cls, atom, folder):
#         key = atom.key()
#         if key.seed() in cls.roots:
#             raise DuplicateRoot(f'Key {key} already exists. Try again')
#         cls.roots[key.seed()] = {
#             'atom': atom.to_doc(),
#             'folder': str(folder),
#         }
#         cls.__path.write(cls.roots)
#
#     @classmethod
#     def root_folder(cls, key):
#         key = Key.glass(key)
#         if not key.seed() in cls.roots:
#             raise NoRoot(f'No root called {key}')
#         return Folder(cls.roots[key.seed()]['folder'])
# self.scan = scan or True
# self.scan_folders = scan_folders or Path.mountpoints()

# def roots(self):


#
# class Ground(Root):
#     __pixie = Config.PIXIE_IN_PIPELINE
#
#     _origin = 'ground'
#     _species = None
#
#     def plant(cls,
#               folder,
#               key,
#               **kwargs):
#         raise GroundProblem('Cannot plant ground. Use settle()')
#
#     @classmethod
#     def _settle_at_home(cls):
#         return super().plant(Folder.home(), cls.HOME)
#
#     @classmethod
#     def home(cls):
#         try:
#             return cls(cls.HOME)
#         except NoRoot:
#             cls.logger.info(f'Settle ground \'home\' in home folder: '
#                             f'{Folder.home()}')
#             return cls._settle_at_home()
#
#     @classmethod
#     def settle(cls,
#                folder,
#                key,
#                **kwargs):
#         super().plant(folder=folder,
#                       key=key,
#                       **kwargs)
#
# #
# class Root(Doc):
#
#     __pixie = Config.PIXIE_IN_PIPELINE
#     __origin = 'root'
#
#     logger = logging.getLogger(__name__)
#
#     HOME = Key('home')
#

#
#     @classmethod
#     def _species(cls):
#         return Name.camel_to_snake(cls.__name__)
#
#     @classmethod
#     def plant(cls,
#               folder,
#               key,
#               zulu=None,
#               identity=None,
#               **kwargs):
#         """
#         Create a new root in folder, with given key and kwargs
#
#         :param folder: Folder where the root will be created
#         :type folder: Folder
#         :param key: Root key, following :class:`.Key` limitations
#         :type key: Key
#         :param kwargs: Attributes to add to root
#         :return: Created root
#         :rtype: Root
#         """
#
#         # TODO: Require Ground to plant Root?
#         folder = Folder.glass(folder)
#         if cls.__pixie:
#             if cls.__TRUNKFOLDER in folder:
#                 raise PixieInPipeline(f'Cannot create root within root: '
#                                       f'{folder}')
#         folder.touch()
#         key = Key.glass(key)
#         trunk_folder = folder.append(cls.__TRUNKFOLDER)
#         if trunk_folder.exists():
#             raise RootError(f'Cannot plant root in folder which is already'
#                             f'root: {folder}')
#         atom = Atom(key)
#         root = Doc(atom=atom.to_doc(),
#                    origin=cls.__origin,
#                    species=cls._species(),
#                    lock=None).to_doc()
#         file = trunk_folder.file(cls.__TRUNKFILE)
#         file.write(root)
#         trunk = trunk_folder.append(cls.__TRUNK)
#         trunk.touch()
#         RootConfig.add(atom, folder)
#         return Root(key)
#
#     @classmethod
#     def from_doc(cls, doc: dict):
#         root = cls(doc['atom']['key'])
#         if cls.__pixie:
#             if root.atom.identity() != doc['atom']['identity']:
#                 raise PixieInPipeline(f'Identity mismatch between ')
#
#     @classmethod
#     def trunk_in_folder(cls, folder):
#         return cls.__TRUNKFOLDER in Folder.listdir(folder)
#
#     @classmethod
#     def get(cls, folder):
#         folder = Folder.glass(folder)
#         if cls.is_trunk(folder):
#             return cls.from_trunk_folder(folder)
#         elif cls.trunk_in_folder(folder):
#             return cls.from_folder(folder)
#         else:
#             return cls.from_parents(folder)
#
#     @classmethod
#     def from_parents(cls, folder):
#         folder = Folder.glass(folder)
#         while folder != folder.parent():
#             folder = folder.parent()
#             if cls.trunk_in_folder(folder):
#                 return cls.from_folder(folder)
#         raise NoRoot(f'No root found in parents: {folder}')
#
#     @classmethod
#     def from_folder(cls, folder):
#         folder = Folder.glass(folder)
#         return cls.from_trunk_folder(
#             folder.append(cls.__TRUNKFOLDER))
#
#     @classmethod
#     def from_trunk_folder(cls, folder):
#         folder = Folder.glass(folder)
#         return cls.from_trunk_file(
#             folder.file(cls.__TRUNKFILE))
#
#     @classmethod
#     def from_trunk_file(cls, trunk_file):
#         trunk_file = File.glass(trunk_file)
#         doc = trunk_file.read()
#         atom = Atom.from_doc(doc['atom'])
#         return cls(atom.key())
#
#     @classmethod
#     def get(cls, key):
#         key = Key.glass(key)
#         root = cls(folder=RootConfig.root_folder(key),
#                    atom=None)
#
#     @classmethod
#     def from_dict(cls,
#                   di: dict):
#
#
#     def __init__(self,
#                  atom,
#                  folder,
#                  origin=__origin,
#                  species=_species(),
#                  **kwargs):
#         super().__init__(**kwargs)
#         self.atom = atom
#         self.folder = Folder.glass(folder)
#         self.folder.touch()
#         self.__trunk_folder = self.folder.append(self.__TRUNKFOLDER)
#         self.__trunk_file = self.__trunk_folder.file(self.__TRUNKFILE)
#         self.trunk = self.__trunk_folder.append(self.__TRUNK)
#         self.trunk.touch()
#
#         self.origin = doc['origin']
#
#
#
#         if self.__pixie and self.origin != self.__origin:
#             raise PixieInPipeline(f'Origin mismatch. '
#                                   f'Origin class: {self.__origin};'
#                                   f'Origin on disk: {self.origin}')
#
#         self.species = doc['species']
#         if self.__pixie and self.species != self._species():
#             raise PixieInPipeline(f'Species mismatch. '
#                                   f'Species class: {self._species()};'
#                                   f'Species on disk: {self.species}')
#

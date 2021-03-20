"""
TODO
Add proper list and walk functions, which all ignore .trunk
Add fast versions with strings and slow versions with the proper classes.

Alternatively, update filesystem with these methods, and then override to
ignore .trunk. For example, use the fast version to ignore trunk, and then
add the proper class.

"""
import logging
from mjooln.exception import RootError, PixieInPipeline, NoRoot, DuplicateTrunk, \
    GroundProblem, ImaginaryTrunk, AtomError, NoTrunk
from mjooln.core.config import Config
from mjooln.core.doc import Doc
from mjooln.core.name import Name
from mjooln.core.dic import Dic
from mjooln.atom.key import Key
from mjooln.atom.atom import Atom
from mjooln.filesystem import Path, File, Folder


class Trunk(Folder, Doc):
    __pixie = Config.PIXIE_IN_PIPELINE

    logger = logging.getLogger(__name__)

    TRUNK = Key('trunk')
    GROUND = Key('ground')
    TREE = Key('tree')
    ORIGINS = [TRUNK, GROUND, TREE]
    ORIGIN = TRUNK

    __EXTENSION = Config.TRUNK_EXTENSION
    __FOLDER = f'.{TRUNK}'
    __FILE = f'.{TRUNK}.{__EXTENSION}'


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
        if not doc['origin'] in cls.ORIGINS:
            origin = doc['origin']
            raise ImaginaryTrunk(f'Invalid \'origin\' in trunk file: '
                                 f'{origin}; '
                                 f'Allowed origins:: {cls.ORIGINS}')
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
        Cave.add(trunk)
        return trunk

    @classmethod
    def from_doc(cls, doc: dict):
        folder = Folder.glass(doc.pop('folder'))
        atom = Atom.from_doc(doc.pop('atom'))
        origin = Key.glass(doc.pop('origin'))
        if cls.__pixie:
            if origin not in cls.ORIGINS:
                raise PixieInPipeline(f'Invalid origin: {origin}; '
                                      f'Allowed origins: {cls.ORIGINS}')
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
        self.origin = cls.ORIGIN
        self.folder = folder
        self.atom = atom
        self._file = trunk_file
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

    def exists(self):
        # TODO: Add check on file contents?
        # TODO: Create Docfile, which handles mirroring file and object contents
        # TODO: (possible by programmatically detect changes in object and file)
        return super().exists() and self._file.exists()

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
        super().create(error_if_exists=error_if_exists)
        self._create_file(force=not error_if_exists)

    def _cast(self):
        self.folder = Folder(self.folder)
        self.origin = Key(self.origin)
        self.atom = Atom.from_doc(self.atom)

    def _create_file(self, force=True):
        if self._file.exists() and self._file.size() > 0:
            if not force:
                raise ImaginaryTrunk(f'Trunk file exists: {self._file}; '
                                     f'Use touch()')
            atom = self.atom
            origin = self.origin
            doc = self._file.read()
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
                if origin != self.ORIGIN:
                    raise ImaginaryTrunk(f'Invalid origin: {origin}; '
                                         f'Valid origins are: {self.ORIGINS}')
        else:
            self._file.write(self.to_doc())

    def touch(self):
        self.create(error_if_exists=False)

    def destroy(self, empty=False, identity=None):
        if self.list():
            raise ImaginaryTrunk(f'Cannot destroy trunk which is not empty: '
                                 f'{self.atom}')
        else:
            self.logger.info(f'Destroying trunk: {self.atom}')
            self._file.delete()
            self.remove()









class Cave:
    __path = File(Config.TRUNK_PATH)

    trunks = dict()

    if __path.exists():
        trunks = __path.read()

    @classmethod
    def _save(cls):
        cls.__path.write(cls.trunks)


    @classmethod
    def add(cls, trunk: Trunk):
        key = trunk.atom.key()
        if key.seed() in cls.trunks:
            raise DuplicateTrunk(f'Key {key} already exists in cave. '
                                 f'Try again')
        cls.trunks[key.seed()] = trunk.to_doc()
        cls._save()

    @classmethod
    def get(cls, key):
        key = Key.glass(key)
        if key.seed() not in cls.trunks:
            raise NoTrunk(f'No trunk with key \'{key}\'; '
                          f'Existing trunks: {cls.trunks.keys()}')
        else:
            return Trunk.from_doc(cls.trunks[key.seed()])

    @classmethod
    def delete(cls, key, ignore_missing=False):
        key = Key.glass(key)
        if key.seed() in cls.trunks:
            cls.trunks.pop(key.seed())
            cls._save()
        else:
            if not ignore_missing:
                raise ImaginaryTrunk(f'Key \'{key}\' not found in cave')


class Ground(Trunk):
    __pixie = Config.PIXIE_IN_PIPELINE

    logger = logging.getLogger(__name__)

    ORIGIN = Trunk.GROUND

    HOME = 'home'

    # TODO: Consider making Structure a child class of Key (same for species)
    FOLDER = 'folder'
    STRUCTURES = [FOLDER]
    __STRUCTURE = FOLDER  # Simple folder, but with trunk

    @classmethod
    def make(cls, folder, atom, **kwargs):
        raise GroundProblem(f'Cannot make ground. Use settle()')

    @classmethod
    def settle(cls, folder, atom, **kwargs):
        return super().make(folder, atom, **kwargs)

    @classmethod
    def home(cls):
        try:
            return Cave.get(cls.HOME)
        except NoTrunk:
            cls.logger.info(f'Settle ground \'home\' in home folder: '
                            f'{Folder.home()}')
            return cls.settle(Folder.home(), Atom(cls.HOME))

    @classmethod
    def from_doc(cls, doc: dict):
        structure = Key.glass(doc['structure'])
        if cls.__pixie:
            if structure not in cls.STRUCTURES:
                raise PixieInPipeline(f'Invalid structure: {structure}; '
                                      f'Allowed structure: {cls.STRUCTURES}')

        return cls.from_doc(**doc)

    def __new__(cls, folder, atom, **kwargs):
        self = super().__new__(cls, folder, atom, **kwargs)
        self.structure = cls.__STRUCTURE
        return self

    def __init__(self, folder, atom, **kwargs):
        if self.__pixie:
            if 'structure' in kwargs:
                raise PixieInPipeline('Cannot insert \'structure\' in '
                                      'constructor')
        super().__init__(folder, atom, **kwargs)

    def to_doc(self,
               ignore_private: bool = True):
        doc = super().to_doc(ignore_private=ignore_private)
        doc['structure'] = str(doc['structure'])
        return doc


from mjooln import Atom, Doc


class Branch(Doc):
    KEY_ELEMENTS = 'keys'
    DATE_ELEMENTS = 'dates'
    TIME_ELEMENTS = 'times'

    KEY_DATE_TIME = [KEY_ELEMENTS, DATE_ELEMENTS, TIME_ELEMENTS]
    DATE_TIME_KEY = [DATE_ELEMENTS, TIME_ELEMENTS, KEY_ELEMENTS]
    _ORDER = KEY_DATE_TIME

    def __init__(self,
                 key_elements=None,
                 date_elements=3,
                 time_elements=0,
                 order=None):
        super(Branch, self).__init__()
        self.__key_elements = key_elements
        self.__date_elements = date_elements
        self.__time_elements = time_elements
        if not order:
            order = self._ORDER
        self.__order = order

    # def __str__(self):
    #     dic = {
    #         self.KEYS: self.__keys,
    #         self.DATES: self.__dates,
    #         self.TIMES: self.__times,
    #     }
    #     order =

    def __repr__(self):
        return f'Branch(key_elements={self.__key_elements}, ' \
               f'date_elements={self.__date_elements}, ' \
               f'time_elements={self.__time_elements}, ' \
               f'order={self.__order}'

    def __hash__(self):
        return hash((self.__key_elements,
                     self.__date_elements,
                     self.__time_elements,
                     self.__order))

    def __eq__(self, other):
        if isinstance(other, self.__class__):
            return self.__dict__ == other.__dict__
        else:
            return False

    def __ne__(self, other):
        return not self.__eq__(other)

    def to_dict(self,
                ignore_private: bool = True,
                recursive: bool = False):
        return {
            'key_elements': self.__key_elements,
            'date_elements': self.__date_elements,
            'time_elements': self.__time_elements,
            'order': self.__order,
        }

    def to_doc(self,
               ignore_private: bool = True):
        return self.to_dict()

    @classmethod
    def from_doc(cls, doc: dict):
        return cls.from_dict(doc)

    @classmethod
    def from_dict(cls,
                  data: dict):
        return cls(**data)

    def _grow(self,
              atom: Atom):
        return {
            self.KEY_ELEMENTS: atom.key_elements(self.__key_elements),
            self.DATE_ELEMENTS: atom.date_elements(self.__date_elements),
            self.TIME_ELEMENTS: atom.time_elements(self.__time_elements),
        }

    def grow(self,
             atom: Atom):
        dic = self._grow(atom)
        branch = []
        for element in self.__order:
            branch += dic[element]
        return branch

    # def levels_to_date(self):



if __name__ == '__main__':
    # f = Folder.home().append('test_root_again')
    # r = Root.plant(f, 'test_me')
    logging.basicConfig(level=logging.DEBUG)
    # print(Trunk.is_trunk(Folder.home()))
    t = Ground.home()
    t.print()
    print(t.exists())
    print(t)
    print(t.__repr__())
    # t = Trunk(Folder.home(), Atom('test'))
    # t.print()


# self.scan = scan or True
# self.scan_folders = scan_folders or Path.mountpoints()
#
# def roots(self):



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

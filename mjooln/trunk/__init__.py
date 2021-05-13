import logging

from mjooln.environment import *
from mjooln.exception import *
from mjooln.core import Doc
from mjooln.atom import Key, Atom
from mjooln.file import File, Folder

"""
TODO
Add proper list and walk functions, which all ignore .trunk
Add fast versions with strings and slow versions with the proper classes.

Alternatively, update filesystem with these methods, and then override to
ignore .trunk. For example, use the fast version to ignore trunk, and then
add the proper class.

"""


class Trunk(Doc):
    logger = logging.getLogger(__name__)

    TRUNK = Key('trunk')
    GROUND = Key('ground')
    TREE = Key('tree')
    ORIGINS = [TRUNK, GROUND, TREE]

    FILE_IS_RIGHT = True

    __EXTENSION = TRUNK_EXTENSION
    if not __EXTENSION == 'yaml':
        raise TrunkError(f'Unsupported extension: {__EXTENSION}')
    __FOLDER = f'.{TRUNK}'
    __FILE = f'.{TRUNK}.{__EXTENSION}'
    __ORIGIN = TRUNK

    @classmethod
    def _paths(cls, folder):
        folder = Folder.glass(folder)
        trunk_folder = folder.append(cls.__FOLDER)
        trunk_file = trunk_folder.file(cls.__FILE)
        return folder, trunk_folder, trunk_file

    @classmethod
    def make(cls, folder, atom, **kwargs):
        folder = Folder.glass(folder)
        atom = Atom.glass(atom)
        trunk = cls(folder, atom, **kwargs)
        trunk.touch()
        Cave.add(trunk)
        return trunk

    def create(self, error_if_exists=True):
        self.folder.create(error_if_exists=error_if_exists)
        self._create_file(force=not error_if_exists)

    def _shape(self, repair=False, investigate=False):
        def _raise_or_report(message, report, investigate=False):
            if PIXIE_IN_PIPELINE:
                raise PixieInPipeline(message)
            elif investigate:
                report.append(message)
            else:
                raise BrokenTrunk(message)

        folder, trunk_folder, trunk_file = self._paths(self.folder)
        report = []
        if not folder.exists():
            if repair:
                folder.create()
            else:
                _raise_or_report(
                    message=f'Containing folder does not exist: {folder}',
                    report=report,
                    investigate=investigate
                )
        if not trunk_folder.exists():
            if repair:
                trunk_folder.create()
            else:
                _raise_or_report(
                    message=f'Trunk folder does not exist: {trunk_folder}',
                    report=report,
                    investigate=investigate
                )
        if not trunk_file.exists():
            if repair:
                self._create_file()
            else:
                _raise_or_report(
                    message=f'Trunk file does not exist: {trunk_file}',
                    report=report,
                    investigate=investigate
                )
        if trunk_file.size() == 0:
            if repair:
                self._create_file(force=True)
            else:
                _raise_or_report(
                    message=f'Trunk file is empty: {trunk_file}',
                    report=report,
                    investigate=investigate
                )
        try:
            doc = trunk_file.read()
        except Exception as e:
            if repair:
                self._create_file(force=True)
                doc = self.to_doc()
            else:
                doc = None
                _raise_or_report(
                    message=f'Cannot read trunk file: {trunk_file}; '
                            f'Exception: {e}',
                    report=report,
                    investigate=investigate
                )
        if doc is not None:
            if 'atom' not in doc:
                if repair:
                    self._create_file(force=True)
                    doc = self.to_doc()
                else:
                    _raise_or_report(
                        message=f'No \'atom\' in trunk file: {trunk_file}; '
                                f'Keys found: {doc.keys()}',
                        report=report,
                        investigate=investigate
                    )
            else:
                try:
                    atom = Atom.from_doc(doc['atom'])
                    if atom != self.atom:

                        if repair:
                            self._create_file(force=True)
                        else:
                            _raise_or_report(
                                message=f'Atom mismatch between trunk instance '
                                        f'and trunk file. '
                                        f'File: {atom}; Instance: {self.atom}',
                                report=report,
                                investigate=investigate,
                            )
                except Exception as e:
                    if repair:
                        self._create_file(force=True)
                        doc = self.to_doc()
                    else:
                        atom_entry = doc['atom']
                        _raise_or_report(
                            message=f'Could not parse atom doc: {atom_entry}; '
                                    f'Exception: {e}',
                            report=report,
                            investigate=investigate
                        )
            if not 'origin' in doc:
                _raise_or_report(
                    message=f'No \'origin\' in trunk file: {trunk_file}; '
                            f'Keys found: {doc.keys()}',
                    report=report,
                    investigate=investigate
                )
            elif not doc['origin'] in self.ORIGINS:
                origin = doc['origin']
                _raise_or_report(
                    message=f'Invalid \'origin\' in trunk file: '
                            f'{origin}; '
                            f'Allowed origins:: {self.ORIGINS}',
                    report=report,
                    investigate=investigate
                )
            if doc['folder'] != folder:
                fo = doc['folder']
                _raise_or_report(
                    message=f'Invalid folder in trunk file: {fo}',
                    report=report,
                    investigate=investigate
                )
        if investigate:
            return report
        else:
            return None

    @classmethod
    def is_in(cls, folder):
        return folder.append(cls.__FOLDER).exists()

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
        trunk.touch()
        Cave.add(trunk)
        return trunk

    @classmethod
    def from_doc(cls, doc: dict):
        folder = Folder.glass(doc.pop('folder'))
        atom = Atom.from_doc(doc.pop('atom'))
        origin = Key.glass(doc.pop('origin'))
        if PIXIE_IN_PIPELINE:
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

    @classmethod
    def _origin(cls):
        return cls.__ORIGIN

    # def __new__(cls, folder, atom, **kwargs):
    #     return self

    def __init__(self, folder, atom, **kwargs):
        # folder and atom are handled in __new__
        if PIXIE_IN_PIPELINE:
            if 'origin' in kwargs:
                raise PixieInPipeline('Cannot insert \'origin\' in '
                                      'constructor')
            # try:
            #     self.is_valid(folder)
            # except ImaginaryTrunk as it:
            #     raise PixieInPipeline(f'Invalid trunk: {it}') from it
        folder, trunk_folder, trunk_file = self._paths(folder)
        self.origin = self._origin()
        self.__file = trunk_file
        super(Trunk, self).__init__(folder=trunk_folder,
                                    atom=atom,
                                    **kwargs)

    def to_doc(self):
        doc = super().to_doc()
        doc['origin'] = str(doc['origin'])
        doc['folder'] = str(doc['folder'])
        doc['atom'] = doc['atom'].to_doc()
        return doc

    def __repr__(self):
        return f'Trunk(\'{self.folder}\', \'{self.atom.__repr__()}\')'

    # def exists(self):
    #     # TODO: Add check on file contents?
    #     # TODO: Create Docfile, which handles mirroring file and object contents
    #     # TODO: (possible by programmatically detect changes in object and file)
    #     return super().exists() and self._file.exists()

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
        self._create_file(force=not error_if_exists)

    def _cast(self):
        self.folder = Folder(self.folder)
        self.origin = Key(self.origin)
        self.atom = Atom.from_doc(self.atom)

    def _create_file(self, force=True):
        if self.__file.exists() and self.__file.size() > 0:
            if not force:
                raise TrunkError(f'Trunk file exists: {self.__file}; '
                                 f'Use touch()')
            atom = self.atom
            origin = self.origin
            doc = self.__file.read_yaml()
            self.add(doc)
            self._cast()
            if PIXIE_IN_PIPELINE:
                if origin != self.origin:
                    raise PixieInPipeline(f'Origin mismatch: '
                                          f'In object: {origin}; '
                                          f'In file: {self.origin}')
                if atom.key() != self.atom.key():
                    raise PixieInPipeline(f'Key mismatch. '
                                          f'In object: {atom.key()}; '
                                          f'In file: {self.atom.key()}')
                if origin != self.__ORIGIN:
                    raise PixieInPipeline(f'Invalid origin: {origin}; '
                                          f'Valid origins are: {self.ORIGINS}')
        else:
            self.__file.write_yaml(self.to_doc())

    def touch(self):
        self.create(error_if_exists=False)

    # def add(self,
    #         dic: dict,
    #         ignore_private: bool = True):
    #     super().add(dic)
    #     self.__file.write_yaml(self.to_doc())

    def destroy(self, empty=False, identity=None):
        if self.folder.list():
            raise ImaginaryTrunk(f'Cannot destroy trunk which is not empty: '
                                 f'{self.atom}')
        else:
            self.logger.info(f'Destroying trunk: {self.atom}')
            self.__file.delete()
            self.folder.remove()
            Cave.delete(self.atom.key())


class Cave:
    __path = File(TRUNK_PATH)

    trunks = dict()

    if __path.exists():
        trunks = __path.read_yaml()

    @classmethod
    def _save(cls):
        cls.__path.write_yaml(cls.trunks)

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
    def exists(cls, key):
        key = str(key)
        return key in cls.trunks.keys()

    @classmethod
    def delete(cls, key, ignore_missing=False):
        key = Key.glass(key)
        if key.seed() in cls.trunks:
            cls.trunks.pop(key.seed())
            cls._save()
        else:
            if not ignore_missing:
                raise ImaginaryTrunk(f'Key \'{key}\' not found in cave')


class Ground(Folder, Trunk):
    logger = logging.getLogger(__name__)

    __ORIGIN = Trunk.GROUND

    HOME = 'home'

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
    def _structure(cls):
        return cls.__name__

    @classmethod
    def from_doc(cls, doc: dict):
        structure = Key.glass(doc['structure'])
        if PIXIE_IN_PIPELINE:
            if structure != cls._structure():
                raise PixieInPipeline(f'Invalid structure: {structure}; '
                                      f'Allowed structure: {cls._structure()}')

        return cls.from_doc(**doc)

    @classmethod
    def _origin(cls):
        return cls.__ORIGIN

    def __new__(cls, folder, atom, **kwargs):
        self = Folder.__new__(cls, folder)
        return self

    def __init__(self, folder, atom, **kwargs):
        Trunk.__init__(self, folder, atom, **kwargs)
        self.structure = self._structure()
        if self.__pixie:
            if 'structure' in kwargs:
                raise PixieInPipeline('Cannot insert \'structure\' in '
                                      'constructor')
        # super(Ground, self).__init__(folder, atom, **kwargs)

    def to_doc(self):
        doc = super().to_doc()
        doc['structure'] = str(doc['structure'])
        return doc

    def destroy(self, empty=False, identity=None):
        raise GroundProblem(f'Cannot destroy ground. Use unsettle()')

    def unsettle(self, empty=False, identity=None):
        self.destroy(empty=empty, identity=identity)


class Nutrient(Doc):
    """ Existing file within a tree that follows atom naming."""

    def __init__(self, file, atom=None, delete_original=True, **kwargs):
        super().__init__()
        self.delete_original = True
        file = File.glass(file)
        if atom:
            atom = Atom.glass(atom)
        else:
            atom = Atom.from_seed(file.stub())

        self.__atom = atom
        self.__file = file

    def to_dict(self,
                ignore_private: bool = True,
                recursive: bool = False):
        return {
            'file': str(self.__file),
            'atom': self.__atom,
        }

    def to_doc(self,
               ignore_private: bool = True):
        doc = self.to_dict()
        doc['atom'] = doc['atom'].to_doc()
        return doc

    def from_doc(cls, doc: dict):
        doc['atom'] = Atom.from_doc(doc['atom'])
        return cls.from_dict(doc)

    def atom(self):
        return self.__atom

    def file(self):
        return self.__file


# class Filter(Doc):
#
#     def __init__(self,
#                  pattern='*',
#                  getdate=None,
#                  ):
#         super().__init__(pattern=pattern,
#                          ge)


class Soil(Ground):

    def __init__(self, folder, atom, filters=None, **kwargs):
        super(Soil, self).__init__(folder, atom)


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
             nutrient: Nutrient):
        dic = self._grow(nutrient.atom())
        branch = []
        for element in self.__order:
            branch += dic[element]
        return branch

    # def levels_to_date(self):


class LeafError(Exception):
    pass


class Leaf(Doc):
    """ Existing file within a tree that follows atom naming."""

    COMPRESSED_EXTENSION = COMPRESSED_EXTENSION
    ENCRYPTED_EXTENSION = ENCRYPTED_EXTENSION

    def __init__(self,
                 extension='csv',
                 compress=False,
                 encrypt=False):
        super(Leaf, self).__init__()
        self.__extension = extension
        self.__compress = compress
        self.__encrypt = encrypt

    def to_dict(self,
                ignore_private: bool = True,
                recursive: bool = False):
        return {
            'extension': self.__extension,
            'compress': self.__compress,
            'encrypt': self.__encrypt,
        }

    def grow(self, nutrient: Nutrient):
        parts = [nutrient.atom().seed(), self.__extension]
        if self.__compress:
            parts += self.COMPRESSED_EXTENSION
        if self.__encrypt:
            parts += self.ENCRYPTED_EXTENSION
        return '.'.join(parts)


class Tree(Trunk):
    logger = logging.getLogger(__name__)

    __ORIGIN = Trunk.TREE

    @classmethod
    def make(cls, folder, atom, **kwargs):
        raise TreeError(f'Cannot make tree. Use plant()')

    @classmethod
    def plant(cls, folder, atom, **kwargs):
        return super().make(folder, atom, **kwargs)

    @classmethod
    def _species(cls):
        return cls.__name__

    @classmethod
    def from_doc(cls, doc: dict):
        species = Key.glass(doc['species'])
        if PIXIE_IN_PIPELINE:
            if species != cls._species():
                raise PixieInPipeline(f'Invalid species: {species}; '
                                      f'Expected: {cls._species()}')
        doc['branch'] = Branch.from_doc(doc['branch'])
        doc['leaf'] = Leaf.from_doc(doc['leaf'])
        return cls.from_doc(**doc)

    @classmethod
    def _origin(cls):
        return cls.__ORIGIN

    def __new__(cls, folder, atom,
                branch=Branch(),
                leaf=Leaf(),
                **kwargs):
        folder = Folder.glass(folder)
        atom = Atom.glass(atom)
        tree_folder = folder.append(atom.key().seed())
        if tree_folder.exists():
            raise TreeError(f'Tree folder already exists: {tree_folder}')
        tree_folder.create()
        self = super(Tree, cls).__new__(cls, tree_folder, atom, **kwargs)
        self.species = cls._species()
        self.branch = branch
        self.leaf = leaf
        return self

    def __init__(self, folder, atom,
                 branch=Branch(),
                 leaf=Leaf(),
                 **kwargs):
        if PIXIE_IN_PIPELINE:
            if 'species' in kwargs:
                raise PixieInPipeline('Cannot insert \'species\' in '
                                      'constructor')
        super(Tree, self).__init__(folder, atom, **kwargs)

    def to_doc(self):
        doc = super().to_doc()
        doc['species'] = str(doc['species'])
        doc['branch'] = doc['branch'].to_doc()
        doc['leaf'] = doc['leaf'].to_doc()
        return doc

    def grow(self, nutrient: Nutrient, **kwargs):
        branch = self.branch.grow(nutrient)
        folder = self.folder.append(branch)
        name = self.leaf.grow(nutrient)
        if nutrient.delete_original:
            nutrient.file().move(folder, name)
        else:
            nutrient.file().copy(folder, name)

    def destroy(self, empty=False, identity=None):
        raise TreeError('Cannot destroy tree. Use uproot()')

    def uproot(self, empty=False, identity=None):
        if self.list():
            raise TreeError('Tree is not empty. Cannot uproot')
        super().destroy(empty=empty, identity=identity)
        Folder(self).remove()

        # folder =

# if __name__ == '__main__':
#     # f = Folder.home().append('test_root_again')
#     # r = Root.plant(f, 'test_me')
#     logging.basicConfig(level=logging.DEBUG)
#     b = Branch()
#     a = Atom('test')
#
#
#     def test():
#         b.grow(a)
#
#
#     import timeit
#
#     print(timeit.Timer(test).timeit(number=1000) / 1000)
#     print(b.grow(a))
# print(Trunk.is_trunk(Folder.home()))
# t = Ground.home()
# t.print()
# print(t.exists())
# print(t)
# print(t.__repr__())
# t = Trunk(Folder.home(), Atom('test'))
# t.print()

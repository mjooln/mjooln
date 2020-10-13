import logging

from mjooln import Dic, Doc, File, Key, FileName, Folder, Atom, FileError, Path

logger = logging.getLogger(__name__)


class RootError(Exception):
    pass


class NotRootException(RootError):
    pass


class Root(Doc):
    """
    Combination of a folder and a file that defines a particular spot in
    the file system.

    .. warning:: Root is primarily meant to be used for inheritance, and
        not direct use

    Root key follows limitations of class :class:`.Key`.
    If root key is ``julian``,
    the following triplet of rules define a folder as a valid Root:

    1. Folder path is ``../julian``
    2. Folder contains a JSON file with name ``.julian.json``
    3. JSON file contains a dictionary, where one top level key is ``_root``,
       containing a :class:`.Root.RootDic` with ``Atom.key = 'julian'``

    This triplet defines a Root as valid independent of file system, database
    entry or configuration file entry, allowing it to be used as a standalone
    knot of data, identifiable by shape and not identity.

    The Root class also stores all attributes, except private, in the JSON
    file. The key ``_root`` is reserved for class private attributes.
    """
    # TODO: Add atom and species description. Also needs to be planted
    # TODO: Change key to name?
    # TODO: Allow compression and encryption

    #: Root class identifier
    ROOT = 'root'

    #: Current class species (this is Root)
    SPECIES = ROOT

    # TODO: Fix hack
    _FILE_WILDCARD = '.*.json'

    # _FILE_WILDCARD = f'{FileName.HIDDEN_STARTSWITH}*' \
    #                  f'{FileName.EXTENSION_SEPARATOR}{FileName.JSON_EXTENSION}'

    # class RootDoc(Doc):
    #     """
    #     Container for root specific variables:
    #
    #     - :class:`.Atom`
    #     - ``species``
    #     """
    #
    #     @classmethod
    #     def new(cls,
    #             key: Key,
    #             species: Key):
    #         return cls(Atom(key), species)
    #
    #     def __init__(self,
    #                  atom: Atom,
    #                  species: Key):
    #         self.atom = atom
    #         self.species = species
    #
    #     def __repr__(self):
    #         return f'RootDoc(atom={self.atom.__repr__()}, ' \
    #                f'species={self.species.__repr__()})'
    #
    #     @classmethod
    #     def from_doc(cls, doc: dict):
    #         atom = Atom.from_doc(doc['atom'])
    #         species = Key(doc['species'])
    #         return cls(atom, species)

    @classmethod
    def is_root(cls, folder):
        """
        Checks if folder is a valid root

        :param folder: Folder to check
        :type folder: Folder
        :return: True if folder is root, False if not
        :rtype: bool
        """
        try:
            _ = cls(folder)
            return True
        except NotRootException:
            return False

    @classmethod
    def _append_if_root(cls, roots, folder):
        try:
            root = cls(folder)
            roots.append(root)
        except NotRootException:
            pass

    @classmethod
    def find_all(cls, folder):
        """
        Find all roots in folder

        :param folder: Folder to search
        :type folder: Folder
        :return: List of roots found in folder
        :rtype: [Root]
        """
        path = Path.elf(folder)
        paths = path.glob(cls._FILE_WILDCARD, recursive=True)
        roots = []
        for path in paths:
            if path.is_file():
                file = File.elf(path)
                folder = file.folder()
                if file.stub() == folder.name():
                    if cls.is_root(folder):
                        cls._append_if_root(roots, folder)

        return roots

    @classmethod
    def plant(cls,
              folder: Folder,
              key: Key,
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
        if not folder.exists():
            raise RootError(f'Folder does not exist: {folder}; '
                            f'Cannot plant root in non existent folder. '
                            f'Use Folder.create() first')
        root_folder = folder.append(key)
        if root_folder.exists():
            raise RootError(f'Cannot plant root in existing folder: '
                            f'{root_folder}. '
                            f'Empty and remove folder first. '
                            f'Or use a different key.')
        root_folder.create()
        file = cls._file(root_folder)
        root = cls()
        root._atom = Atom(key)
        root._species = cls.SPECIES
        root._folder = folder
        if kwargs:
            if '_atom' in kwargs or '_species' in kwargs or '_folder' in kwargs:
                raise RootError(f'Invalid item(s) in kwargs: {kwargs}')
            root.add_only_existing(kwargs)
        doc = root.to_yaml(ignore_private=False)
        file.write(doc)
        return cls(root_folder)

    @classmethod
    def _file(cls,
              folder: Folder):
        file_name = FileName.make(stub=Key(folder.name()),
                                  extension=FileName.YAML,
                                  is_hidden=True)
        return File.join(folder, file_name)

    @classmethod
    def _dic(cls, folder, **kwargs):
        dic = Dic()
        dic._root = cls.RootDoc.new(folder.name(), cls.SPECIES)
        dic.add(kwargs)
        return dic.to_dict(ignore_private=False)

    @classmethod
    def elf(cls, folder, **kwargs):
        """
        Converts an existing folder to root, tolerating missing file but not
        invalid key. If a folder already is a valid root, it will be returned
        as root. The folder name must be a valid :class:`.Key`

        :raise RootError: If file already exists, but does not have the right
            key, or if it has an invalid format
        :param folder: Folder to convert to root
        :type folder: Folder
        :param kwargs: Attributes to add to root file
        :return: New or existing root
        :rtype: Root
        """
        if cls.is_root(folder):
            return cls(folder)

        folder = Folder.elf(folder)
        file = File.join(folder, cls._file_name(folder))

        if file.exists():
            try:
                dic = file.read()
                if isinstance(dic['_root'], Atom):
                    key = dic['_root'].key
                    if key == folder.name():
                        raise RootError(f'This seems to be a valid root, but '
                                        f'is_root said otherwise. Contact '
                                        f'the rather incompetent developer of '
                                        f'this module.')
                    else:
                        raise RootError(f'Root file already exists, but has '
                                        f'the wrong key. '
                                        f'Expected: key={folder.name()}, '
                                        f'Found: key={key}')
                else:
                    raise RootError(f'Root file already exists, but has '
                                    f'invalid format. Should be atom, but '
                                    f'contents is instead: {dic}')
            except FileError as fe:
                raise RootError(f'Root file exists, does not seem to be a '
                                f'valid JSON file. '
                                f'Original error from read: {fe}')
        else:
            folder.touch()
            file.write(cls._dic(folder, **kwargs))

        return cls(folder)

    @classmethod
    def from_doc(cls, doc: dict):
        if '_atom' not in doc \
                or '_species' not in doc \
                or 'folder' not in doc:
            raise RootError(f'Invalid root document. Use Root(folder) to '
                            f'open existing Root, and Root.plant(folder, key) '
                            f'to create new Root first')
        doc['_atom'] = Atom.from_doc(doc['_atom'])
        doc['_species'] = Key(doc['_species'])
        return cls.from_dict(doc)

    def __init__(self,
                 folder: Folder = None,
                 **kwargs):
        self._atom = None
        self._species = None
        self._folder = None
        if folder and not kwargs:
            # Load Root from existing folder and file
            self._folder = folder
            if not self._folder.exists():
                raise NotRootException(f'Root folder does not exist: '
                                       f'{self._folder}')
            file = self._file(self._folder)
            if not file.exists():
                raise NotRootException(f'Root file does '
                                       f'not exist: {file}')
            doc = file.read()
            if 'folder' in doc or '_folder' in doc:
                raise NotRootException(f'Root file contains folder data')
            doc['folder'] = folder
            root = self.from_doc(doc)
            if root._species != self.SPECIES:
                raise NotRootException(f'Invalid species for this root. '
                                       f'Class species: {self.SPECIES}; '
                                       f'Object species: {root._species}')
            if root.key() != root._folder.name():
                raise NotRootException(f'Key/folder mismatch. '
                                       f'key={self._atom.key}, '
                                       f'folder={self._folder}, '
                                       f'file={self._file(self._folder)}')
            return root
        elif folder and kwargs:
            # Instantiate full Root object
            self.add(kwargs, ignore_private=False)
            self._folder = folder
            if self._folder.name() != self._atom.key:
                raise RootError(f'Folder/Key mismatch. '
                                f'Input folder: {folder};'
                                f'Internal key: {self._atom.key}')
        elif not folder and not kwargs:
            # Return default object
            pass
        else:
            raise RootError(f'Cannot instantiate Root from kwargs, '
                            f'use Root(folder)')

    def to_doc(self,
               ignore_private: bool = True):
        doc = super().to_doc(ignore_private=ignore_private)
        if '_atom' not in doc or '_species' not in doc:
            doc['_atom'] = Atom.to_doc(self._atom)
            doc['_species'] = str(self._species)
        if '_folder' in doc:
            doc.pop('_folder')
        return doc

    def write(self):
        """
        Write all root attributes to file
        """
        self.verify()
        if self.key() != self._folder.name():
            raise RootError(f'Cannot write the wrong root key to root file. '
                            f'Should be same as folder name: '
                            f'{self._folder.name()}, '
                            f'but is: {self.key()}')
        file = self._file
        self._file.write(dic)

    def read(self):
        """
        Read all root attributes from file
        """
        doc = self._file(self._folder).read()
        self._add_dic(self._file.read(), ignore_private=False)
        self._root = self.RootDoc(**self._root)
        self.verify()

    def verify(self):
        """
        Verify that root is valid

        :raise NotRootException: If root is not valid
        """
        if self._folder.name() != self.key():
            raise NotRootException('Folder key mismatch')
        if self._file.stub() != self.key():
            raise NotRootException('File name key mismatch')

    def key(self):
        """
        Get root key

        :return: Root key
        :rtype: Key
        """
        return self._atom.key

    def zulu(self):
        """
        Get root zulu

        :return: Root zulu
        :rtype: Zulu
        """
        return self._atom.zulu

    def identity(self):
        """
        Get root identity

        :return: Root identity
        :rtype: Identity
        """
        return self._atom.identity

    def species(self):
        """
        Get root species

        :return: Root species
        :rtype: str
        """
        return self._species

    def folder(self):
        """
        Get root folder

        :return: Root folder
        :rtype: Folder
        """
        return self._folder

    # TODO: Add choice to remove root, but leave contents?
    def uproot(self, with_force=False, key=None):
        """
        Remove root. If root has contents, use ``with_force=True`` and
        ``key=<root key>`` to force this

        .. warning:: Forcing uproot will remove all contents recursively

        :param with_force: Flags forced uproot, which will remove all files
            and folders recursively
        :param key: Add key to verify forced uproot
        """
        if len(self._folder.list()) > 1:
            if with_force:
                if key == self.key():
                    self._folder.empty()
                else:
                    raise RootError(f'Root folder ({self}) is not empty. '
                                    f'Enter root key as input to '
                                    f'uproot with force: '
                                    f'key={self.key()}')
            else:
                raise RootError(f'Root folder ({self}) is not empty. '
                                f'Uproot with force to empty it: '
                                f'with_force=True')
        if self._file.exists():
            self._file.delete()
        self._folder.remove()

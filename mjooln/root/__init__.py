"""
TODO
Add proper list and walk functions, which all ignore .trunk
Add fast versions with strings and slow versions with the proper classes.

Alternatively, update filesystem with these methods, and then override to
ignore .trunk. For example, use the fast version to ignore trunk, and then
add the proper class.

"""
from mjooln.exception import RootError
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
        if not str(key) in cls.roots:
            raise NoRoot(f'No root called {key}')
        return Folder(cls.roots[str(key)]['folder'])
    # self.scan = scan or True
    # self.scan_folders = scan_folders or Path.mountpoints()

    # def roots(self):


# class Trunk(Doc):


class Root:
    __pixie = Config.PIXIE_IN_PIPELINE
    __species = 'root'

    _TRUNK = Doc
    _DEFAULT_TRUNK = Doc()

    @classmethod
    def plant(cls,
              folder,
              key,
              trunk: Doc = None):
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
        folder.touch()
        key = Key.glass(key)
        trunk_folder = folder.append('.trunk')
        if trunk_folder.exists():
            raise RootError(f'Cannot plant root in folder which is already'
                            f'root: {folder}')
        atom = Atom(key)
        if not trunk:
            trunk = cls._DEFAULT_TRUNK
        root = Doc(atom=atom.to_doc(),
                   species=cls.__species,
                   lock=None,
                   trunk=trunk.to_doc()).to_doc()
        file = trunk_folder.file('trunk.yaml')
        file.write(root)
        RootConfig.add(atom, folder)
        return Root(key)

    def __init__(self, key):
        self.folder = RootConfig.root_folder(key)
        self.trunk_folder = self.folder.append('.trunk')
        self.trunk_file = self.trunk_folder.file('trunk.yaml')
        self.trunk = self._TRUNK.from_doc(self.trunk_file.read())



if __name__ == '__main__':
    # f = Folder.home().append('test_root_again')
    # r = Root.plant(f, 'test_me')
    r = Root('test_me')
    print(r)




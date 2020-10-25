from mjooln import Doc, Atom, Folder, File, FileSystem

from mjooln.ant import KEY


class BadScent(Exception):
    pass


class Scent(Doc):

    SCENT = 'scent'

    def __init__(self,
                 atom: Atom):
        if atom.key() != KEY:
            raise BadScent(f'Cannot make scent if atom is not ant: '
                           f'{atom.stub()}')
        self.atom = atom
        self.name = f'.{atom.stub()}.{self.SCENT}'

    def leave(self, folder: Folder):
        File.join(folder, self.name).touch()

    def smell(self, folder: Folder):
        return File.join(folder, self.name).exists()

    def clean(self, folder: Folder):
        File.join(folder, self.name).untouch()

    @classmethod
    def smell_all(cls, folder: Folder):
        smells = FileSystem.list_files(folder, f'.*.{cls.SCENT}')
        return [Atom.from_stub(x.stub()) for x in smells]

    @classmethod
    def clean_all(cls, folder: Folder):
        smells = FileSystem.list_files(folder, f'.*.{cls.SCENT}')
        [x.untouch() for x in smells]


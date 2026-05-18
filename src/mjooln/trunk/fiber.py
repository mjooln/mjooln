
from mjooln.filesystem import File, Folder
from mjooln.primitives import Atom, Way, Strand


class Fiber:


    def __init__(self,
                  folder: Folder|str, 
                 atom: Atom|str,
                  extension: str) -> None:
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)

        self.atom: Atom = atom
        self.file: File = Folder(folder).file(str(atom) + "." + extension)


from mjooln.filesystem import File, Folder
from mjooln.primitives import Atom, Way, Atoms


class Fiber:

# TODO: Rewrite to inherit file? 

    def __init__(self,
                  folder: Folder|str, 
                 atom: Atom|str,
                  extension: str) -> None:
        if isinstance(atom, str):
            atom = Atom.from_seed(atom)

        self._atom: Atom = atom
        self._file: File = Folder(folder).file(str(atom) + "." + extension)

    @property
    def atom(self) -> Atom:
        return self._atom
    
    @property
    def file(self) -> File:
        return self._file
    
    @classmethod
    def find(cls, folder: Folder|str, way: Way|str, extension: str | None = None) -> list["Fiber"]:
        folder = Folder(folder)
        way = Way(way)
        
        files = folder.list_files(f"*{way}*.{extension}" if extension else f"*{way}*")
        atoms = Atoms(
            [Atom.from_seed(f.stem) for f in files]
        )
        if not atoms:
            return None
        return cls(folder, max(atoms), extension)

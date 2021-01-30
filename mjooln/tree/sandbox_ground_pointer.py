from mjooln import Path, Folder, File
from mjooln.tree.ground import Ground

tf = Folder.home().append('tmp_LKJXSDF')

for mp in Path.mountpoints():
    print(Folder(mp).list())
    print(Ground.is_in(Folder(mp)))
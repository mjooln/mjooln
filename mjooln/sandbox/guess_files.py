import mimetypes
import mjooln as mj
fo = mj.Folder.current().append('mjooln')
for fi in mj.FileSystem.files(fo):
    mime = mimetypes.guess_type(fi)
    print(f'{mime} -- {fi}')
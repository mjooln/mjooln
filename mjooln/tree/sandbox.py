import mjooln as mj

from pmucore.location import Location

loc = Location.grow()


class KeyTasks(mj.Doc):

    @classmethod
    def new(cls, key, folder):
        key_tasks = cls()
        key_tasks.key = mj.Key.glass(key)
        key_tasks.folder = mj.Folder.glass(folder)
        key_tasks._init()
        return key_tasks

    @classmethod
    def from_doc(cls, doc: dict):
        key_tasks = cls()
        key_tasks.add(doc)
        key_tasks.key = mj.Key.glass(key_tasks.key)
        key_tasks.folder = mj.Folder.glass(key_tasks.folder)
        key_tasks.zulu = mj.Zulu.from_iso(key_tasks.zulu)
        key_tasks.t0 = mj.Zulu.from_iso(key_tasks.t0)
        key_tasks.tf = mj.Zulu.from_iso(key_tasks.tf)
        return key_tasks

    def __init__(self):
        self.key = None
        self.folder = None
        self.zulu = None
        self.t0 = None
        self.tf = None

    def _init(self):
        self.zulu = mj.Zulu()
        self.t0 = self._t0()
        self.tf = self._tf()

    def to_doc(self,
               ignore_private: bool = True):
        return {
            'key': str(self.key),
            'folder': str(self.folder),
            'zulu': self.zulu.iso(),
            't0': self.t0.iso(),
            'tf': self.tf.iso(),
        }

    def _t0(self):
        fo = self.folder
        years = [int(x.name()) for x in fo.list()]
        years = [x for x in years if x > 2000]
        year = str(min(years))
        month = fo.append(year).list()[0].name()
        day = fo.append(year).append(month).list()[0].name()
        return mj.Zulu(int(year), int(month), int(day))

    def _tf(self):
        fo = self.folder
        years = [int(x.name()) for x in fo.list()]
        years = [x for x in years if x <= mj.Zulu().year]
        year = str(max(years))
        month = fo.append(year).list()[-1].name()
        day = fo.append(year).append(month).list()[-1].name()
        return mj.Zulu(int(year), int(month), int(day))

    def _zulu_folder(self, zulu):
        return self.folder.append([zulu.str.year,
                                   zulu.str.month,
                                   zulu.str.day])

    def tasks(self, zulu, pattern='*'):
        folder = self._zulu_folder(zulu)
        if folder.exists():
            return mj.FileSystem.list_files(folder,
                                            pattern=pattern)
        else:
            return []

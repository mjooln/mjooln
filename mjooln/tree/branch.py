from mjooln import Atom, Doc


class Branch(Doc):
    KEYS = 'keys'
    DATES = 'dates'
    TIMES = 'times'

    KEY_DATE_TIME = [KEYS, DATES, TIMES]
    DATE_TIME_KEY = [DATES, TIMES, KEYS]
    _ORDER = KEY_DATE_TIME

    def __init__(self,
                 keys=None,
                 dates=3,
                 times=0,
                 order=None):
        self.__keys = keys
        self.__dates = dates
        self.__times = times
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
        return f'Branch(keys={self.__keys}, ' \
               f'dates={self.__dates}, ' \
               f'times={self.__times}, ' \
               f'order={self.__order}'

    def __hash__(self):
        return hash((self.__keys, self.__dates, self.__times, self.__order))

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
            'keys': self.__keys,
            'dates': self.__dates,
            'times': self.__times,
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
            self.KEYS: atom.key_elements(self.__keys),
            self.DATES: atom.date_elements(self.__dates),
            self.TIMES: atom.time_elements(self.__times),
        }

    def grow(self,
             atom: Atom):
        dic = self._grow(atom)
        branch = []
        for element in self.__order:
            branch += dic[element]
        return branch

    # def levels_to_date(self):


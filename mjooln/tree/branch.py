from mjooln import Atom, Doc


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
             atom: Atom):
        dic = self._grow(atom)
        branch = []
        for element in self.__order:
            branch += dic[element]
        return branch

    # def levels_to_date(self):


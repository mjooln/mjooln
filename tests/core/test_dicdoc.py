import pytest
from mjooln import Dic, Doc, JSON, Zulu, Atom, DicError


class Dic1(Dic):

    def __init__(self,
                 a=3,
                 b=5.5,
                 c='text'):
        self.a = a
        self.b = b
        self.c = c


class Dic2(Dic):

    def __init__(self,
                 a=3,
                 b=5.5,
                 c='text',
                 d=Dic1()):
        self.a = a
        self.b = b
        self.c = c
        self.d = d


def test_dic1():
    dic1 = Dic1()
    assert str(dic1) == 'Dic1(a=3, b=5.5, c=\'text\')'
    assert dic1.__repr__() == 'Dic1(a=3, b=5.5, c=\'text\')'
    dic = dic1.to_dict()
    dic1b = dic1.from_dict(dic)
    assert dic1b.to_dict() == dic1.to_dict()


def test_dic2():
    dic2 = Dic2()
    r = 'Dic2(a=3, b=5.5, c=\'text\', d=Dic1(a=3, b=5.5, c=\'text\'))'
    assert dic2.__repr__() == r
    assert str(dic2) == r


def test_dic_add():
    d = Dic()
    d.a = 3
    d.b = 4
    assert d.to_dict() == {'a': 3, 'b': 4}
    d = d.to_dict()
    dd = Dic()
    dd.add(d)
    assert dd.to_dict() == d
    assert dd.a == 3
    assert dd.b == 4


def test_ignore_startswith():
    d = Dic()
    d._a = 'no'
    d.b = 4
    d.c = 6
    assert d.to_dict() == {'b': 4, 'c': 6}
    assert d._a == 'no'


def test_exists_only():
    d = Dic()
    d.a = 2
    d.b = 3
    d.c = 4
    d.add_only_existing({'b': 5, 'bb': 6})
    assert d.to_dict() == {'a': 2, 'b': 5, 'c': 4}


def test_force_match():
    d = Dic()
    d.a = 2
    d.b = 3
    d.c = 4
    d.force_equal({'a': 5, 'b': 6})
    assert d.to_dict() == {'a': 5, 'b': 6}


def test_dic_zulu():
    z = Zulu()
    d = Dic()
    d.z = z
    dd = d.to_dict()
    assert dd['z'] == z


def test_doc():
    class DocTest(Doc):
        def __init__(self, name='hey', number=5.5, atom=None):
            super().__init__()
            self.name = name
            self.number = number
            self.atom = atom

    class DocInside(Doc):
        def __init__(self, name='inner', test_doc=None):
            super().__init__()
            self.name = name
            self.test_doc = test_doc

    d = DocTest(atom=Atom('test'))
    di = DocInside(name='inside', test_doc=d)

    d.a = 5
    d.b = 'five'
    atom = Atom(key='dummy')
    d.s = atom
    d.z = Zulu()
    dd = d.to_doc()
    ddd = Doc()
    ddd._add_doc(dd)
    assert d.a == ddd.a
    assert d.b == ddd.b
    assert d.z == ddd.z
    assert str(d.s) == str(atom)

def test_yaml():
    d = Doc()
    d.a = 5
    d.b = 'five'
    atom = Atom(key='dummy')
    d.s = atom
    d.z = Zulu()
    dd = d.yaml()
    ddd = Doc()
    ddd.add_yaml(dd)
    assert d.a == ddd.a
    assert d.b == ddd.b
    assert d.z == ddd.z
    assert str(d.s) == str(atom)


def test_json_list():
    some_list = [
        {'one': 1}, {'one': 2}, {'two': 2}
    ]
    json = JSON.dumps(some_list)
    dic = JSON.loads(json)
    assert dic == some_list


def test_flatten():
    d = {
        'one': {
            'two': 2,
            'three': 3,
        },
        'four': 4,
        'five': 5,
    }
    dic = Dic()
    dic.add(d)
    fdic = dic.flatten()
    tfdic = {'one__two': 2, 'one__three': 3, 'four': 4, 'five': 5}
    assert fdic == tfdic
    fdic = dic.flatten(sep='/')
    tfdic = {'one/two': 2, 'one/three': 3, 'four': 4, 'five': 5}
    assert fdic == tfdic

    sep = '/'
    d['bad' + sep + 'key'] = 6
    dic.add(d)
    with pytest.raises(DicError):
        dic.flatten(sep=sep)



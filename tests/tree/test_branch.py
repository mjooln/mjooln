from mjooln import Zulu
from mjooln.tree.branch import Atom, Branch


def test_values():
    atom = Atom('test_me__now', zulu=Zulu(2020, 10, 1, 3, 4, 5, 777777))

    dic = {
        'keys': 2,
        'dates': 3,
        'times': 0,
        'order': ['keys', 'dates', 'times'],
    }
    b = Branch.from_dict(dic)
    assert b.to_dict() == dic
    assert b.grow(atom) == ['test_me', 'now', '2020', '10', '01']

    dic = {
        'keys': 2,
        'dates': 3,
        'times': 2,
        'order': ['keys', 'dates', 'times'],
    }
    b = Branch.from_dict(dic)
    assert b.to_dict() == dic
    assert b.grow(atom) == ['test_me', 'now', '2020', '10', '01', '03', '04']

    dic = {
        'keys': 2,
        'dates': -3,
        'times': -2,
        'order': ['keys', 'dates', 'times'],
    }
    b = Branch.from_dict(dic)
    assert b.to_dict() == dic
    assert b.grow(atom) == ['test_me', 'now', '20201001', '0304']

def test_order():
    atom = Atom('test_me__now', zulu=Zulu(2020, 10, 1))

    dic = {
        'keys': None,
        'dates': 3,
        'times': 0,
        'order': ['keys', 'dates', 'times'],
    }
    b = Branch.from_dict(dic)
    assert b.to_dict() == dic
    assert b.grow(atom) == ['test_me__now', '2020', '10', '01']

    dic = {
        'keys': None,
        'dates': 3,
        'times': 0,
        'order': ['dates', 'times', 'keys'],
    }
    b = Branch.from_dict(dic)
    assert b.to_dict() == dic
    assert b.grow(atom) == ['2020', '10', '01', 'test_me__now']

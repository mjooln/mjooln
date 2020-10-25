import pytest

from mjooln import Atom
from mjooln.ant import KEY
from mjooln.ant.scent import Scent, BadScent


def test_init(tmp_folder):
    atom = Atom('not_ant')
    with pytest.raises(BadScent):
        Scent(atom)
    atom = Atom(KEY)
    scent = Scent(atom)
    assert scent.atom.__key == atom.__key


def test_leave(tmp_folder):
    atom = Atom('ant')
    scent = Scent(atom)
    assert not scent.smell(tmp_folder)
    scent.leave(tmp_folder)
    assert scent.smell(tmp_folder)


def test_clean(tmp_folder):
    atom = Atom('ant')
    scent = Scent(atom)
    assert not scent.smell(tmp_folder)
    scent.leave(tmp_folder)
    assert scent.smell(tmp_folder)
    scent.clean(tmp_folder)
    assert not scent.smell(tmp_folder)


def test_smell_all(tmp_folder):
    atoms = [Atom(KEY) for _ in range(5)]
    atoms.sort()
    scents = [Scent(x) for x in atoms]
    assert not Scent.smell_all(tmp_folder)
    for scent in scents:
        scent.leave(tmp_folder)
    smelled_atoms = Scent.smell_all(tmp_folder)
    smelled_atoms.sort()
    assert smelled_atoms == atoms
    Scent.clean_all(tmp_folder)
    assert not Scent.smell_all(tmp_folder)


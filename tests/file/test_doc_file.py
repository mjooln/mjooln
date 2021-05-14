import pytest
from mjooln.exception import *
from mjooln.atom import Zulu
from mjooln.file.doc import Document


def test_save_and_load(tmp_folder):
    file = tmp_folder.file('my_docfile.json')
    with pytest.raises(FileError):
        Document.load(file)
    dofi = Document(file, one=1, two=2, three='four')
    dofi.save()
    dofi2 = Document.load(file)
    assert dofi == dofi2


def test_timestamps(tmp_folder):
    file = tmp_folder.file('my_docfile.json')
    dofi = Document(file, one=1, two=2, three='four')
    dofi.save()
    assert dofi.created() == dofi.modified()
    assert dofi.created() < Zulu.now()
    dofi.one = 44
    dofi.save()
    assert dofi.modified() < dofi.created()


def test_modify(tmp_folder):
    file = tmp_folder.file('my_docfile.json')
    dofi = Document(file, one=1, two=2, three='four')
    dofi.save()
    dofi2 = Document.load(file)
    dofi2.one = 4
    dofi2.save()
    dofi3 = Document.load(file)
    assert dofi3 != dofi
    assert dofi3.two == dofi.two
    assert dofi3.three == dofi.three

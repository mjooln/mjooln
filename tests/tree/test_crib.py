from mjooln import Crib, Atom, File, Crypt, Key


salt = 'mquntl0zz'


def test_new():
    for i in range(10):
        key = f'{salt}__test__i{i}'
        file = Crib.new(key, extension='txt')
        file.write(str(i))
        get_file = Crib.get(key)
        assert get_file == file
        assert get_file.read() == str(i)
    Crib.FOLDER.append(salt).empty(name=salt)
    Crib.FOLDER.append(salt).remove()


def test_multiple():
    for i in range(10):
        key = f'{salt}__test'
        file = Crib.new(key, extension='txt')
        file.write(str(i))
        get_file = Crib.get(key)
        assert get_file == file
        assert get_file.read() == str(i)
    Crib.FOLDER.append(salt).empty(name=salt)
    Crib.FOLDER.append(salt).remove()

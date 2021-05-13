VERSION = '0.5.0.20'


def to_int():
    return [int(x) for x in VERSION.split('.')]


def increment_int(version):
    version[-1] += version[-1]
    return version


def from_int(version):
    vstr = [str(x) for x in version]
    return '.'.join(vstr)


def increment_line(first_line):
    ints = to_int()
    ints = increment_int(ints)
    new_version = from_int(ints)
    return first_line.replace(VERSION, new_version)


def increment():
    from mjooln import File
    file = File(__file__).new('setup.py')
    full_file = file.read()
    lines = full_file.splitlines()
    lines[0] = increment_line(lines[0])
    full_file = '\n'.join(lines)
    file.write(full_file)


if __name__ == '__main__':
    increment()
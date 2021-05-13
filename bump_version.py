def to_ints(version):
    return [int(x) for x in version.split('.')]


def increment_int(version):
    version[-1] = version[-1] + 1
    return version


def from_ints(ints):
    return '.'.join([str(x) for x in ints])

def from_line(line):
    s, v = line.split(' = ')
    assert s == 'VERSION', f'No version found in line: {line}'
    return to_ints(v.strip().replace('\'', ''))

def to_line(version):
    return f'VERSION = \'{from_ints(version)}\''

def increment_line(line):
    ints = from_line(line)
    increment_int(ints)
    return to_line(ints)


def increment():
    from mjooln import File
    file = File(__file__).new('setup.py')
    full_file = file.read()
    lines = full_file.splitlines()
    lines[2] = increment_line(lines[2])
    full_file = '\n'.join(lines)
    file.write(full_file)


if __name__ == '__main__':
    increment()

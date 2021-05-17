def to_ints(version):
    return [int(x) for x in version.split('.')]


def increment_int(version):
    version[-1] = version[-1] + 1
    return version


def from_ints(ints):
    return '.'.join([str(x) for x in ints])


def from_line(line):
    s, v = line.split(' = ')
    if s != '__version__':
        raise Exception(f'No version found in line: {line}')
    return to_ints(v.strip().replace('\'', '').replace('\"', ''))


def to_line(version):
    return f'__version__ = \'{from_ints(version)}\''


def increment_line(line):
    ints = from_line(line)
    increment_int(ints)
    return to_line(ints)


def main():
    from mjooln import File
    file = File(__file__).folder().append('mjooln').file('__init__.py')
    full_file = file.read()
    lines = full_file.splitlines()
    lines[0] = increment_line(lines[0])
    full_file = '\n'.join(lines)
    file.write(full_file)


if __name__ == '__main__':
    main()

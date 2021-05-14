import os

HOME = os.getenv('MJOOLN__HOME',
                 os.path.join(
                     os.path.expanduser('~'),
                     '.mjooln')
                 ).replace('\\', '/')

DEFAULT = {
    'PIXIE_IN_PIPELINE': 'true',
    'MINIMUM_WORD_LENGTH': 2,
    'WORD_SEPARATOR': '__',
    'CLASS_SEPARATOR': '___',
    'COMPRESSED_EXTENSION': 'gz',
    'ENCRYPTED_EXTENSION': 'aes',
    'TRUNK__PATH': os.path.join(HOME, 'trunk.yaml').replace('\\', '/'),
    'TRUNK__EXTENSION': 'yaml',
    'TRUNK__AUTO_SCAN': 'true',
    'TRUNK__AUTO_SCAN_FOLDERS': '',
}


def get_env(name):
    public_name = 'MJOOLN__' + name
    return os.getenv(public_name, DEFAULT[name])


PIXIE_IN_PIPELINE = get_env('PIXIE_IN_PIPELINE') == 'true'
MINIMUM_WORD_LENGTH = get_env('MINIMUM_WORD_LENGTH')
WORD_SEPARATOR = get_env('WORD_SEPARATOR')
CLASS_SEPARATOR = get_env('CLASS_SEPARATOR')
COMPRESSED_EXTENSION = get_env('COMPRESSED_EXTENSION')
ENCRYPTED_EXTENSION = get_env('ENCRYPTED_EXTENSION')

TRUNK__PATH = get_env('TRUNK__PATH')
TRUNK__EXTENSION = get_env('TRUNK__EXTENSION')
TRUNK__AUTO_SCAN = get_env('TRUNK__AUTO_SCAN')
TRUNK__AUTO_SCAN_FOLDERS = get_env('TRUNK__AUTO_SCAN_FOLDERS')

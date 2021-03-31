import os
import yaml
import logging

from mjooln.exception import MjoolnException


class Config:
    logger = logging.getLogger(__name__)

    # Get paths for module configuration files
    if 'MJOOLN_HOME' in os.environ:
        _mjooln_home = os.environ.get('MJOOLN_HOME')
    else:
        _mjooln_home = os.path.join(os.path.expanduser('~'), '.mjooln')
        logger.info(f'\'MJOOLN_HOME\' not found in environment variables, '
                    f'using default: {_mjooln_home}')
    # Create .mjooln folder if it doesn't exist
    os.makedirs(_mjooln_home, exist_ok=True)
    _path = os.path.join(_mjooln_home,
                         'config.yaml').replace('\\', '/')
    _trunk_path = os.path.join(_mjooln_home,
                               'trunk.yaml').replace('\\', '/')
    ############################################################################
    # Defaults (must be uppercase only, see to_dict for why)
    # New elements must be added in from_dict method
    _default = {
        'PIXIE_IN_PIPELINE': True,
        'MINIMUM_ELEMENT_LENGTH': 1,
        'ELEMENT_SEPARATOR': '__',
        'CLASS_SEPARATOR': '___',
        'COMPRESSED_EXTENSION': 'gz',
        'ENCRYPTED_EXTENSION': 'aes',
        'TRUNK_PATH': _trunk_path,
        'TRUNK_EXTENSION': 'yaml',
        'TRUNK_AUTO_SCAN': True,
        'TRUNK_AUTO_SCAN_FOLDERS': None,  # None will use all mountpoints
    }

    ############################################################################
    # Class variables
    PIXIE_IN_PIPELINE = _default['PIXIE_IN_PIPELINE']
    MINIMUM_ELEMENT_LENGTH = _default['MINIMUM_ELEMENT_LENGTH']
    ELEMENT_SEPARATOR = _default['ELEMENT_SEPARATOR']
    CLASS_SEPARATOR = _default['CLASS_SEPARATOR']
    COMPRESSED_EXTENSION = _default['COMPRESSED_EXTENSION']
    ENCRYPTED_EXTENSION = _default['ENCRYPTED_EXTENSION']
    TRUNK_PATH = _default['TRUNK_PATH']
    TRUNK_EXTENSION = _default['TRUNK_EXTENSION']
    TRUNK_AUTO_SCAN = _default['TRUNK_AUTO_SCAN']
    TRUNK_AUTO_SCAN_FOLDERS = _default['TRUNK_AUTO_SCAN_FOLDERS']

    ############################################################################
    # Load settings from file if exists
    if os.path.exists(_path):
        with open(_path) as file:
            logger.info(f'Load config from file: {_path}')
            di = yaml.safe_load(file)
            try:
                PIXIE_IN_PIPELINE = di['PIXIE_IN_PIPELINE']
                MINIMUM_ELEMENT_LENGTH = di['MINIMUM_ELEMENT_LENGTH']
                ELEMENT_SEPARATOR = di['ELEMENT_SEPARATOR']
                CLASS_SEPARATOR = di['CLASS_SEPARATOR']
                COMPRESSED_EXTENSION = di['COMPRESSED_EXTENSION']
                ENCRYPTED_EXTENSION = di['ENCRYPTED_EXTENSION']
                TRUNK_PATH = di['TRUNK_PATH']
                TRUNK_EXTENSION = di['TRUNK_EXTENSION']
                TRUNK_AUTO_SCAN = di['TRUNK_AUTO_SCAN']
                TRUNK_AUTO_SCAN_FOLDERS = di['TRUNK_AUTO_SCAN_FOLDERS']
            except KeyError as ke:
                logger.error(f'Missing key in config file: {ke}; '
                             f'Path: {_path}; '
                             f'Use Config.create() to create default ')
    else:
        logger.warning(f'No config file at: {_path}; '
                       f'Using default. Call Config.create() '
                       f'to create a default config file')

    @classmethod
    def to_dict(cls):
        return {key: value for key, value in cls.__dict__.items()
                if key == key.upper()}

    @classmethod
    def create(cls, force=False, touch=False):
        exists = os.path.exists(cls._path)
        if force or not exists:
            if exists:
                os.remove(cls._path)
            with open(cls._path, 'w') as file:
                yaml.dump(cls._default, file)
            cls.logger.debug(f'Created default config file:'
                             f' {cls._path}')
            cls.logger.warning(f'Module must '
                               f'be reloaded to implement new configuration')
        else:
            if not touch:
                raise MjoolnException(
                    f'Settings file already exists. '
                    f'Use force=True, '
                    f'or edit file directly: {cls._path}')

    @classmethod
    def touch(cls):
        cls.create(force=False, touch=True)


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    Config.create(force=True, touch=False)
    print(Config.to_dict())

#     @classmethod
#     def clear_cache(cls):
#         # Reset get method lru_cache
#         cls.get.cache_clear()
#         # Reset get_key method lru_cache
#         cls.get_key.cache_clear()
#

#     @classmethod
#     @lru_cache()
#     def get(cls):
#         if not os.path.exists(cls.PATH):
#             cls.create_default()
#         with open(cls.PATH) as file:
#             return yaml.safe_load(file)
#
#     @classmethod
#     def verify_dict_keys(cls, dic1, dic2):
#         for key in dic1.keys():
#             if not key in dic2:
#                 raise MjoolnException(f'Dictionary key mismatch. '
#                                       f'Key \'{key}\' not found in both '
#                                       f'dictionaries (note that dicts may '
#                                       f'be a subset of original dict). '
#                                       f'dic1={dic1}; '
#                                       f'dic2={dic2}')
#             if isinstance(dic1[key], dict):
#                 if not isinstance(dic2[key], dict):
#                     raise MjoolnException(
#                         f'Dictionary key mismatch. '
#                         f'Key \'{key}\' is dict in dic1 but not in dic2 '
#                         f'(note that dicts may be a subset of original dict).'
#                         f'dic1={dic1}; '
#                         f'dic2={dic2}')
#                 cls.verify_dict_keys(dic1[key], dic2[key])
#
#     @classmethod
#     def set(cls, settings, force=False):
#         exists = os.path.exists(cls.PATH)
#         if exists and not force:
#             raise MjoolnException(
#                 f'Settings file exists. Use force=True, '
#                 f'or edit file directly: {cls.PATH}'
#             )
#         cls.verify_dict_keys(settings, cls.default())
#         with open(cls.PATH, 'w') as file:
#             yaml.dump(settings, file)
#         cls.clear_cache()
#
#     @classmethod
#     @lru_cache()
#     # TODO: Make sure it remembers individual keys
#     def get_key(cls, class_, key):
#         dic = cls.get()
#         if not class_ in dic.keys():
#             raise MjoolnException(
#                 f'Class key \'{class_}\' not in settings. '
#                 f'Available class keys: {dic.keys()}'
#             )
#         dic = dic[class_]
#         if key not in dic.keys():
#             raise MjoolnException(
#                 f'Key \'{key}\' not in settings for class {class_}. '
#                 f'Available keys: {dic.keys()}'
#             )
#         return dic[key]
#
#
# class Structure:
#
#     MINIMUM_ELEMENT_LENGTH = Settings.get_key('NAME', 'MINIMUM_ELEMENT_LENGTH')
#
#     #: Element separator in Key
#     ELEMENT_SEPARATOR = Settings.get_key('NAME', 'ELEMENT_SEPARATOR')
#
#     #: Class separator in Atom
#     CLASS_SEPARATOR = Settings.get_key('NAME', 'CLASS_SEPARATOR')
#
#
# if __name__ == '__main__':
#     Settings.create_default(force=True)

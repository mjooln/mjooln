import os
import yaml
import logging

from mjooln.exception import MjoolnException

logger = logging.getLogger(__name__)


def _path():
    # Get paths for module configuration files
    if 'MJOOLN_HOME' in os.environ:
        mjooln_home = os.environ.get('MJOOLN_HOME')
    else:
        home = os.path.expanduser('~')
        mjooln_home = os.path.join(home, '.mjooln')
        logger.info(f'\'MJOOLN_HOME\' not found in environment variables, '
                    f'using default: {mjooln_home}')
    # Create .mjooln folder if it doesn't exist
    os.makedirs(mjooln_home, exist_ok=True)
    file = os.path.join(mjooln_home,
                        'settings.yaml').replace('\\', '/')
    ground_file = os.path.join(mjooln_home,
                               'ground.yaml').replace('\\', '/')
    return file, ground_file


class Settings:
    _settings_path, _ground_path = _path()

    ############################################################################
    # Defaults (must be uppercase only, see to_dict for why)
    PIXIE_IN_PIPELINE = True
    MINIMUM_ELEMENT_LENGTH = 2
    ELEMENT_SEPARATOR = '__'
    CLASS_SEPARATOR = '___'

    GROUND_PATH = _ground_path

    ############################################################################
    # Load settings from file if exists
    if os.path.exists(_settings_path):
        with open(_settings_path) as file:
            di = yaml.safe_load(file)
            try:
                PIXIE_IN_PIPELINE = di['PIXIE_IN_PIPELINE']
                MINIMUM_ELEMENT_LENGTH = di['MINIMUM_ELEMENT_LENGTH']
                ELEMENT_SEPARATOR = di['ELEMENT_SEPARATOR']
                CLASS_SEPARATOR = di['CLASS_SEPARATOR']
                GROUND_PATH = di['GROUND_PATH']
            except KeyError as ke:
                logger.error(f'Missing key in settings file: {ke}; '
                             f'Path: {_settings_path}; '
                             f'Use Settings.create() to create default ')
    else:
        logger.warning(f'No settings file at: {_settings_path}; '
                       f'Using default. Call Settings.create() '
                       f'to create a default settings file')


    @classmethod
    def to_dict(cls):
        return {key: value for key, value in cls.__dict__.items()
                if key == key.upper()}

    @classmethod
    def create(cls, force=False, touch=False):
        exists = os.path.exists(cls._settings_path)
        if force or not exists:
            with open(cls._settings_path, 'w') as file:
                yaml.dump(cls().to_dict(), file)
            logger.debug(f'Created default settings file:'
                         f' {cls._settings_path}')
            logger.warning(f'Module must '
                           f'be reloaded to implement new settings')
        else:
            if not touch:
                raise MjoolnException(
                    f'Settings file already exists. '
                    f'Use force=True, '
                    f'or edit file directly: {cls._settings_path}')

    @classmethod
    def touch(cls):
        cls.create(force=False, touch=True)


if __name__ == '__main__':
    # Settings.create(force=True)
    print(Settings.to_dict())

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

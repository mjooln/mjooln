import os
import yaml
from functools import lru_cache

from mjooln.exception import MjoolnException


def _path():
    home = os.path.expanduser('~')
    mjooln = os.path.join(home, '.mjooln')
    # Create .mjooln folder if it doesn't exist
    os.makedirs(mjooln, exist_ok=True)
    file = os.path.join(mjooln, 'settings.yaml').replace('\\', '/')
    ground_file = os.path.join(mjooln, 'ground.yaml').replace('\\', '/')
    return file, ground_file


class Settings:
    PATH, GROUND_PATH = _path()

    @classmethod
    def default(cls):
        return {
            'PIXIE': True,
            'NAME': {
                'MINIMUM_ELEMENT_LENGTH': 2,
                'ELEMENT_SEPARATOR': '__',
                'CLASS_SEPARATOR': '___',
            },
            'CRIB': {
                'LOG': True,
                'LOG_DAYS': None,
                'LOG_COUNT': 10,
            },
        }


    @classmethod
    def clear_cache(cls):
        # Reset get method lru_cache
        cls.get.cache_clear()
        # Reset get_key method lru_cache
        cls.get_key.cache_clear()

    @classmethod
    def create_default(cls, force=False):
        exists = os.path.exists(cls.PATH)
        if force or not exists:
            with open(cls.PATH, 'w') as file:
                yaml.dump(cls.default(), file)
            cls.clear_cache()
        else:
            raise MjoolnException(
                f'Settings file already exists. '
                f'Use force=True, or edit file directly: {cls.PATH}')

    @classmethod
    @lru_cache()
    def get(cls):
        if not os.path.exists(cls.PATH):
            cls.create_default()
        with open(cls.PATH) as file:
            return yaml.safe_load(file)

    @classmethod
    def verify_dict_keys(cls, dic1, dic2):
        for key in dic1.keys():
            if not key in dic2:
                raise MjoolnException(f'Dictionary key mismatch. '
                                      f'Key \'{key}\' not found in both '
                                      f'dictionaries (note that dicts may '
                                      f'be a subset of original dict). '
                                      f'dic1={dic1}; '
                                      f'dic2={dic2}')
            if isinstance(dic1[key], dict):
                if not isinstance(dic2[key], dict):
                    raise MjoolnException(
                        f'Dictionary key mismatch. '
                        f'Key \'{key}\' is dict in dic1 but not in dic2 '
                        f'(note that dicts may be a subset of original dict).'
                        f'dic1={dic1}; '
                        f'dic2={dic2}')
                cls.verify_dict_keys(dic1[key], dic2[key])

    @classmethod
    def set(cls, settings, force=False):
        exists = os.path.exists(cls.PATH)
        if exists and not force:
            raise MjoolnException(
                f'Settings file exists. Use force=True, '
                f'or edit file directly: {cls.PATH}'
            )
        cls.verify_dict_keys(settings, cls.default())
        with open(cls.PATH, 'w') as file:
            yaml.dump(settings, file)
        cls.clear_cache()

    @classmethod
    @lru_cache()
    # TODO: Make sure it remembers individual keys
    def get_key(cls, class_, key):
        dic = cls.get()
        if not class_ in dic.keys():
            raise MjoolnException(
                f'Class key \'{class_}\' not in settings. '
                f'Available class keys: {dic.keys()}'
            )
        dic = dic[class_]
        if key not in dic.keys():
            raise MjoolnException(
                f'Key \'{key}\' not in settings for class {class_}. '
                f'Available keys: {dic.keys()}'
            )
        return dic[key]


class Structure:

    MINIMUM_ELEMENT_LENGTH = Settings.get_key('NAME', 'MINIMUM_ELEMENT_LENGTH')

    #: Element separator in Key
    ELEMENT_SEPARATOR = Settings.get_key('NAME', 'ELEMENT_SEPARATOR')

    #: Class separator in Atom
    CLASS_SEPARATOR = Settings.get_key('NAME', 'CLASS_SEPARATOR')


if __name__ == '__main__':
    Settings.create_default(force=True)

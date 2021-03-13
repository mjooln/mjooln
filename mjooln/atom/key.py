import logging
import string

from mjooln.exception import PixieInPipeline, InvalidKey
from mjooln.core.config import Config
from mjooln.core.name import Name
from mjooln.core.seed import Seed
from mjooln.core.glass import Glass
from mjooln.atom.element import Element, InvalidElement

logger = logging.getLogger(__name__)


class Key(str, Seed, Glass):
    """
    Defines key string with limitations:

    - Minimum length is 2
    - Allowed characters are:

        - Lower case ascii (a-z)
        - Digits (0-9)
        - Underscore (``_``)
        - Double underscore (``__``)
    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - The double underscore act as separator for :class:`.Element`s
      in the key
    - Triple underscore is reserved for separating keys from other keys or
      seeds, such as in class :class:`.Atom`

    Sample keys::

        'simple'
        'with_longer_name'
        'digit1'
        'longer_digit2'
        'element_one__element_two__element_three'
        'element1__element2__element3'
        'element_1__element_2__element_3'

    """

    __pixie = Config.PIXIE_IN_PIPELINE

    #: Allowed characters
    ALLOWED_CHARACTERS = string.ascii_lowercase + string.digits + '_'

    #: Allowed first characters
    ALLOWED_STARTSWITH = string.ascii_lowercase

    #: Allowed last characters
    ALLOWED_ENDSWITH = string.ascii_lowercase + string.digits

    #: Regular expression for verifying and finding keys
    REGEX = rf'(?!.*{Config.CLASS_SEPARATOR}.*)[a-z][a-z_0-9]*[a-z0-9]'

    def __new__(cls,
                key: str):
        if cls.__pixie:
            try:
                cls.verify_key(key)
            except InvalidElement as ie:
                raise PixieInPipeline('Invalid element in key') from ie
            except InvalidKey as ik:
                raise PixieInPipeline('Invalid key') from ik
        if not cls.is_seed(key):
            raise InvalidKey(f'Invalid key: {key}')
        self = super().__new__(cls, key)
        return self

    def __repr__(self):
        return f'Key(\'{self}\')'

    @classmethod
    def verify_key(cls, key: str):
        """
        Verify that string is a valid key

        :param key: String to check
        :return: True if string is valid key, False if not
        """
        if not len(key) >= Config.MINIMUM_ELEMENT_LENGTH:
            raise InvalidKey(f'Key too short. Key \'{key}\' has length '
                             f'{len(key)}, while minimum length is '
                             f'{Config.MINIMUM_ELEMENT_LENGTH}')
        if Config.CLASS_SEPARATOR in key:
            raise InvalidKey(f'Key contains element reserved as class '
                             f'separator. '
                             f'Key \'{key}\' cannot contain '
                             f'\'{Config.CLASS_SEPARATOR}\'')
        if not key[0] in cls.ALLOWED_STARTSWITH:
            raise InvalidKey(f'Invalid startswith. Key \'{key}\' '
                             f'cannot start with \'{key[0]}\'. '
                             f'Allowed startswith characters are: '
                             f'{cls.ALLOWED_STARTSWITH}')

        elements = key.split(Config.ELEMENT_SEPARATOR)
        for element in elements:
            Element.verify_element(element)

    def elements(self):
        """
        Return list of elements in key (separated by double underscore)

        Example::

            key = Key('some_key__with_two__no_three_elements')
            key.elements()
                ['some_key', 'with_two', 'three_elements']
            key.elements()[0]
                Element('some_key)

        :returns: [Element]
        """
        return [Element(x) for x in self.split(Config.ELEMENT_SEPARATOR)]

    def with_separator(self,
                       separator: str):
        """ Replace separator

        Example::

            key = Key('some__key_that_could_be__path')
            key.with_separator('/')
                'some/key_that_could_be/path'

        :param separator: Separator of choice
        :type separator: str
        :return: str
        """
        return separator.join(self.elements())

    @classmethod
    def elf(cls, key):
        """ Allows key class to pass through instead of throwing exception

        :param key: Input key string or key class
        :type key: str or Key
        :return: Key
        """
        if isinstance(key, Key):
            return key
        else:
            _original_class = None
            if not isinstance(key, str):
                _original_class = type(key).__name__
                key = str(key)

            _original = key
            if Key.is_seed(key):
                return cls(key)
            key = key.strip()
            if Key.is_seed(key):
                return cls(key)
            key = key.replace(' ', '_')
            if Key.is_seed(key):
                return cls(key)
            key = key.lower()
            if Key.is_seed(key):
                return cls(key)
            if _original_class:
                raise InvalidKey(f'Creating '
                                 f'a key from \'{_original_class}\' is, as '
                                 f'you should have known, not meant to be. '
                                 f'Resulting string was: {_original}')
            raise InvalidKey(f'I tried but no way I can make a key out of '
                             f'this excuse of a string: {_original}')


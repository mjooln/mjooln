import logging
import string

from mjooln.exception import PixieInPipeline, AngryElf, InvalidElement
from mjooln.core.config import Config
from mjooln.core.seed import Seed
from mjooln.core.glass import Glass


class Element(str, Seed, Glass):
    """
    Defines element string with limitations

    - Minimum length is 2
    - Allowed characters are

        - Lower case ascii ``a-z``
        - Digits ``0-9``
        - Underscore ``_``
    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - Can not contain double underscore since it acts as separator for elements
      in :class:`.Key`

    Sample elements::

        'simple'
        'with_longer_name'
        'digit1'
        'longer_digit2'

    """
    __pixie = Config.PIXIE_IN_PIPELINE
    logger = logging.getLogger(__name__)

    REGEX = r'(?!.*__.*)[a-z0-9][a-z_0-9]*[a-z0-9]'

    #: Allowed characters
    ALLOWED_CHARACTERS = string.ascii_lowercase + string.digits + '_'

    #: Allowed first characters
    ALLOWED_STARTSWITH = string.ascii_lowercase + string.digits

    #: Allowed last characters
    ALLOWED_ENDSWITH = string.ascii_lowercase + string.digits

    NONE = 'n_o_n_e'

    @classmethod
    def is_seed(cls, str_: str):
        if len(str_) == 1:
            if Config.MINIMUM_ELEMENT_LENGTH > 1:
                return False
            else:
                return str_ in cls.ALLOWED_STARTSWITH
        else:
            return super().is_seed(str_)

    @classmethod
    def pixie(cls, str_: str):
        if not cls.__pixie:
            cls.verify_element(str_)
        return cls(str_)

    @classmethod
    def verify_element(cls, str_: str):
        """
        Verify that string is a valid element

        :param str_: String to verify
        :return: True if str_ is valid element, False if not
        """
        if len(str_) < Config.MINIMUM_ELEMENT_LENGTH:
            raise InvalidElement(
                f'Element too short. Element \'{str_}\' has '
                f'length {len(str_)}, while minimum length '
                f'is {Config.MINIMUM_ELEMENT_LENGTH}')
        if not str_[0] in cls.ALLOWED_STARTSWITH:
            raise InvalidElement(f'Invalid startswith. Element \'{str_}\' '
                                 f'cannot start with \'{str_[0]}\'. '
                                 f'Allowed startswith characters are: '
                                 f'{cls.ALLOWED_STARTSWITH}')
        if not str_[-1] in cls.ALLOWED_ENDSWITH:
            raise InvalidElement(f'Invalid endswith. Element \'{str_}\' '
                                 f'cannot end with \'{str_[-1]}\'. '
                                 f'Allowed endswith characters are: '
                                 f'{cls.ALLOWED_ENDSWITH}')
        invalid_characters = [x for x in str_ if x not in
                              cls.ALLOWED_CHARACTERS]
        if len(invalid_characters) > 0:
            raise InvalidElement(
                f'Invalid character(s). Element \'{str_}\' cannot '
                f'contain any of {invalid_characters}. '
                f'Allowed characters are: '
                f'{cls.ALLOWED_CHARACTERS}')
        if Config.ELEMENT_SEPARATOR in str_:
            raise InvalidElement(
                f'Element contains element separator, which is '
                f'reserved for separating Elements in a Key.'
                f'Element \'{str_}\' cannot contain '
                f'\'{Config.CLASS_SEPARATOR}\'')

    # @classmethod
    # def elf(cls, element):
    #     """ Allows key class to pass through instead of throwing exception
    #
    #     :param element: Input element string or element class
    #     :type element: str or Element
    #     :return: Element
    #     """
    #     # Convert to snake_case if is CamelCase
    #     if not element[0].isdigit() and
    #     # TODO: Handle input and guess a conversion that would match criteria
    #     if isinstance(element, Element):
    #         return element
    #     else:
    #         return cls(element)

    def __new__(cls,
                element: str):
        if cls.__pixie:
            try:
                cls.verify_element(element)
            except InvalidElement as ie:
                raise PixieInPipeline('Invalid element') from ie
        else:
            if not cls.is_seed(element):
                raise InvalidElement(f'Invalid element: {element}')
        self = super().__new__(cls, element)
        return self

    def __repr__(self):
        return f'Element(\'{self}\')'

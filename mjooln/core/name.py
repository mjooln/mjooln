import re

from mjooln.core.settings import Settings


class Name:
    """
    Module constants
    """
    #: Minimum length of Elements in Key
    MINIMUM_ELEMENT_LENGTH = Settings.get_key('NAME', 'MINIMUM_ELEMENT_LENGTH')

    #: Element separator in Key
    ELEMENT_SEPARATOR = Settings.get_key('NAME', 'ELEMENT_SEPARATOR')

    #: Class separator in Atom
    CLASS_SEPARATOR = Settings.get_key('NAME', 'CLASS_SEPARATOR')

    _CAMEL_TO_SNAKE = r'(?<!^)(?=[A-Z])'
    _SNAKE_TO_CAMEL = r'(.+?)_([a-z])'
    _RE_CAMEL_TO_SNAKE = re.compile(_CAMEL_TO_SNAKE)
    _RE_SNAKE_TO_CAMEL = re.compile(_SNAKE_TO_CAMEL)

    @classmethod
    def camel_to_snake(cls, camel: str):
        """
        Convert camel to snake::

            Name.camel_to_snake('ThisIsCamel')
                this_is_camel
        """
        return cls._RE_CAMEL_TO_SNAKE.sub('_', camel).lower()

    @classmethod
    def snake_to_camel(cls, snake: str):
        """
        Convert snake to camel::

            Name.snake_to_camel('this_is_snake')
                ThisIsSnake
        """
        # TODO: Implement regex instead
        return ''.join(x[0].upper() + x[1:] for x in
                       snake.split('_'))

import re


class DocStrError(Exception):
    pass


class DocStr:

    _REGEX = None

    @classmethod
    def _search(cls, str_):
        if not cls._REGEX:
            raise DocStrError(f'_REGEX must be overridden in child class')
        return re.compile(cls._REGEX).search(str_)

    @classmethod
    def _exact_match(cls, str_):
        if not cls._REGEX:
            raise DocStrError(f'_REGEX must be overridden in child class')
        _regex_exact = rf'^{cls._REGEX}$'
        return re.compile(_regex_exact).match(str_)

    @classmethod
    def is_docstr(cls, str_: str):
        return cls._exact_match(str_) is not None

    @classmethod
    def is_in(cls,
              str_: str):
        """ Check if input text contains an identity

        :type text: str
        :return: bool
        """
        if cls._search(str_):
            return True
        else:
            return False

    @classmethod
    def find_one(cls,
                 str_: str):
        """ Looks for and returns exactly one Identity from text

        Will fail if there are none or multiple identities.
        Use find_all() to return a list of identities in text, including
        an empty list if there are none.

        :type text: str
        :return: Identity
        """
        res = cls.find_all(str_)
        if len(res) == 1:
            return res[0]
        elif not res:
            raise DocStrError(
                f'No {cls.__name__} found in this text: \'{str_}\'; '
                f'Consider using find_all(), which will '
                f'return empty list if none are found.')
        else:
            raise DocStrError(
                f'Found {len(res)} instances of {cls.__name__} in this '
                f'text: \'{str_}\'; '
                f'Use find_all() to return a list of all instances'
            )

    @classmethod
    def find_all(cls,
                 str_: str):
        """ Finds and returns all identities in text

        :type text: str
        :return: [Identity]
        """
        ids = re.findall(cls._REGEX, str_)
        return [cls.from_docstr(x) for x in ids]

    @classmethod
    def from_docstr(cls, str_: str):
        raise DocStrError(f'Method from_docstring() must be overridden '
                             f'in child class \'{cls.__name__}')

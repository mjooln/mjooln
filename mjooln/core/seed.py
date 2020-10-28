import re


class BadSeed(Exception):
    pass


class Seed:
    # TODO: Documentation. Can be recreated from docstr (not from constructor)
    # IE Can be fully represented with this string. Must be immutable/hashable
    _REGEX = None
    _LENGTH = None

    @classmethod
    def _search(cls, str_: str):
        if not cls._REGEX:
            raise BadSeed(f'_REGEX must be overridden in child class')
        return re.compile(cls._REGEX).search(str_)

    @classmethod
    def _exact_match(cls, str_: str):
        if not cls._REGEX:
            raise BadSeed(f'_REGEX must be overridden in child class')
        _regex_exact = rf'^{cls._REGEX}$'
        return re.compile(_regex_exact).match(str_)

    @classmethod
    def is_seed(cls, str_: str):
        if cls._LENGTH and len(str_) != cls._LENGTH:
            return False
        return cls._exact_match(str_) is not None

    @classmethod
    def seed_in(cls, str_: str):
        """ Check if input text contains an identity

        :type text: str
        :return: bool
        """
        if cls._search(str_):
            return True
        else:
            return False

    @classmethod
    def find_seed(cls, str_: str):
        """ Looks for and returns exactly one Identity from text

        Will fail if there are none or multiple identities.
        Use find_all() to return a list of identities in text, including
        an empty list if there are none.

        :type text: str
        :return: Identity
        """
        res = cls.find_seeds(str_)
        if len(res) == 1:
            return res[0]
        elif not res:
            raise BadSeed(
                f'No {cls.__name__} found in this text: \'{str_}\'; '
                f'Consider using find_all(), which will '
                f'return empty list if none are found.')
        else:
            raise BadSeed(
                f'Found {len(res)} instances of {cls.__name__} in this '
                f'text: \'{str_}\'; '
                f'Use find_all() to return a list of all instances'
            )

    @classmethod
    def find_seeds(cls,
                   str_: str):
        """ Finds and returns all seeds in text

        :type str_: str
        :return: [Identity]
        """
        ids = re.findall(cls._REGEX, str_)
        return [cls.from_seed(x) for x in ids]

    @classmethod
    def from_seed(cls, str_: str):
        raise BadSeed(f'Method from_seed() must be overridden '
                      f'in child class \'{cls.__name__}')

    def seed(self):
        return str(self)
